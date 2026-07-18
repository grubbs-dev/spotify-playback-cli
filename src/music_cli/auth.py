from __future__ import annotations

import base64
import hashlib
import json
import os
import secrets
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any
from urllib.parse import parse_qs, urlencode, urlparse

import requests

from music_cli.paths import CONFIG_PATH, TOKEN_PATH


SPOTIFY_AUTHORIZE_URL = "https://accounts.spotify.com/authorize"
SPOTIFY_TOKEN_URL = "https://accounts.spotify.com/api/token"

REDIRECT_URI = "http://127.0.0.1:8888/callback"

SCOPES = [
    "user-read-playback-state",
    "user-modify-playback-state",
]

class AuthenticationError(RuntimeError):
    pass


def _load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}

    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise AuthenticationError(
            f"Could not read configuration file: {path}"
        ) from exc


def _write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.parent.chmod(0o700)

    temporary_path = path.with_suffix(path.suffix + ".tmp")
    temporary_path.write_text(
        json.dumps(data, indent=2),
        encoding="utf-8",
    )

    os.chmod(temporary_path, 0o600)
    temporary_path.replace(path)


def save_client_id(client_id: str) -> None:
    client_id = client_id.strip()

    if not client_id:
        raise AuthenticationError("Spotify Client ID cannot be empty.")

    config = _load_json(CONFIG_PATH)
    config["client_id"] = client_id

    _write_json(CONFIG_PATH, config)


def get_client_id() -> str:
    environment_client_id = os.getenv("SPOTIFY_CLIENT_ID", "").strip()

    if environment_client_id:
        return environment_client_id

    config = _load_json(CONFIG_PATH)
    client_id = str(config.get("client_id", "")).strip()

    if not client_id:
        raise AuthenticationError(
            "No Spotify Client ID configured.\n"
            "Run: music auth --client-id YOUR_CLIENT_ID"
        )

    return client_id


def _generate_code_verifier() -> str:
    return secrets.token_urlsafe(64)


def _generate_code_challenge(code_verifier: str) -> str:
    digest = hashlib.sha256(code_verifier.encode("ascii")).digest()

    return (
        base64.urlsafe_b64encode(digest)
        .decode("ascii")
        .rstrip("=")
    )


class _CallbackHandler(BaseHTTPRequestHandler):
    authorization_code: str | None = None
    returned_state: str | None = None
    error: str | None = None
    callback_received = threading.Event()

    def do_GET(self) -> None:
        parsed = urlparse(self.path)

        if parsed.path != "/callback":
            self.send_response(404)
            self.end_headers()
            return

        query = parse_qs(parsed.query)

        type(self).authorization_code = query.get("code", [None])[0]
        type(self).returned_state = query.get("state", [None])[0]
        type(self).error = query.get("error", [None])[0]

        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()

        if type(self).error:
            message = """
            <html>
                <body>
                    <h1>Spotify authorization failed.</h1>
                    <p>You can close this window and return to the terminal.</p>
                </body>
            </html>
            """
        else:
            message = """
            <html>
                <body>
                    <h1>Spotify authorization complete.</h1>
                    <p>You can close this window and return to the terminal.</p>
                </body>
            </html>
            """

        self.wfile.write(message.encode("utf-8"))
        type(self).callback_received.set()

    def log_message(self, format: str, *args: object) -> None:
        return


def authenticate() -> dict[str, Any]:
    client_id = get_client_id()

    code_verifier = _generate_code_verifier()
    code_challenge = _generate_code_challenge(code_verifier)
    state = secrets.token_urlsafe(32)

    _CallbackHandler.authorization_code = None
    _CallbackHandler.returned_state = None
    _CallbackHandler.error = None
    _CallbackHandler.callback_received.clear()

    parameters = {
        "client_id": client_id,
        "response_type": "code",
        "redirect_uri": REDIRECT_URI,
        "scope": " ".join(SCOPES),
        "state": state,
        "code_challenge_method": "S256",
        "code_challenge": code_challenge,
    }

    authorization_url = (
        f"{SPOTIFY_AUTHORIZE_URL}?{urlencode(parameters)}"
    )

    server = HTTPServer(
        ("127.0.0.1", 8888),
        _CallbackHandler,
    )

    server.timeout = 1

    print("Opening Spotify authorization in your browser...")
    print()
    print("If the browser does not open, visit this URL:")
    print(authorization_url)
    print()

    webbrowser.open(authorization_url)

    deadline = time.monotonic() + 180

    try:
        while (
            not _CallbackHandler.callback_received.is_set()
            and time.monotonic() < deadline
        ):
            server.handle_request()
    finally:
        server.server_close()

    if not _CallbackHandler.callback_received.is_set():
        raise AuthenticationError(
            "Timed out waiting for Spotify authorization."
        )

    if _CallbackHandler.error:
        raise AuthenticationError(
            f"Spotify authorization failed: {_CallbackHandler.error}"
        )

    if _CallbackHandler.returned_state != state:
        raise AuthenticationError(
            "Spotify authorization returned an invalid state value."
        )

    authorization_code = _CallbackHandler.authorization_code

    if not authorization_code:
        raise AuthenticationError(
            "Spotify did not return an authorization code."
        )

    response = requests.post(
        SPOTIFY_TOKEN_URL,
        data={
            "client_id": client_id,
            "grant_type": "authorization_code",
            "code": authorization_code,
            "redirect_uri": REDIRECT_URI,
            "code_verifier": code_verifier,
        },
        timeout=30,
    )

    if not response.ok:
        raise AuthenticationError(
            "Spotify token exchange failed "
            f"(HTTP {response.status_code})."
        )

    token = response.json()
    token["expires_at"] = int(time.time()) + int(
        token.get("expires_in", 3600)
    )

    _write_json(TOKEN_PATH, token)

    return token


def refresh_access_token(
    refresh_token: str,
) -> dict[str, Any]:
    client_id = get_client_id()

    response = requests.post(
        SPOTIFY_TOKEN_URL,
        data={
            "client_id": client_id,
            "grant_type": "refresh_token",
            "refresh_token": refresh_token,
        },
        timeout=30,
    )

    if not response.ok:
        raise AuthenticationError(
            "Spotify token refresh failed "
            f"(HTTP {response.status_code})."
        )

    refreshed = response.json()

    existing = _load_json(TOKEN_PATH)

    if "refresh_token" not in refreshed:
        refreshed["refresh_token"] = existing.get(
            "refresh_token",
            refresh_token,
        )

    refreshed["expires_at"] = int(time.time()) + int(
        refreshed.get("expires_in", 3600)
    )

    _write_json(TOKEN_PATH, refreshed)

    return refreshed


def get_access_token() -> str:
    token = _load_json(TOKEN_PATH)

    access_token = str(
        token.get("access_token", "")
    ).strip()

    refresh_token = str(
        token.get("refresh_token", "")
    ).strip()

    expires_at = int(token.get("expires_at", 0) or 0)

    if (
        access_token
        and expires_at > int(time.time()) + 60
    ):
        return access_token

    if refresh_token:
        refreshed = refresh_access_token(refresh_token)

        return str(
            refreshed["access_token"]
        )

    raise AuthenticationError(
        "Spotify is not authenticated.\n"
        "Run: music auth"
    )

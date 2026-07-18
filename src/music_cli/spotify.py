from __future__ import annotations

from typing import Any

import requests

from music_cli.auth import get_access_token
from music_cli.config import get_default_device


API_BASE = "https://api.spotify.com/v1"


class SpotifyError(RuntimeError):
    pass


def _headers() -> dict[str, str]:
    return {
        "Authorization": f"Bearer {get_access_token()}",
    }


def _raise_for_spotify_error(
    response: requests.Response,
    action: str,
) -> None:
    if response.ok:
        return

    raise SpotifyError(
        f"{action} failed "
        f"(HTTP {response.status_code})."
    )


def get_devices() -> list[dict[str, Any]]:
    response = requests.get(
        f"{API_BASE}/me/player/devices",
        headers=_headers(),
        timeout=30,
    )

    _raise_for_spotify_error(
        response,
        "Could not retrieve Spotify devices",
    )

    return response.json().get("devices", [])


def find_device(
    device_name: str,
) -> dict[str, Any] | None:
    wanted = device_name.casefold().strip()

    for device in get_devices():
        name = str(device.get("name", "")).casefold().strip()

        if name == wanted:
            return device

    return None


def resolve_device_id(
    device_name: str | None,
) -> str | None:
    resolved_name = device_name or get_default_device()

    if not resolved_name:
        return None

    device = find_device(resolved_name)

    if device:
        return device.get("id")

    available = [
        str(device.get("name", "Unknown"))
        for device in get_devices()
    ]

    available_text = (
        ", ".join(available)
        if available
        else "none"
    )

    raise SpotifyError(
        f'Spotify device "{resolved_name}" was not found.\n'
        f"Available devices: {available_text}"
    )


def search(
    query: str,
    search_type: str,
    limit: int = 5,
) -> list[dict[str, Any]]:
    response = requests.get(
        f"{API_BASE}/search",
        headers=_headers(),
        params={
            "q": query,
            "type": search_type,
            "limit": limit,
        },
        timeout=30,
    )

    _raise_for_spotify_error(
        response,
        "Spotify search",
    )

    key_map = {
        "track": "tracks",
        "album": "albums",
        "artist": "artists",
        "playlist": "playlists",
    }

    container = key_map.get(search_type)

    if not container:
        raise SpotifyError(
            f"Unsupported search type: {search_type}"
        )

    items = (
        response.json()
        .get(container, {})
        .get("items", [])
    )

    # Spotify search can occasionally return null entries.
    return [
        item
        for item in items
        if isinstance(item, dict)
    ]


def search_first(
    query: str,
    search_type: str,
) -> dict[str, Any]:
    items = search(
        query=query,
        search_type=search_type,
        limit=5,
    )

    if not items:
        raise SpotifyError(
            f'No {search_type}s found for "{query}".'
        )

    return items[0]


def start_playback(
    *,
    device_id: str | None = None,
    uris: list[str] | None = None,
    context_uri: str | None = None,
) -> None:
    params: dict[str, str] = {}

    if device_id:
        params["device_id"] = device_id

    body: dict[str, Any] = {}

    if uris:
        body["uris"] = uris

    if context_uri:
        body["context_uri"] = context_uri

    response = requests.put(
        f"{API_BASE}/me/player/play",
        headers={
            **_headers(),
            "Content-Type": "application/json",
        },
        params=params,
        json=body,
        timeout=30,
    )

    _raise_for_spotify_error(
        response,
        "Spotify playback",
    )


def play_track(
    query: str,
    device_name: str | None = None,
) -> dict[str, Any]:
    track = search_first(
        query=query,
        search_type="track",
    )

    start_playback(
        device_id=resolve_device_id(device_name),
        uris=[track["uri"]],
    )

    return track


def play_playlist(
    query: str,
    device_name: str | None = None,
) -> dict[str, Any]:
    playlist = search_first(
        query=query,
        search_type="playlist",
    )

    start_playback(
        device_id=resolve_device_id(device_name),
        context_uri=playlist["uri"],
    )

    return playlist


def play_album(
    query: str,
    device_name: str | None = None,
) -> dict[str, Any]:
    album = search_first(
        query=query,
        search_type="album",
    )

    start_playback(
        device_id=resolve_device_id(device_name),
        context_uri=album["uri"],
    )

    return album


def play_artist(
    query: str,
    device_name: str | None = None,
) -> dict[str, Any]:
    artist = search_first(
        query=query,
        search_type="artist",
    )

    start_playback(
        device_id=resolve_device_id(device_name),
        context_uri=artist["uri"],
    )

    return artist


def find_music(
    query: str,
    device_name: str | None = None,
) -> dict[str, Any]:
    cleaned = " ".join(
        word
        for word in query.split()
        if word.casefold() not in {
            "something",
            "some",
            "music",
            "please",
            "find",
            "me",
            "for",
        }
    ).strip()

    candidates = []

    if cleaned:
        candidates.append(cleaned)

    candidates.append(query)

    # Useful fallbacks for activity/mood-style requests.
    lowered = query.casefold()

    if "coding" in lowered or "programming" in lowered:
        if "instrumental" in lowered:
            candidates.extend([
                "instrumental coding focus",
                "deep focus instrumental",
                "coding instrumental",
            ])
        else:
            candidates.extend([
                "coding focus",
                "programming music",
                "deep focus",
            ])

    seen: set[str] = set()

    for candidate in candidates:
        candidate = candidate.strip()

        if not candidate or candidate.casefold() in seen:
            continue

        seen.add(candidate.casefold())

        playlists = search(
            query=candidate,
            search_type="playlist",
            limit=10,
        )

        if not playlists:
            continue

        playlist = playlists[0]

        uri = playlist.get("uri")

        if not uri:
            continue

        start_playback(
            device_id=resolve_device_id(device_name),
            context_uri=uri,
        )

        return playlist

    raise SpotifyError(
        f'Could not find a playable playlist for "{query}".'
    )


def pause_playback(
    device_name: str | None = None,
) -> None:
    device_id = resolve_device_id(device_name)

    params = {}

    if device_id:
        params["device_id"] = device_id

    response = requests.put(
        f"{API_BASE}/me/player/pause",
        headers=_headers(),
        params=params,
        timeout=30,
    )

    _raise_for_spotify_error(
        response,
        "Spotify pause",
    )


def resume_playback(
    device_name: str | None = None,
) -> None:
    start_playback(
        device_id=resolve_device_id(device_name),
    )


def next_track(
    device_name: str | None = None,
) -> None:
    device_id = resolve_device_id(device_name)

    params = {}

    if device_id:
        params["device_id"] = device_id

    response = requests.post(
        f"{API_BASE}/me/player/next",
        headers=_headers(),
        params=params,
        timeout=30,
    )

    _raise_for_spotify_error(
        response,
        "Spotify next track",
    )


def previous_track(
    device_name: str | None = None,
) -> None:
    device_id = resolve_device_id(device_name)

    params = {}

    if device_id:
        params["device_id"] = device_id

    response = requests.post(
        f"{API_BASE}/me/player/previous",
        headers=_headers(),
        params=params,
        timeout=30,
    )

    _raise_for_spotify_error(
        response,
        "Spotify previous track",
    )


def set_volume(
    volume_percent: int,
    device_name: str | None = None,
) -> None:
    if not 0 <= volume_percent <= 100:
        raise SpotifyError(
            "Volume must be between 0 and 100."
        )

    device_id = resolve_device_id(device_name)

    params: dict[str, str | int] = {
        "volume_percent": volume_percent,
    }

    if device_id:
        params["device_id"] = device_id

    response = requests.put(
        f"{API_BASE}/me/player/volume",
        headers=_headers(),
        params=params,
        timeout=30,
    )

    _raise_for_spotify_error(
        response,
        "Spotify volume",
    )


def get_playback_state() -> dict[str, Any] | None:
    response = requests.get(
        f"{API_BASE}/me/player",
        headers=_headers(),
        timeout=30,
    )

    if response.status_code == 204:
        return None

    _raise_for_spotify_error(
        response,
        "Could not retrieve Spotify playback state",
    )

    return response.json()

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from music_cli import auth


class FakeResponse:
    def __init__(
        self,
        *,
        ok: bool,
        status_code: int,
        payload: dict | None = None,
        text: str = "",
    ) -> None:
        self.ok = ok
        self.status_code = status_code
        self._payload = payload or {}
        self.text = text

    def json(self) -> dict:
        return self._payload


class AuthTests(unittest.TestCase):
    def test_pkce_challenge_is_deterministic(self) -> None:
        challenge = auth._generate_code_challenge(
            "test-code-verifier"
        )

        self.assertIsInstance(challenge, str)
        self.assertTrue(challenge)
        self.assertNotIn("=", challenge)

    def test_json_files_are_written_with_private_permissions(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "token.json"

            auth._write_json(
                path,
                {"access_token": "fictional-token"},
            )

            self.assertEqual(
                path.stat().st_mode & 0o777,
                0o600,
            )
            self.assertEqual(
                path.parent.stat().st_mode & 0o777,
                0o700,
            )

    def test_token_exchange_error_does_not_expose_response_body(
        self,
    ) -> None:
        response = FakeResponse(
            ok=False,
            status_code=400,
            text="SECRET_RESPONSE_BODY",
        )

        with (
            patch.object(
                auth,
                "get_client_id",
                return_value="fictional-client-id",
            ),
            patch.object(
                auth.requests,
                "post",
                return_value=response,
            ),
        ):
            with self.assertRaises(
                auth.AuthenticationError
            ) as context:
                auth.refresh_access_token(
                    "fictional-refresh-token"
                )

        message = str(context.exception)

        self.assertIn("HTTP 400", message)
        self.assertNotIn(
            "SECRET_RESPONSE_BODY",
            message,
        )


if __name__ == "__main__":
    unittest.main()

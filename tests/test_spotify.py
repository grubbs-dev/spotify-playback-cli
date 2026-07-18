from __future__ import annotations

import unittest

from music_cli.spotify import (
    SpotifyError,
    _raise_for_spotify_error,
)


class FakeResponse:
    def __init__(
        self,
        *,
        ok: bool,
        status_code: int,
        text: str,
    ) -> None:
        self.ok = ok
        self.status_code = status_code
        self.text = text


class SpotifyTests(unittest.TestCase):
    def test_error_body_is_not_exposed(self) -> None:
        response = FakeResponse(
            ok=False,
            status_code=401,
            text="PRIVATE_API_RESPONSE",
        )

        with self.assertRaises(
            SpotifyError
        ) as context:
            _raise_for_spotify_error(
                response,
                "Spotify request",
            )

        message = str(context.exception)

        self.assertIn("HTTP 401", message)
        self.assertNotIn(
            "PRIVATE_API_RESPONSE",
            message,
        )

    def test_successful_response_does_not_raise(self) -> None:
        response = FakeResponse(
            ok=True,
            status_code=200,
            text="",
        )

        _raise_for_spotify_error(
            response,
            "Spotify request",
        )


if __name__ == "__main__":
    unittest.main()

from __future__ import annotations

import importlib
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


class PathTests(unittest.TestCase):
    def test_default_config_directory_is_generic(self) -> None:
        import music_cli.paths as paths

        self.assertEqual(
            paths.CONFIG_DIR.name,
            "spotify-playback-cli",
        )

    def test_xdg_config_home_is_supported(self) -> None:
        import music_cli.paths as paths

        with tempfile.TemporaryDirectory() as temporary_directory:
            with patch.dict(
                os.environ,
                {"XDG_CONFIG_HOME": temporary_directory},
            ):
                reloaded = importlib.reload(paths)

                self.assertEqual(
                    reloaded.CONFIG_DIR,
                    Path(temporary_directory)
                    / "spotify-playback-cli",
                )

        importlib.reload(paths)


if __name__ == "__main__":
    unittest.main()

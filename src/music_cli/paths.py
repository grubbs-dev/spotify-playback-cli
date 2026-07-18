from __future__ import annotations

import os
from pathlib import Path


APP_DIR_NAME = "spotify-playback-cli"


def get_config_dir() -> Path:
    """Return the per-user configuration directory for the CLI."""
    xdg_config_home = os.getenv("XDG_CONFIG_HOME", "").strip()

    if xdg_config_home:
        base = Path(xdg_config_home).expanduser()
    else:
        base = Path.home() / ".config"

    return base / APP_DIR_NAME


CONFIG_DIR = get_config_dir()
CONFIG_PATH = CONFIG_DIR / "config.json"
TOKEN_PATH = CONFIG_DIR / "token.json"
SETTINGS_PATH = CONFIG_DIR / "settings.json"

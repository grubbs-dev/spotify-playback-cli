from __future__ import annotations

import json
import os
from typing import Any

from music_cli.paths import SETTINGS_PATH


class ConfigError(RuntimeError):
    pass


def _load() -> dict[str, Any]:
    if not SETTINGS_PATH.exists():
        return {}

    try:
        return json.loads(
            SETTINGS_PATH.read_text(encoding="utf-8")
        )
    except (OSError, json.JSONDecodeError) as exc:
        raise ConfigError(
            f"Could not read settings file: {SETTINGS_PATH}"
        ) from exc


def _save(settings: dict[str, Any]) -> None:
    SETTINGS_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )
    SETTINGS_PATH.parent.chmod(0o700)

    temporary_path = SETTINGS_PATH.with_suffix(
        ".json.tmp"
    )

    temporary_path.write_text(
        json.dumps(settings, indent=2),
        encoding="utf-8",
    )

    os.chmod(temporary_path, 0o600)
    temporary_path.replace(SETTINGS_PATH)


def set_default_device(name: str) -> None:
    name = name.strip()

    if not name:
        raise ConfigError(
            "Default device name cannot be empty."
        )

    settings = _load()
    settings["default_device"] = name
    _save(settings)


def get_default_device() -> str | None:
    settings = _load()

    value = settings.get("default_device")

    if not value:
        return None

    return str(value)


def clear_default_device() -> None:
    settings = _load()
    settings.pop("default_device", None)
    _save(settings)

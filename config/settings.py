
"""Load general SentinelX application settings."""

import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SETTINGS_FILE = PROJECT_ROOT / "config" / "settings.json"


def load_settings() -> dict:
    """Read settings from the JSON configuration file."""

    try:
        with SETTINGS_FILE.open("r", encoding="utf-8") as file:
            settings = json.load(file)

    except (OSError, json.JSONDecodeError) as error:
        raise RuntimeError(
            f"Could not load SentinelX settings: {error}"
        ) from error

    required_keys = {"app_name", "version", "environment", "debug"}

    if not required_keys.issubset(settings):
        raise ValueError("Settings file is missing required keys.")

    return settings

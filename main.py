"""SentinelX application entry point."""

import logging
import os
import sys
from pathlib import Path

APP_NAME = "SentinelX"
APP_VERSION = "0.1.0"


def get_log_directory() -> Path:
    """Return the folder where SentinelX writes its log file."""
    base = os.environ.get("LOCALAPPDATA", str(Path.home()))
    return Path(base) / APP_NAME / "logs"


def setup_logging(log_directory: Path) -> None:
    """Send log messages to both the terminal and a file."""
    log_directory.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(log_directory / "sentinelx.log", encoding="utf-8"),
        ],
    )


def main() -> int:
    """Start the application and return an exit code."""
    try:
        setup_logging(get_log_directory())
    except OSError as error:
        print(f"Could not set up logging: {error}", file=sys.stderr)
        return 1

    logging.info("%s %s started", APP_NAME, APP_VERSION)
    logging.info("%s finished", APP_NAME)
    return 0


if __name__ == "__main__":
    sys.exit(main())
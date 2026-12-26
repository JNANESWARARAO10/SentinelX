
"""SentinelX application entry point."""

import logging
import os
import sys
from pathlib import Path

from backend.main import run_application
from config.settings import load_settings

SETTINGS = load_settings()

APP_NAME = SETTINGS["app_name"]
APP_VERSION = SETTINGS["version"]


def get_log_directory() -> Path:
    """Return the application log directory."""

    base = os.environ.get("LOCALAPPDATA", str(Path.home()))
    return Path(base) / APP_NAME / "logs"


def setup_logging(log_directory: Path) -> None:
    """Configure terminal and file logging."""

    log_directory.mkdir(parents=True, exist_ok=True)

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(
                log_directory / "sentinelx.log",
                encoding="utf-8",
            ),
        ],
    )


def main() -> int:
    """Initialize and run SentinelX."""

    try:
        setup_logging(get_log_directory())
    except OSError as error:
        print(f"Could not set up logging: {error}", file=sys.stderr)
        return 1

    logger = logging.getLogger(__name__)

    logger.info("%s %s starting", APP_NAME, APP_VERSION)

    exit_code = run_application()

    logger.info("%s stopped with exit code %s", APP_NAME, exit_code)

    return exit_code


if __name__ == "__main__":
    sys.exit(main())

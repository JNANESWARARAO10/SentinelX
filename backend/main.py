
"""SentinelX application lifecycle coordinator."""

import logging


logger = logging.getLogger(__name__)


class SentinelXApplication:
    """Manage the general application startup and shutdown process."""

    def start(self) -> int:
        """Initialize and start the application."""

        logger.info("Application startup initiated")

        try:
            self.initialize()
            logger.info("Application initialized successfully")
            return 0

        except Exception:
            logger.exception("Application startup failed")
            return 1

        finally:
            logger.info("Application shutdown completed")

    def initialize(self) -> None:
        """Initialize application components."""

        logger.info("Initializing application components")

        # Future general application components will be initialized here.


def run_application() -> int:
    """Create and run the SentinelX application."""

    application = SentinelXApplication()
    return application.start()

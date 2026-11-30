
from kiro.core.config import APP_NAME, APP_VERSION
from kiro.core.logger import logger
from kiro.core.state import KiroState


class KiroEngine:
    def __init__(self):
        self.state = KiroState()

    def start(self):
        if self.state.is_active:
            logger.warning(f"{APP_NAME} is already running.")
            return

        self.state.start()
        logger.info(f"{APP_NAME} v{APP_VERSION} started successfully.")

    def stop(self):
        if not self.state.is_active:
            logger.warning(f"{APP_NAME} is already stopped.")
            return

        self.state.stop()
        logger.info(f"{APP_NAME} stopped successfully.")

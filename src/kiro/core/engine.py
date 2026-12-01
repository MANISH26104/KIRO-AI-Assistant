
from kiro.core.config import APP_NAME, APP_VERSION
from kiro.core.logger import logger
from kiro.core.state import KiroState
from kiro.services import AIService
from kiro.memory import ConversationManager


class KiroEngine:
    def __init__(self):
        # Initialize KIRO's state, AI service, and conversation manager.
        self.state = KiroState()
        self.ai_service = AIService()
        self.conversation = ConversationManager()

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

    def chat(self, prompt):
        # Prevent conversations when KIRO is not running.
        if not self.state.is_active:
            logger.warning("KIRO is not running. Start KIRO first.")
            return None

        # Forward the prompt to the AI service.
        return self.ai_service.chat(
            prompt,
            self.conversation
        )

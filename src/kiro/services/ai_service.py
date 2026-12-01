from kiro.core.config import AI_MODEL, AI_BASE_URL, AI_TIMEOUT


class AIService:
    def __init__(self):
        self.is_connected = False
        self.model_name = AI_MODEL
        self.base_url = AI_BASE_URL
        self.timeout = AI_TIMEOUT

    def get_status(self):
        return {
            "connected": self.is_connected,
            "model": self.model_name,
            "base_url": self.base_url,
            "timeout": self.timeout
        }
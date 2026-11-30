class AIService:
    def __init__(self):
        self.is_connected = False
        self.model_name = None

    def get_status(self):
        return {
            "connected": self.is_connected,
            "model": self.model_name
        }

import json
import urllib.error
import urllib.request

from kiro.core.config import AI_MODEL, AI_BASE_URL, AI_TIMEOUT


class AIService:
    def __init__(self):
        self.is_connected = False
        self.model_name = AI_MODEL
        self.base_url = AI_BASE_URL
        self.timeout = AI_TIMEOUT

    def check_connection(self):
        url = f"{self.base_url.rstrip('/')}/api/tags"

        try:
            with urllib.request.urlopen(url, timeout=self.timeout) as response:
                self.is_connected = response.status == 200

        except (urllib.error.URLError, TimeoutError, OSError):
            self.is_connected = False

        return self.is_connected

    def check_model(self):
        url = f"{self.base_url.rstrip('/')}/api/tags"

        try:
            with urllib.request.urlopen(url, timeout=self.timeout) as response:
                data = response.read().decode("utf-8")

            models = json.loads(data).get("models", [])

            return any(
                model.get("name", "").split(":")[0] == self.model_name.split(":")[0]
                and model.get("name", "").split(":")[-1] == self.model_name.split(":")[-1]
                for model in models
            )

        except (urllib.error.URLError, TimeoutError, OSError, ValueError):
            return False


   
    def generate_response(self, prompt, conversation_history=None):
        url = f"{self.base_url.rstrip('/')}/api/chat"

        messages = list(conversation_history or [])

        messages.append({
            "role": "user",
            "content": prompt
        })

        payload = {
            "model": self.model_name,
            "messages": messages,
            "stream": False
        }

        data = json.dumps(payload).encode("utf-8")

        request = urllib.request.Request(
            url,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST"
        )

        try:
            with urllib.request.urlopen(
                request,
                timeout=self.timeout
            ) as response:
                result = json.loads(response.read().decode("utf-8"))

            return result.get("message", {}).get("content", "")

        except (urllib.error.URLError, TimeoutError, OSError, ValueError):
            return None



    def get_status(self):
        return {
            "connected": self.is_connected,
            "model": self.model_name,
            "model_available": self.check_model(),
            "base_url": self.base_url,
            "timeout": self.timeout
        }

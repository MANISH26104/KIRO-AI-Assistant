
class ConversationManager:
    def __init__(self):
        self.messages = []

    def add_message(self, role, content):
        if role not in ("user", "assistant"):
            raise ValueError("Role must be 'user' or 'assistant'.")

        if not isinstance(content, str) or not content.strip():
            raise ValueError("Message content cannot be empty.")

        self.messages.append({
            "role": role,
            "content": content
        })

    def get_history(self):
        return self.messages.copy()

    def clear_history(self):
        self.messages.clear()

    def get_message_count(self):
        return len(self.messages)


from kiro.services.database_service import DatabaseService


class ConversationManager:
    def __init__(self):
        # Initialize the database service.
        self.database = DatabaseService()

        # Load previously saved messages from SQLite.
        self.messages = self.database.get_messages()

    def add_message(self, role, content):
        # Validate message role and content.
        if role not in ("user", "assistant"):
            raise ValueError("Role must be 'user' or 'assistant'.")

        if not isinstance(content, str) or not content.strip():
            raise ValueError("Message content cannot be empty.")

        # Save the message permanently before updating memory.
        self.database.save_message(role, content)

        self.messages.append({
            "role": role,
            "content": content
        })

    def get_history(self):
        # Return a copy of the conversation history.
        return self.messages.copy()


    def get_recent_history(self, limit=10):
        # Validate the requested message limit.
        if not isinstance(limit, int) or limit <= 0:
            raise ValueError("History limit must be a positive integer.")

        # Return only the most recent messages for AI context.
        return self.messages[-limit:]


    def refresh_history(self):
        # Reload conversation history from the database.
        self.messages = self.database.get_messages()


    def save_memory(self, category, key, value):
        # Save long-term memory through the database service.
        return self.database.save_memory(category, key, value)

    def get_memories(self, category=None):
        # Retrieve saved long-term memories.
        return self.database.get_memories(category)

    def restore_backup(self, backup_file):
        # Restore the database from the selected backup.
        result = self.database.restore_backup(backup_file)

        # Refresh in-memory history after successful restoration.
        self.refresh_history()

        return result

    def clear_history(self):
        # Clear both SQLite storage and in-memory history.
        self.database.clear_messages()
        self.messages.clear()

    def get_message_count(self):
        # Return the total number of messages.
        return len(self.messages)


import sqlite3

from kiro.services.database_service import DatabaseService
from kiro.core.logger import logger


class ConversationManager:
    def __init__(self):
        self.database = None
        self.messages = []
        self.pending_messages = []
        self._history_loaded = False

        if not self._ensure_database():
            logger.warning(
                "Conversation history is temporarily running in memory only."
            )

    @property
    def database_available(self):
        return self.database is not None

    def _ensure_database(self):
        if self.database is not None:
            return True

        try:
            database = DatabaseService()

            if not self._history_loaded:
                saved_messages = database.get_recent_messages(limit=50)
                self.messages = (saved_messages + self.messages)[-50:]
                self._history_loaded = True

            while self.pending_messages:
                role, content = self.pending_messages[0]
                database.save_message(role, content)
                self.pending_messages.pop(0)

            self.database = database
            logger.info("Conversation database connection restored.")
            return True

        except (sqlite3.Error, OSError) as error:
            self.database = None
            logger.warning(
                "Conversation database is unavailable: %s", error
            )
            return False

    def add_message(self, role, content):
        if role not in ("user", "assistant"):
            raise ValueError("Role must be 'user' or 'assistant'.")

        if not isinstance(content, str) or not content.strip():
            raise ValueError("Message content cannot be empty.")

        content = content.strip()

        self.messages.append({
            "role": role,
            "content": content
        })

        if len(self.messages) > 50:
            self.messages = self.messages[-50:]

        if self.database is not None:
            try:
                self.database.save_message(role, content)
                return True

            except (sqlite3.Error, OSError) as error:
                logger.warning(
                    "Unable to save conversation message: %s", error
                )
                self.database = None

        self.pending_messages.append((role, content))
        return self._ensure_database()

    def get_history(self):
        return self.messages.copy()

    def get_recent_history(self, limit=10):
        if not isinstance(limit, int) or isinstance(limit, bool) or limit <= 0:
            raise ValueError("History limit must be a positive integer.")

        return self.messages[-limit:]

    def refresh_history(self):
        if not self._ensure_database():
            return False

        if self.pending_messages:
            return False

        try:
            self.messages = self.database.get_recent_messages(limit=50)
            self._history_loaded = True
            return True

        except (sqlite3.Error, OSError) as error:
            logger.warning("Unable to refresh conversation history: %s", error)
            self.database = None
            return False

    def save_memory(self, category, key, value):
        if not self._ensure_database():
            return False

        try:
            return self.database.save_memory(category, key, value)

        except (sqlite3.Error, OSError) as error:
            logger.warning("Unable to save long-term memory: %s", error)
            self.database = None
            return False

    def get_memories(self, category=None):
        if not self._ensure_database():
            logger.warning("Long-term memories are temporarily unavailable.")
            return []

        try:
            return self.database.get_memories(category)

        except (sqlite3.Error, OSError) as error:
            logger.warning("Unable to retrieve long-term memories: %s", error)
            self.database = None
            return []

    def get_memories_with_status(self, category=None):
        if not self._ensure_database():
            return {
                "status": "db_unavailable",
                "memories": [],
                "error": "Database unavailable."
            }

        try:
            memories = self.database.get_memories_with_metadata(category)

            return {
                "status": "ok",
                "memories": memories,
                "error": None
            }

        except (sqlite3.Error, OSError):
            logger.exception("Unable to retrieve verified memory records.")
            self.database = None

            return {
                "status": "error",
                "memories": [],
                "error": "Memory retrieval failed."
            }

    def restore_backup(self, backup_file):
        if not self._ensure_database():
            return False

        try:
            result = self.database.restore_backup(backup_file)

            if result:
                self.messages = self.database.get_recent_messages(limit=50)
                self.pending_messages.clear()
                self._history_loaded = True

            return result

        except (sqlite3.Error, OSError, ValueError) as error:
            logger.warning("Unable to restore database backup: %s", error)
            self.database = None
            return False

    def clear_history(self):
        if not self._ensure_database():
            return False

        try:
            self.database.clear_messages()
            self.messages.clear()
            self.pending_messages.clear()
            return True

        except (sqlite3.Error, OSError) as error:
            logger.warning("Unable to clear database history: %s", error)
            self.database = None
            return False

    def get_message_count(self):
        return len(self.messages)

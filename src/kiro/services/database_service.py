
import sqlite3
from pathlib import Path

from kiro.core.config import DATABASE_PATH
from kiro.core.logger import logger


class DatabaseService:
    def __init__(self):
        # Store the database location.
        self.database_path = Path(DATABASE_PATH)

        # Create the data directory if it does not exist.
        self.database_path.parent.mkdir(parents=True, exist_ok=True)

        # Initialize the database and its tables.
        self.initialize_database()

    
    def get_connection(self):
        # Allow SQLite to wait up to 10 seconds if the database is locked.
        return sqlite3.connect(
            self.database_path,
            timeout=10
        )


    def initialize_database(self):
        connection = None

        try:
            connection = self.get_connection()

            with connection:
                connection.execute("""
                    CREATE TABLE IF NOT EXISTS conversations (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
                        content TEXT NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)

            logger.info("SQLite database initialized successfully.")

        except sqlite3.Error:
            logger.exception("Failed to initialize SQLite database.")
            raise

        finally:
            # Always close the database connection.
            if connection is not None:
                connection.close()

    def save_message(self, role, content):
        # Validate message role and content before saving.
        if role not in ("user", "assistant"):
            raise ValueError("Role must be 'user' or 'assistant'.")

        if not isinstance(content, str) or not content.strip():
            raise ValueError("Message content cannot be empty.")

        connection = None

        try:
            connection = self.get_connection()

            with connection:
                connection.execute(
                    "INSERT INTO conversations (role, content) VALUES (?, ?)",
                    (role, content)
                )

            logger.info("Conversation message saved successfully.")

        except sqlite3.Error:
            logger.exception("Failed to save conversation message.")
            raise

        finally:
            if connection is not None:
                connection.close()

    def get_messages(self):
        # Retrieve messages in their original order.
        connection = None

        try:
            connection = self.get_connection()

            cursor = connection.execute("""
                SELECT role, content
                FROM conversations
                ORDER BY id ASC
            """)

            return [
                {"role": role, "content": content}
                for role, content in cursor.fetchall()
            ]

        except sqlite3.Error:
            logger.exception("Failed to retrieve conversation messages.")
            raise

        finally:
            if connection is not None:
                connection.close()

    def clear_messages(self):
        # Remove all stored conversation messages.
        connection = None

        try:
            connection = self.get_connection()

            with connection:
                connection.execute("DELETE FROM conversations")

            logger.info("Conversation history cleared successfully.")

        except sqlite3.Error:
            logger.exception("Failed to clear conversation history.")
            raise

        finally:
            if connection is not None:
                connection.close()


import sqlite3
from pathlib import Path
from datetime import datetime

from kiro.core.config import DATABASE_PATH, DATABASE_BACKUP_PATH
from kiro.core.logger import logger


class DatabaseService:
    def __init__(self):
        # Store the database location.
        self.database_path = Path(DATABASE_PATH)

        # Store the database backup directory.
        self.backup_path = Path(DATABASE_BACKUP_PATH)

        # Create the data directory if it does not exist.
        self.database_path.parent.mkdir(parents=True, exist_ok=True)

        # Create the backup directory if it does not exist.
        self.backup_path.mkdir(parents=True, exist_ok=True)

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
                # Create the conversation history table.
                connection.execute("""
                    CREATE TABLE IF NOT EXISTS conversations (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
                        content TEXT NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)

                # Create the long-term memories table.
                connection.execute("""
                    CREATE TABLE IF NOT EXISTS memories (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        category TEXT NOT NULL,
                        key TEXT NOT NULL,
                        value TEXT NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        UNIQUE(category, key)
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



    def create_backup(self):
        # Generate a unique timestamp for the backup filename.
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        backup_file = self.backup_path / f"kiro_memory_{timestamp}.db"

        source_connection = None
        backup_connection = None

        try:
            # Connect to the current database.
            source_connection = self.get_connection()

            # Create the backup database file.
            backup_connection = sqlite3.connect(backup_file)

            # Safely copy the database into the backup file.
            source_connection.backup(backup_connection)

            logger.info("Database backup created successfully: %s", backup_file)
            return backup_file

        except sqlite3.Error:
            logger.exception("Failed to create database backup.")
            raise

        finally:
            # Close both database connections.
            if backup_connection is not None:
                backup_connection.close()

            if source_connection is not None:
                source_connection.close()

  
        
    def restore_backup(self, backup_file):
        # Resolve and validate the selected backup file.
        backup_file = Path(backup_file).resolve()
        backup_directory = self.backup_path.resolve()

        try:
            backup_file.relative_to(backup_directory)
        except ValueError:
            raise ValueError("Backup file must be inside the backup directory.")

        if not backup_file.is_file():
            raise FileNotFoundError("Backup file does not exist.")

        source_connection = None
        destination_connection = None

        try:
            # Open the backup in read-only mode.
            source_connection = sqlite3.connect(
                f"{backup_file.as_uri()}?mode=ro",
                uri=True
            )

            # Verify backup integrity before restoring it.
            integrity = source_connection.execute(
                "PRAGMA integrity_check"
            ).fetchone()

            if not integrity or integrity[0] != "ok":
                raise sqlite3.DatabaseError("Backup integrity check failed.")

            # Create a safety backup of the current database.
            safety_backup = self.create_backup()

            # Open the current database as the restore destination.
            destination_connection = self.get_connection()

            # Restore the selected backup into the current database.
            source_connection.backup(destination_connection)

            logger.info("Database restored successfully.")
            logger.info("Previous database safety backup: %s", safety_backup)

            return True

        except sqlite3.Error:
            logger.exception("Failed to restore database backup.")
            raise

        finally:
            # Close both database connections.
            if destination_connection is not None:
                destination_connection.close()

            if source_connection is not None:
                source_connection.close()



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

    

    def get_recent_messages(self, limit=50):
        # Validate the requested message limit.
        if not isinstance(limit, int) or isinstance(limit, bool) or limit <= 0:
            raise ValueError("Message limit must be a positive integer.")

        connection = None

        try:
            connection = self.get_connection()

            cursor = connection.execute("""
                SELECT role, content
                FROM (
                    SELECT id, role, content
                    FROM conversations
                    ORDER BY id DESC
                    LIMIT ?
                )
                ORDER BY id ASC
            """, (limit,))

            return [
                {"role": role, "content": content}
                for role, content in cursor.fetchall()
            ]

        except sqlite3.Error:
            logger.exception("Failed to retrieve recent conversation messages.")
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
                # Delete conversation history only.
                connection.execute("DELETE FROM conversations")

            logger.info("Conversation history cleared successfully.")

        except sqlite3.Error:
            logger.exception("Failed to clear conversation history.")
            raise

        finally:
            if connection is not None:
                connection.close()

    def save_memory(self, category, key, value):
        # Validate memory information before saving.
        if not all(
            isinstance(item, str) and item.strip()
            for item in (category, key, value)
        ):
            raise ValueError("Category, key, and value cannot be empty.")

        connection = None

        try:
            connection = self.get_connection()

            with connection:
                # Update existing memory instead of creating duplicates.
                connection.execute("""
                    INSERT INTO memories (category, key, value)
                    VALUES (?, ?, ?)
                    ON CONFLICT(category, key)
                    DO UPDATE SET
                        value = excluded.value,
                        updated_at = CURRENT_TIMESTAMP
                """, (category.strip(), key.strip(), value.strip()))

            logger.info("Memory saved successfully.")
            return True

        except sqlite3.Error:
            logger.exception("Failed to save memory.")
            raise

        finally:
            if connection is not None:
                connection.close()


    def _fetch_memory_rows(self, category=None):
        connection = None

        try:
            connection = self.get_connection()

            query = """
                SELECT id, category, key, value, created_at, updated_at
                FROM memories
            """
            parameters = ()

            if category is not None:
                query += " WHERE category = ?"
                parameters = (category,)

            query += " ORDER BY id ASC"

            cursor = connection.execute(query, parameters)
            return cursor.fetchall()

        except sqlite3.Error:
            logger.exception("Failed to retrieve memory records.")
            raise

        finally:
            if connection is not None:
                connection.close()

    def get_memories(self, category=None):
        rows = self._fetch_memory_rows(category)

        return [
            {
                "category": row[1],
                "key": row[2],
                "value": row[3]
            }
            for row in rows
        ]

    def get_memories_with_metadata(self, category=None):
        rows = self._fetch_memory_rows(category)

        return [
            {
                "id": row[0],
                "category": row[1],
                "key": row[2],
                "value": row[3],
                "created_at": row[4],
                "updated_at": row[5],
                "source": "sqlite_record"
            }
            for row in rows
        ]

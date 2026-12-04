
import tempfile
import sqlite3
import unittest
from pathlib import Path
from unittest.mock import patch

from kiro.services.database_service import DatabaseService


class TestDatabaseService(unittest.TestCase):

    
    def setUp(self):
        # Create a temporary directory for isolated database testing.
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "test_memory.db"

        # Redirect the database service to the temporary database.
        self.database_patch = patch(
            "kiro.services.database_service.DATABASE_PATH",
            str(self.database_path)
        )
        self.database_patch.start()

        # Redirect database backups to the temporary test directory.
        self.backup_patch = patch(
            "kiro.services.database_service.DATABASE_BACKUP_PATH",
            str(Path(self.temp_dir.name) / "backups")
        )
        self.backup_patch.start()

        self.database = DatabaseService()

    def tearDown(self):
        # Stop patches and remove temporary test files.
        self.backup_patch.stop()
        self.database_patch.stop()
        self.temp_dir.cleanup()


    def test_database_initialization(self):
        self.assertTrue(self.database_path.exists())

    def test_save_and_retrieve_message(self):
        self.database.save_message("user", "Hello KIRO!")

        messages = self.database.get_messages()

        self.assertEqual(len(messages), 1)
        self.assertEqual(messages[0]["role"], "user")
        self.assertEqual(messages[0]["content"], "Hello KIRO!")

    def test_save_multiple_messages_in_order(self):
        self.database.save_message("user", "Hello!")
        self.database.save_message("assistant", "Hello! How can I help?")

        messages = self.database.get_messages()

        self.assertEqual(len(messages), 2)
        self.assertEqual(messages[0]["role"], "user")
        self.assertEqual(messages[1]["role"], "assistant")

    def test_invalid_role(self):
        with self.assertRaises(ValueError):
            self.database.save_message("system", "Invalid role")

    def test_empty_message(self):
        with self.assertRaises(ValueError):
            self.database.save_message("user", " ")



    def test_create_backup(self):
        # Save a message before creating the backup.
        self.database.save_message("user", "Backup test message")

        backup_file = self.database.create_backup()

        # Verify that the backup file was created.
        self.assertTrue(backup_file.exists())

        # Verify that the backup contains the saved message.
        connection = sqlite3.connect(backup_file)

        try:
            result = connection.execute(
                "SELECT content FROM conversations"
            ).fetchone()

            self.assertEqual(result[0], "Backup test message")

        finally:
            connection.close()


 
    def test_restore_backup(self):
        # Save the original message and create its backup.
        self.database.save_message("user", "Original message")
        backup_file = self.database.create_backup()

        # Add another message after the backup.
        self.database.save_message("user", "New message")

        # Restore the original database backup.
        result = self.database.restore_backup(backup_file)

        messages = self.database.get_messages()

        # Verify that only the original message remains.
        self.assertTrue(result)
        self.assertEqual(len(messages), 1)
        self.assertEqual(messages[0]["content"], "Original message")

    def test_restore_rejects_file_outside_backup_directory(self):
        # Attempt to restore a file outside the backup directory.
        with self.assertRaises(ValueError):
            self.database.restore_backup(self.database_path)

    def test_restore_rejects_corrupted_backup(self):
        # Create an invalid backup file inside the backup directory.
        corrupted_file = self.database.backup_path / "corrupted.db"
        corrupted_file.write_text("Invalid database content")

        # Verify that corrupted backup restoration is rejected.
        with self.assertRaises(sqlite3.DatabaseError):
            self.database.restore_backup(corrupted_file)


    def test_clear_messages(self):
        self.database.save_message("user", "Test message")
        self.database.clear_messages()

        self.assertEqual(self.database.get_messages(), [])


if __name__ == "__main__":
    unittest.main()

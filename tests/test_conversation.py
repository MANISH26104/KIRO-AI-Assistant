
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from kiro.memory.conversation import ConversationManager


class TestConversationManager(unittest.TestCase):
    def setUp(self):
        # Create an isolated temporary directory for testing.
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "test_memory.db"
        self.backup_path = Path(self.temp_dir.name) / "backups"

        # Redirect database and backup paths to temporary locations.
        self.database_patch = patch(
            "kiro.services.database_service.DATABASE_PATH",
            str(self.database_path)
        )
        self.backup_patch = patch(
            "kiro.services.database_service.DATABASE_BACKUP_PATH",
            str(self.backup_path)
        )

        self.database_patch.start()
        self.backup_patch.start()

        # Initialize the conversation manager.
        self.conversation = ConversationManager()

    def tearDown(self):
        # Stop patches and remove temporary test files.
        self.backup_patch.stop()
        self.database_patch.stop()
        self.temp_dir.cleanup()

    def test_refresh_history(self):
        # Save a message directly to the database.
        self.conversation.database.save_message(
            "user",
            "New database message"
        )

        # Refresh the in-memory conversation history.
        self.conversation.refresh_history()

        self.assertEqual(self.conversation.get_message_count(), 1)
        self.assertEqual(
            self.conversation.get_history()[0]["content"],
            "New database message"
        )

    def test_restore_backup_refreshes_history(self):
        # Save an original message and create its backup.
        self.conversation.add_message("user", "Original message")
        backup_file = self.conversation.database.create_backup()

        # Add another message after creating the backup.
        self.conversation.add_message("user", "New message")

        # Restore the backup through ConversationManager.
        result = self.conversation.restore_backup(backup_file)

        # Verify that in-memory history matches the restored database.
        self.assertTrue(result)
        self.assertEqual(self.conversation.get_message_count(), 1)
        self.assertEqual(
            self.conversation.get_history()[0]["content"],
            "Original message"
        )


if __name__ == "__main__":
    unittest.main()

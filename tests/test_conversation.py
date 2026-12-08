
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


    def test_get_recent_history(self):
        # Add 12 messages to the conversation.
        for number in range(1, 13):
            self.conversation.add_message("user", f"Message {number}")

        # Retrieve only the 10 most recent messages.
        history = self.conversation.get_recent_history()

        self.assertEqual(len(history), 10)
        self.assertEqual(history[0]["content"], "Message 3")
        self.assertEqual(history[-1]["content"], "Message 12")

    def test_get_recent_history_custom_limit(self):
        # Add 5 messages to the conversation.
        for number in range(1, 6):
            self.conversation.add_message("user", f"Message {number}")

        # Retrieve only the 3 most recent messages.
        history = self.conversation.get_recent_history(limit=3)

        self.assertEqual(len(history), 3)
        self.assertEqual(history[0]["content"], "Message 3")

    def test_get_recent_history_invalid_limit(self):
        # Verify that a zero limit is rejected.
        with self.assertRaises(ValueError):
            self.conversation.get_recent_history(limit=0)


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



    def test_save_memory(self):
        # Save a long-term memory through ConversationManager.
        result = self.conversation.save_memory(
            "personal",
            "name",
            "Manish"
        )

        self.assertTrue(result)

        memories = self.conversation.get_memories()

        self.assertEqual(len(memories), 1)
        self.assertEqual(memories[0]["key"], "name")
        self.assertEqual(memories[0]["value"], "Manish")

    def test_get_memories_by_category(self):
        # Save memories in different categories.
        self.conversation.save_memory("personal", "name", "Manish")
        self.conversation.save_memory("personal", "city", "Nagpur")
        self.conversation.save_memory(
            "preferences",
            "language",
            "Python"
        )

        # Retrieve only personal memories.
        memories = self.conversation.get_memories("personal")

        self.assertEqual(len(memories), 2)
        self.assertTrue(
            all(memory["category"] == "personal" for memory in memories)
        )

    def test_memory_persists_after_restart(self):
        # Save a memory using the current conversation manager.
        self.conversation.save_memory("personal", "name", "Manish")

        # Create a new manager to simulate an application restart.
        new_conversation = ConversationManager()

        memories = new_conversation.get_memories()

        self.assertEqual(len(memories), 1)
        self.assertEqual(memories[0]["value"], "Manish")


if __name__ == "__main__":
    unittest.main()

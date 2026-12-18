
import sqlite3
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


    
    def test_in_memory_history_is_limited_to_50_messages(self):
        for number in range(1, 61):
            self.conversation.add_message("user", f"Message {number}")

        history = self.conversation.get_history()

        self.assertEqual(len(history), 50)
        self.assertEqual(history[0]["content"], "Message 11")
        self.assertEqual(history[-1]["content"], "Message 60")

    def test_database_preserves_full_history_when_memory_is_limited(self):
        for number in range(1, 61):
            self.conversation.add_message("user", f"Message {number}")

        memory_history = self.conversation.get_history()
        database_history = self.conversation.database.get_messages()

        self.assertEqual(len(memory_history), 50)
        self.assertEqual(len(database_history), 60)
        self.assertEqual(database_history[0]["content"], "Message 1")
        self.assertEqual(database_history[-1]["content"], "Message 60")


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



    def test_database_initialization_failure(self):
        with patch(
            "kiro.memory.conversation.DatabaseService",
            side_effect=sqlite3.OperationalError("Database unavailable")
        ):
            conversation = ConversationManager()

        self.assertFalse(conversation.database_available)
        self.assertEqual(conversation.get_message_count(), 0)

    def test_messages_preserved_when_database_unavailable(self):
        self.conversation.database = None

        with patch(
            "kiro.memory.conversation.DatabaseService",
            side_effect=sqlite3.OperationalError("Database unavailable")
        ):
            result = self.conversation.add_message(
                "user", "Temporary message"
            )

        self.assertFalse(result)
        self.assertEqual(self.conversation.get_message_count(), 1)
        self.assertEqual(
            self.conversation.get_history()[0]["content"],
            "Temporary message"
        )
        self.assertEqual(
            self.conversation.pending_messages,
            [("user", "Temporary message")]
        )

    def test_pending_messages_saved_after_database_recovery(self):
        original_database = self.conversation.database

        with patch.object(
            original_database,
            "save_message",
            side_effect=sqlite3.OperationalError("Database unavailable")
        ):
            with patch(
                "kiro.memory.conversation.DatabaseService",
                side_effect=sqlite3.OperationalError("Database unavailable")
            ):
                result = self.conversation.add_message(
                    "user", "Recovery message"
                )

        self.assertFalse(result)
        self.assertEqual(len(self.conversation.pending_messages), 1)

        # Accessing memories triggers database reconnection.
        self.conversation.get_memories()

        self.assertTrue(self.conversation.database_available)
        self.assertEqual(self.conversation.pending_messages, [])

        saved_messages = self.conversation.database.get_messages()

        matching_messages = [
            message for message in saved_messages
            if message["content"] == "Recovery message"
        ]

        self.assertEqual(len(matching_messages), 1)



    def test_pending_messages_preserved_when_queue_exceeds_50(self):
        original_database = self.conversation.database
        self.conversation.database = None

        with patch(
            "kiro.memory.conversation.DatabaseService",
            side_effect=sqlite3.OperationalError("Database unavailable")
        ):
            for number in range(1, 61):
                self.conversation.add_message(
                    "user", f"Pending {number}"
                )


        self.assertEqual(len(self.conversation.pending_messages), 60)
        self.assertEqual(self.conversation.get_message_count(), 50)

        # Simulate database reconnection.
        self.conversation.database = None
        self.assertTrue(self.conversation._ensure_database())

        saved_messages = self.conversation.database.get_messages()

        self.assertEqual(len(saved_messages), 60)
        self.assertEqual(saved_messages[0]["content"], "Pending 1")
        self.assertEqual(saved_messages[-1]["content"], "Pending 60")
        self.assertEqual(self.conversation.pending_messages, [])
        self.assertEqual(self.conversation.get_message_count(), 50)




    def test_clear_history_preserves_messages_when_database_unavailable(self):
        self.conversation.add_message("user", "Important message")

        self.conversation.database = None

        with patch(
            "kiro.memory.conversation.DatabaseService",
            side_effect=sqlite3.OperationalError("Database unavailable")
        ):
            result = self.conversation.clear_history()

        self.assertFalse(result)
        self.assertEqual(self.conversation.get_message_count(), 1)
        self.assertEqual(
            self.conversation.get_history()[0]["content"],
            "Important message"
        )


if __name__ == "__main__":
    unittest.main()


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



    def test_get_recent_messages(self):
        for number in range(1, 61):
            self.database.save_message("user", f"Message {number}")

        messages = self.database.get_recent_messages(limit=50)

        self.assertEqual(len(messages), 50)
        self.assertEqual(messages[0]["content"], "Message 11")
        self.assertEqual(messages[-1]["content"], "Message 60")

    def test_get_recent_messages_preserves_order(self):
        self.database.save_message("user", "First")
        self.database.save_message("assistant", "Second")
        self.database.save_message("user", "Third")

        messages = self.database.get_recent_messages(limit=2)

        self.assertEqual(
            [message["content"] for message in messages],
            ["Second", "Third"]
        )

    def test_get_recent_messages_invalid_limit(self):
        invalid_limits = [0, -1, True, "10", None]

        for limit in invalid_limits:
            with self.subTest(limit=limit):
                with self.assertRaises(ValueError):
                    self.database.get_recent_messages(limit=limit)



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



    def test_save_and_retrieve_memory(self):
        # Save a long-term memory.
        self.database.save_memory("personal", "name", "Manish")

        memories = self.database.get_memories()

        self.assertEqual(len(memories), 1)
        self.assertEqual(memories[0]["category"], "personal")
        self.assertEqual(memories[0]["key"], "name")
        self.assertEqual(memories[0]["value"], "Manish")




    def test_database_save_failure(self):
        # Verify SQLite errors are logged and propagated.
        with patch.object(
            self.database,
            "get_connection",
            side_effect=sqlite3.OperationalError("Database unavailable")
        ):
            with self.assertRaises(sqlite3.OperationalError):
                self.database.save_memory(
                    "personal", "name", "Manish"
                )

    def test_database_retrieval_failure(self):
        # Verify memory retrieval handles SQLite connection failures.
        with patch.object(
            self.database,
            "get_connection",
            side_effect=sqlite3.OperationalError("Database unavailable")
        ):
            with self.assertRaises(sqlite3.OperationalError):
                self.database.get_memories()
    




    def test_update_existing_memory(self):
        # Saving the same category and key should update the value.
        self.database.save_memory("personal", "name", "Manish")
        self.database.save_memory("personal", "name", "Rahul")

        memories = self.database.get_memories()

        self.assertEqual(len(memories), 1)
        self.assertEqual(memories[0]["value"], "Rahul")


    def test_prevent_duplicate_memory_records(self):
        # Repeatedly saving the same memory should not create duplicates.
        for _ in range(3):
            self.database.save_memory(
                "personal", "first_name", "Manish"
            )

        memories = self.database.get_memories()

        self.assertEqual(len(memories), 1)
        self.assertEqual(memories[0]["key"], "first_name")
        self.assertEqual(memories[0]["value"], "Manish")


    def test_get_memories_by_category(self):
        # Save memories in different categories.
        self.database.save_memory("personal", "name", "Manish")
        self.database.save_memory("personal", "city", "Nagpur")
        self.database.save_memory("preferences", "language", "Python")

        memories = self.database.get_memories("personal")

        self.assertEqual(len(memories), 2)
        self.assertTrue(
            all(memory["category"] == "personal" for memory in memories)
        )

    def test_invalid_memory_values(self):
        # Reject empty or non-string memory information.
        invalid_values = [
            ("", "name", "Manish"),
            ("personal", "", "Manish"),
            ("personal", "name", ""),
            (" ", "name", "Manish"),
            ("personal", "name", " "),
            (None, "name", "Manish"),
        ]

        for category, key, value in invalid_values:
            with self.subTest(category=category, key=key, value=value):
                with self.assertRaises(ValueError):
                    self.database.save_memory(category, key, value)

    def test_clear_messages_preserves_memories(self):
        # Save both conversation history and long-term memory.
        self.database.save_message("user", "Hello KIRO!")
        self.database.save_memory("personal", "name", "Manish")

        # Clear conversation history.
        self.database.clear_messages()

        # Conversation history should be empty.
        self.assertEqual(self.database.get_messages(), [])

        # Long-term memory should remain available.
        memories = self.database.get_memories()
        self.assertEqual(len(memories), 1)
        self.assertEqual(memories[0]["value"], "Manish")

    def test_backup_and_restore_preserves_memories(self):
        # Save a memory and create a database backup.
        self.database.save_memory("personal", "name", "Manish")
        backup_file = self.database.create_backup()

        # Change the memory after creating the backup.
        self.database.save_memory("personal", "name", "Rahul")

        # Restore the previous database backup.
        result = self.database.restore_backup(backup_file)

        memories = self.database.get_memories()

        # Verify that the original memory was restored.
        self.assertTrue(result)
        self.assertEqual(len(memories), 1)
        self.assertEqual(memories[0]["value"], "Manish")






    def test_get_memories_with_metadata(self):
        self.database.save_memory("personal", "name", "Manish")

        memories = self.database.get_memories_with_metadata()

        self.assertEqual(len(memories), 1)

        memory = memories[0]
        self.assertIsInstance(memory["id"], int)
        self.assertEqual(memory["category"], "personal")
        self.assertEqual(memory["key"], "name")
        self.assertEqual(memory["value"], "Manish")
        self.assertIsNotNone(memory["created_at"])
        self.assertIsNotNone(memory["updated_at"])
        self.assertEqual(memory["source"], "sqlite_record")

    def test_get_memories_with_metadata_by_category(self):
        self.database.save_memory("personal", "name", "Manish")
        self.database.save_memory("preferences", "language", "Python")

        memories = self.database.get_memories_with_metadata("personal")

        self.assertEqual(len(memories), 1)
        self.assertEqual(memories[0]["category"], "personal")

    def test_get_memories_with_metadata_empty_database(self):
        memories = self.database.get_memories_with_metadata()

        self.assertEqual(memories, [])

    def test_get_memories_with_metadata_database_failure(self):
        with patch.object(
            self.database,
            "get_connection",
            side_effect=sqlite3.OperationalError("Database unavailable")
        ):
            with self.assertRaises(sqlite3.OperationalError):
                self.database.get_memories_with_metadata()

    def test_get_memories_backward_compatibility(self):
        self.database.save_memory("personal", "name", "Manish")

        memories = self.database.get_memories()

        self.assertEqual(
            memories,
            [{
                "category": "personal",
                "key": "name",
                "value": "Manish"
            }]
        )






if __name__ == "__main__":
    unittest.main()

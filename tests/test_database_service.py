
import tempfile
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

        self.database = DatabaseService()

    def tearDown(self):
        # Stop the patch and remove temporary test files.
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

    def test_clear_messages(self):
        self.database.save_message("user", "Test message")
        self.database.clear_messages()

        self.assertEqual(self.database.get_messages(), [])


if __name__ == "__main__":
    unittest.main()

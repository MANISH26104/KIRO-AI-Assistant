
import unittest
from unittest.mock import MagicMock

from kiro.services.memory_service import MemoryService


class TestMemoryService(unittest.TestCase):

    def setUp(self):
        # Create mock services to avoid real Ollama and database calls.
        self.ai_service = MagicMock()
        self.conversation_manager = MagicMock()

        self.service = MemoryService(
            self.ai_service,
            self.conversation_manager
        )

    def test_save_valid_memory(self):
        # Simulate a valid fact extracted by the AI.
        self.ai_service.generate_response.return_value = (
            '{"memories": [{"category": "personal", '
            '"key": "favorite_color", "value": "Magenta", '
            '"evidence": "My favorite color is Magenta."}]}'
        )

        result = self.service.extract_and_save(
            "My favorite color is Magenta."
        )

        self.assertEqual(result, 1)
        self.conversation_manager.save_memory.assert_called_once_with(
            "personal",
            "favorite_color",
            "Magenta"
        )

    def test_reject_memory_without_matching_evidence(self):
        # Reject facts that are not supported by the original message.
        self.ai_service.generate_response.return_value = (
            '{"memories": [{"category": "personal", '
            '"key": "favorite_color", "value": "Magenta", '
            '"evidence": "My favorite color is Purple."}]}'
        )

        result = self.service.extract_and_save(
            "My favorite color is Magenta."
        )

        self.assertEqual(result, 0)
        self.conversation_manager.save_memory.assert_not_called()

    def test_reject_value_not_present_in_evidence(self):
        # Reject extracted values that do not match their evidence.
        self.ai_service.generate_response.return_value = (
            '{"memories": [{"category": "personal", '
            '"key": "favorite_color", "value": "Purple", '
            '"evidence": "My favorite color is Magenta."}]}'
        )

        result = self.service.extract_and_save(
            "My favorite color is Magenta."
        )

        self.assertEqual(result, 0)
        self.conversation_manager.save_memory.assert_not_called()

    def test_no_memory_found(self):
        # Handle messages that contain no personal facts.
        self.ai_service.generate_response.return_value = (
            '{"memories": []}'
        )

        result = self.service.extract_and_save("Hello KIRO.")

        self.assertEqual(result, 0)
        self.conversation_manager.save_memory.assert_not_called()

    def test_invalid_json_response(self):
        # Handle invalid JSON returned by the AI.
        self.ai_service.generate_response.return_value = "Invalid JSON"

        result = self.service.extract_and_save(
            "My favorite color is Magenta."
        )

        self.assertEqual(result, 0)
        self.conversation_manager.save_memory.assert_not_called()

    def test_empty_user_message(self):
        # Ignore empty user messages.
        result = self.service.extract_and_save("   ")

        self.assertEqual(result, 0)
        self.ai_service.generate_response.assert_not_called()


if __name__ == "__main__":
    unittest.main()

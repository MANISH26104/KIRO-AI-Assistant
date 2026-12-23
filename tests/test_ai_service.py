
import json
import unittest
import tempfile
import urllib.error

from pathlib import Path
from unittest.mock import patch, MagicMock

from kiro.services import AIService
from kiro.memory.conversation import ConversationManager


class TestAIServiceConnection(unittest.TestCase):

    def setUp(self):
        self.service = AIService()



    @patch("kiro.services.ai_service.AIService.generate_response")
    @patch("kiro.services.ai_service.MemoryService.extract_and_save")
    def test_complete_chat_persistence(
        self, mock_extract, mock_generate
    ):
        mock_generate.return_value = "Python is a great language."

        with tempfile.TemporaryDirectory() as temp_dir:
            database_path = Path(temp_dir) / "test.db"
            backup_path = Path(temp_dir) / "backups"

            with patch(
                "kiro.services.database_service.DATABASE_PATH",
                str(database_path)
            ), patch(
                "kiro.services.database_service.DATABASE_BACKUP_PATH",
                str(backup_path)
            ):
                conversation_manager = ConversationManager()

                result = self.service.chat(
                    "Tell me about Python.",
                    conversation_manager
                )

                self.assertEqual(
                    result,
                    "Python is a great language."
                )

                # Verify both messages are saved in SQLite.
                saved_messages = conversation_manager.database.get_messages()

                self.assertEqual(len(saved_messages), 2)
                self.assertEqual(saved_messages[0]["role"], "user")
                self.assertEqual(
                    saved_messages[0]["content"],
                    "Tell me about Python."
                )
                self.assertEqual(saved_messages[1]["role"], "assistant")
                self.assertEqual(
                    saved_messages[1]["content"],
                    "Python is a great language."
                )

                # Simulate application restart.
                new_conversation_manager = ConversationManager()

                restored_messages = (
                    new_conversation_manager.get_recent_history(limit=50)
                )

                self.assertEqual(len(restored_messages), 2)
                self.assertEqual(
                    restored_messages[0]["content"],
                    "Tell me about Python."
                )
                self.assertEqual(
                    restored_messages[1]["content"],
                    "Python is a great language."
                )



    @patch("kiro.services.ai_service.AIService.generate_response")
    @patch("kiro.services.ai_service.MemoryService.extract_and_save")
    def test_chat_preserves_conversation_continuity(
        self, mock_extract, mock_generate
    ):
        mock_generate.return_value = "Yes, I remember our discussion."

        conversation_manager = MagicMock()
        conversation_manager.get_recent_history.return_value = [
            {"role": "user", "content": "I am learning Python."},
            {"role": "assistant", "content": "That's great!"}
        ]
        conversation_manager.get_memories_with_status.return_value = {
             "status": "ok",
             "memories": [],
             "error": None
        }

        result = self.service.chat(
            "Do you remember what I am learning?",
            conversation_manager
        )

        self.assertEqual(result, "Yes, I remember our discussion.")

        history = mock_generate.call_args.kwargs["conversation_history"]

        self.assertIn(
            {"role": "user", "content": "I am learning Python."},
            history
        )
        self.assertIn(
            {"role": "assistant", "content": "That's great!"},
            history
        )

        conversation_manager.add_message.assert_any_call(
            "user", "Do you remember what I am learning?"
        )
        conversation_manager.add_message.assert_any_call(
            "assistant", "Yes, I remember our discussion."
        )

        mock_extract.assert_called_once()

    @patch("kiro.services.ai_service.AIService.generate_response")
    @patch("kiro.services.ai_service.MemoryService.extract_and_save")
    def test_chat_uses_newly_saved_memory(
        self, mock_extract, mock_generate
    ):
        with tempfile.TemporaryDirectory() as temp_dir:
            database_path = Path(temp_dir) / "test.db"
            backup_path = Path(temp_dir) / "backups"

            with patch(
                "kiro.services.database_service.DATABASE_PATH",
                str(database_path)
            ), patch(
                "kiro.services.database_service.DATABASE_BACKUP_PATH",
                str(backup_path)
            ):
                conversation_manager = ConversationManager()

                self.assertIsNotNone(conversation_manager.database)

                def save_memory_from_prompt(user_message):
                    if "favourite programming language is Python" in user_message:
                        return conversation_manager.save_memory(
                            "preferences",
                            "language",
                            "Python"
                        )

                mock_extract.side_effect = save_memory_from_prompt

                mock_generate.side_effect = [
                    "I will remember that your favourite language is Python.",
                    "Your favourite programming language is Python."
                ]

                first_result = self.service.chat(
                    "My favourite programming language is Python.",
                    conversation_manager
                )

                self.assertIsNotNone(first_result)

                memories = conversation_manager.get_memories()

                self.assertEqual(len(memories), 1)
                self.assertEqual(memories[0]["value"], "Python")

                second_result = self.service.chat(
                    "What is my favourite programming language?",
                    conversation_manager
                )

                self.assertEqual(
                    second_result,
                    "Your favourite programming language is Python."
                )

                second_history = mock_generate.call_args_list[1].kwargs[
                    "conversation_history"
                ]

                memory_context = second_history[0]["content"]

                self.assertIn("Python", memory_context)
                self.assertIn("<stored_memories>", memory_context)
                self.assertIn("</stored_memories>", memory_context)

                self.assertEqual(mock_generate.call_count, 2)
                self.assertEqual(mock_extract.call_count, 2)

    @patch("kiro.services.ai_service.urllib.request.urlopen")
    def test_connection_and_model_available(self, mock_urlopen):
        response = MagicMock()
        response.status = 200
        response.read.return_value = json.dumps({
            "models": [
                {"name": self.service.model_name}
            ]
        }).encode("utf-8")

        mock_urlopen.return_value.__enter__.return_value = response

        status = self.service.get_status()

        self.assertTrue(status["connected"])
        self.assertTrue(status["model_available"])
        mock_urlopen.assert_called_once()

    @patch("kiro.services.ai_service.urllib.request.urlopen")
    def test_connection_without_model(self, mock_urlopen):
        response = MagicMock()
        response.status = 200
        response.read.return_value = b'{"models": []}'

        mock_urlopen.return_value.__enter__.return_value = response

        status = self.service.get_status()

        self.assertTrue(status["connected"])
        self.assertFalse(status["model_available"])

    @patch("kiro.services.ai_service.urllib.request.urlopen")
    def test_invalid_ollama_json_structure(self, mock_urlopen):
        response = MagicMock()
        response.status = 200
        response.read.return_value = b'["unexpected", "data"]'

        mock_urlopen.return_value.__enter__.return_value = response

        result = self.service._get_models()

        self.assertIsNone(result)
        self.assertFalse(self.service.is_connected)

    @patch("kiro.services.ai_service.urllib.request.urlopen")
    def test_missing_ollama_models_list(self, mock_urlopen):
        response = MagicMock()
        response.status = 200
        response.read.return_value = b'{"unexpected": "data"}'

        mock_urlopen.return_value.__enter__.return_value = response

        result = self.service._get_models()

        self.assertIsNone(result)
        self.assertFalse(self.service.is_connected)

    @patch("kiro.services.ai_service.urllib.request.urlopen")
    def test_connection_failure(self, mock_urlopen):
        mock_urlopen.side_effect = urllib.error.URLError(
            "Server unavailable"
        )

        status = self.service.get_status()

        self.assertFalse(status["connected"])
        self.assertFalse(status["model_available"])

    @patch("kiro.services.ai_service.urllib.request.urlopen")
    def test_valid_ai_response(self, mock_urlopen):
        response = MagicMock()
        response.status = 200
        response.read.return_value = json.dumps({
            "message": {
                "content": "Hello! I am KIRO."
            }
        }).encode("utf-8")

        mock_urlopen.return_value.__enter__.return_value = response

        result = self.service.generate_response("Hello")

        self.assertEqual(result, "Hello! I am KIRO.")
        self.assertTrue(self.service.is_connected)

    @patch("kiro.services.ai_service.logger.info")
    @patch("kiro.services.ai_service.time.perf_counter")
    @patch("kiro.services.ai_service.urllib.request.urlopen")
    def test_response_time_logging(
        self, mock_urlopen, mock_timer, mock_logger
    ):
        response = MagicMock()
        response.status = 200
        response.read.return_value = json.dumps({
            "message": {"content": "KIRO performance test."}
        }).encode("utf-8")

        mock_urlopen.return_value.__enter__.return_value = response
        mock_timer.side_effect = [10.0, 11.5]

        result = self.service.generate_response("Hello")

        self.assertEqual(result, "KIRO performance test.")
        mock_logger.assert_called_once_with(
            "AI response generated successfully in %.2f seconds.",
            1.5
        )

    @patch("kiro.services.ai_service.urllib.request.urlopen")
    def test_invalid_response_structure(self, mock_urlopen):
        response = MagicMock()
        response.status = 200
        response.read.return_value = b'{"unexpected": "data"}'

        mock_urlopen.return_value.__enter__.return_value = response

        result = self.service.generate_response("Hello")

        self.assertIsNone(result)
        self.assertFalse(self.service.is_connected)
        mock_urlopen.assert_called_once()

    @patch("kiro.services.ai_service.urllib.request.urlopen")
    def test_empty_ai_response(self, mock_urlopen):
        response = MagicMock()
        response.status = 200
        response.read.return_value = b'{"message": {"content": "   "}}'

        mock_urlopen.return_value.__enter__.return_value = response

        result = self.service.generate_response("Hello")

        self.assertIsNone(result)
        self.assertFalse(self.service.is_connected)
        mock_urlopen.assert_called_once()

    @patch("kiro.services.ai_service.urllib.request.urlopen")
    def test_invalid_json_response(self, mock_urlopen):
        response = MagicMock()
        response.status = 200
        response.read.return_value = b"Invalid JSON"

        mock_urlopen.return_value.__enter__.return_value = response

        result = self.service.generate_response("Hello")

        self.assertIsNone(result)
        self.assertFalse(self.service.is_connected)
        mock_urlopen.assert_called_once()

    @patch("kiro.services.ai_service.urllib.request.urlopen")
    def test_http_error(self, mock_urlopen):
        mock_urlopen.side_effect = urllib.error.HTTPError(
            "http://localhost:11434/api/chat",
            500,
            "Internal Server Error",
            {},
            None
        )

        result = self.service.generate_response("Hello")

        self.assertIsNone(result)
        self.assertFalse(self.service.is_connected)

    @patch("kiro.services.ai_service.time.sleep")
    @patch("kiro.services.ai_service.urllib.request.urlopen")
    def test_http_429_retries_successfully(
        self, mock_urlopen, mock_sleep
    ):
        success_context = MagicMock()
        success_context.__enter__.return_value.status = 200
        success_context.__enter__.return_value.read.return_value = json.dumps({
            "message": {"content": "KIRO recovered after rate limit."}
        }).encode("utf-8")

        mock_urlopen.side_effect = [
            urllib.error.HTTPError(
                "http://localhost:11434/api/chat",
                429,
                "Too Many Requests",
                {},
                None
            ),
            success_context
        ]

        result = self.service.generate_response("Hello")

        self.assertEqual(result, "KIRO recovered after rate limit.")
        self.assertTrue(self.service.is_connected)
        self.assertEqual(mock_urlopen.call_count, 2)
        mock_sleep.assert_called_once_with(self.service.retry_delay)

    @patch("kiro.services.ai_service.time.sleep")
    @patch("kiro.services.ai_service.urllib.request.urlopen")
    def test_http_503_retries_successfully(
        self, mock_urlopen, mock_sleep
    ):
        success_context = MagicMock()
        success_context.__enter__.return_value.status = 200
        success_context.__enter__.return_value.read.return_value = json.dumps({
            "message": {"content": "KIRO recovered after server error."}
        }).encode("utf-8")

        mock_urlopen.side_effect = [
            urllib.error.HTTPError(
                "http://localhost:11434/api/chat",
                503,
                "Service Unavailable",
                {},
                None
            ),
            success_context
        ]

        result = self.service.generate_response("Hello")

        self.assertEqual(result, "KIRO recovered after server error.")
        self.assertTrue(self.service.is_connected)
        self.assertEqual(mock_urlopen.call_count, 2)
        mock_sleep.assert_called_once_with(self.service.retry_delay)

    @patch("kiro.services.ai_service.time.sleep")
    @patch("kiro.services.ai_service.urllib.request.urlopen")
    def test_retry_exhaustion(self, mock_urlopen, mock_sleep):
        mock_urlopen.side_effect = urllib.error.URLError(
            "Connection unavailable"
        )

        result = self.service.generate_response("Hello")

        self.assertIsNone(result)
        self.assertFalse(self.service.is_connected)
        self.assertEqual(
            mock_urlopen.call_count,
            self.service.max_retries + 1
        )
        self.assertEqual(
            mock_sleep.call_count,
            self.service.max_retries
        )

    @patch("kiro.services.ai_service.time.sleep")
    @patch("kiro.services.ai_service.urllib.request.urlopen")
    def test_connection_recovery_after_failure(
        self, mock_urlopen, mock_sleep
    ):
        success_context = MagicMock()
        success_context.__enter__.return_value.status = 200
        success_context.__enter__.return_value.read.return_value = json.dumps({
            "message": {"content": "KIRO recovered successfully."}
        }).encode("utf-8")

        mock_urlopen.side_effect = [
            urllib.error.URLError("Temporary connection failure"),
            success_context
        ]

        result = self.service.generate_response("Hello")

        self.assertEqual(result, "KIRO recovered successfully.")
        self.assertTrue(self.service.is_connected)
        self.assertEqual(mock_urlopen.call_count, 2)
        mock_sleep.assert_called_once_with(self.service.retry_delay)

    @patch("kiro.services.ai_service.time.sleep")
    @patch("kiro.services.ai_service.urllib.request.urlopen")
    def test_timeout_recovery(self, mock_urlopen, mock_sleep):
        success_context = MagicMock()
        success_context.__enter__.return_value.status = 200
        success_context.__enter__.return_value.read.return_value = json.dumps({
            "message": {"content": "KIRO response after timeout."}
        }).encode("utf-8")

        mock_urlopen.side_effect = [
            TimeoutError("Request timed out"),
            success_context
        ]

        result = self.service.generate_response("Hello")

        self.assertEqual(result, "KIRO response after timeout.")
        self.assertTrue(self.service.is_connected)
        self.assertEqual(mock_urlopen.call_count, 2)
        mock_sleep.assert_called_once_with(self.service.retry_delay)

    @patch("kiro.services.ai_service.time.sleep")
    @patch("kiro.services.ai_service.urllib.request.urlopen")
    def test_http_400_does_not_retry(
        self, mock_urlopen, mock_sleep
    ):
        mock_urlopen.side_effect = urllib.error.HTTPError(
            "http://localhost:11434/api/chat",
            400,
            "Bad Request",
            {},
            None
        )

        result = self.service.generate_response("Hello")

        self.assertIsNone(result)
        self.assertFalse(self.service.is_connected)
        mock_urlopen.assert_called_once()
        mock_sleep.assert_not_called()

    @patch("kiro.services.ai_service.AIService.generate_response")
    @patch("kiro.services.ai_service.MemoryService.extract_and_save")
    def test_chat_includes_saved_memories(
        self, mock_extract, mock_generate
    ):
        mock_generate.return_value = "Your name is Manish."

        conversation_manager = MagicMock()
        conversation_manager.get_recent_history.return_value = []
        conversation_manager.get_memories_with_status.return_value = {
            "status": "ok",
            "memories": [
                {
                    "id": 1,
                    "category": "personal",
                    "key": "name",
                    "value": "Manish",
                    "source": "sqlite_record"
                }
            ],
            "error": None
        }

        result = self.service.chat(
            "What is my name?",
            conversation_manager
        )

        self.assertEqual(result, "Your name is Manish.")

        history = mock_generate.call_args.kwargs["conversation_history"]
        self.assertEqual(history[0]["role"], "system")
        self.assertIn("Manish", history[0]["content"])

        conversation_manager.add_message.assert_any_call(
            "user", "What is my name?"
        )
        conversation_manager.add_message.assert_any_call(
            "assistant", "Your name is Manish."
        )

        mock_extract.assert_called_once_with("What is my name?")

    @patch("kiro.services.ai_service.AIService.generate_response")
    @patch("kiro.services.ai_service.MemoryService.extract_and_save")
    def test_chat_includes_multiple_memories(
        self, mock_extract, mock_generate
    ):
        mock_generate.return_value = "Your favourite language is Python."

        conversation_manager = MagicMock()
        conversation_manager.get_recent_history.return_value = []
        conversation_manager.get_memories_with_status.return_value = {
            "status": "ok",
            "memories": [
                {
                    "id": 1,
                    "category": "personal",
                    "key": "name",
                    "value": "Manish",
                    "source": "sqlite_record"
                },
                {
                    "id": 2,
                    "category": "preferences",
                    "key": "language",
                    "value": "Python",
                    "source": "sqlite_record"
                }
            ],
            "error": None
        }

        self.service.chat(
            "What is my favourite language?",
            conversation_manager
        )

        history = mock_generate.call_args.kwargs["conversation_history"]
        memory_context = history[0]["content"]

        self.assertNotIn("Manish", memory_context)
        self.assertIn("Python", memory_context)
        self.assertIn("<stored_memories>", memory_context)
        self.assertIn("</stored_memories>", memory_context)


    
    @patch("kiro.services.ai_service.AIService.generate_response")
    @patch("kiro.services.ai_service.MemoryService.extract_and_save")
    def test_chat_without_memories(
        self, mock_extract, mock_generate
    ):
        mock_generate.return_value = "Hello! How can I help?"

        conversation_manager = MagicMock()
        conversation_manager.get_recent_history.return_value = [
            {"role": "user", "content": "Hello"}
        ]
        conversation_manager.get_memories_with_status.return_value = {
            "status": "ok",
            "memories": [],
            "error": None
        }

        result = self.service.chat("Hi", conversation_manager)

        self.assertEqual(result, "Hello! How can I help?")

        history = mock_generate.call_args.kwargs["conversation_history"]

        self.assertEqual(len(history), 2)
        self.assertEqual(history[0]["role"], "system")

        self.assertIn(
            "SQLite-based long-term memory",
            history[0]["content"]
        )
        self.assertIn(
            "No relevant verified SQLite memory records found.",
            history[0]["content"]
        )
        self.assertIn("<stored_memories>", history[0]["content"])
        self.assertIn("</stored_memories>", history[0]["content"])

        self.assertEqual(history[1]["role"], "user")
        self.assertEqual(history[1]["content"], "Hello")




    @patch("kiro.services.ai_service.MemoryService.extract_and_save")
    @patch("kiro.services.ai_service.AIService.generate_response")
    def test_chat_survives_memory_extraction_failure(
        self, mock_generate, mock_extract
    ):
        mock_generate.return_value = "Hello! I am KIRO."
        mock_extract.side_effect = RuntimeError("Memory extraction failed")

        conversation_manager = MagicMock()
        conversation_manager.get_recent_history.return_value = []
        conversation_manager.get_memories.return_value = []

        result = self.service.chat("Hello", conversation_manager)

        self.assertEqual(result, "Hello! I am KIRO.")

        conversation_manager.add_message.assert_any_call(
            "user", "Hello"
        )
        conversation_manager.add_message.assert_any_call(
            "assistant", "Hello! I am KIRO."
        )

        mock_extract.assert_called_once_with("Hello")

    @patch("kiro.services.ai_service.MemoryService.extract_and_save")
    @patch("kiro.services.ai_service.AIService.generate_response")
    def test_chat_skips_memory_extraction_for_invalid_response(
        self, mock_generate, mock_extract
    ):
        mock_generate.return_value = None

        conversation_manager = MagicMock()
        conversation_manager.get_recent_history.return_value = []
        conversation_manager.get_memories.return_value = []

        result = self.service.chat("Hello", conversation_manager)

        self.assertIsNone(result)

        conversation_manager.add_message.assert_not_called()
        mock_extract.assert_not_called()


if __name__ == "__main__":
    unittest.main()

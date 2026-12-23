import tempfile
from pathlib import Path
from unittest.mock import patch

from kiro.memory.conversation import ConversationManager


import unittest
from unittest.mock import MagicMock

from kiro.services.memory_service import MemoryService


class TestMemoryService(unittest.TestCase):

    def setUp(self):
        self.ai_service = MagicMock()
        self.conversation_manager = MagicMock()
        self.conversation_manager.save_memory.return_value = True

        self.service = MemoryService(
            self.ai_service,
            self.conversation_manager
        )

    def test_retrieve_exact_keyword_match(self):
        self.conversation_manager.get_memories_with_status.return_value = {
            "status": "ok",
            "memories": [
                {
                    "id": 1,
                    "category": "hardware",
                    "key": "laptop_gpu",
                    "value": "RTX 2050",
                    "source": "sqlite_record"
                },
                {
                    "id": 2,
                    "category": "personal",
                    "key": "surname",
                    "value": "Dighore",
                    "source": "sqlite_record"
                }
            ],
            "error": None
        }

        result = self.service.retrieve_relevant_memories(
            "What is my laptop GPU?"
        )

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["key"], "laptop_gpu")
        self.assertEqual(result[0]["source"], "sqlite_record")



    def test_retrieve_partial_keyword_match(self):
        self.conversation_manager.get_memories_with_status.return_value = {
            "status": "ok",
            "memories": [
                {
                    "id": 1,
                    "category": "education",
                    "key": "computer_engineering",
                    "value": "Diploma",
                    "source": "sqlite_record"
                }
            ],
            "error": None
        }

        result = self.service.retrieve_relevant_memories("comput")

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["key"], "computer_engineering")



    def test_retrieve_memories_by_relevance_ranking(self):
        self.conversation_manager.get_memories_with_status.return_value = {
            "status": "ok",
            "memories": [
                {
                    "id": 1,
                    "category": "personal",
                    "key": "surname",
                    "value": "Dighore",
                    "source": "sqlite_record"
                },
                {
                    "id": 2,
                    "category": "hardware",
                    "key": "laptop_gpu",
                    "value": "NVIDIA RTX 2050",
                    "source": "sqlite_record"
                },
                {
                    "id": 3,
                    "category": "education",
                    "key": "course",
                    "value": "Computer Engineering",
                    "source": "sqlite_record"
                }
            ],
            "error": None
        }

        result = self.service.retrieve_relevant_memories(
            "Tell me about my laptop GPU"
        )

        self.assertGreaterEqual(len(result), 1)
        self.assertEqual(result[0]["key"], "laptop_gpu")


    def test_exclude_unrelated_memories(self):
        self.conversation_manager.get_memories_with_status.return_value = {
            "status": "ok",
            "memories": [
                {
                    "id": 1,
                    "category": "hardware",
                    "key": "laptop_gpu",
                    "value": "RTX 2050",
                    "source": "sqlite_record"
                },
                {
                    "id": 2,
                    "category": "personal",
                    "key": "surname",
                    "value": "Dighore",
                    "source": "sqlite_record"
                }
            ],
            "error": None
        }

        result = self.service.retrieve_relevant_memories(
            "Tell me about my laptop"
        )

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["key"], "laptop_gpu")



    def test_retrieve_memories_respects_limit(self):
        self.conversation_manager.get_memories_with_status.return_value = {
            "status": "ok",
            "memories": [
                {
                    "id": index + 1,
                    "category": "hardware",
                    "key": f"laptop_{index}",
                    "value": "RTX laptop",
                    "source": "sqlite_record"
                }
                for index in range(7)
            ],
            "error": None
        }

        result = self.service.retrieve_relevant_memories(
            "laptop",
            limit=5
        )

        self.assertEqual(len(result), 5)


    def test_empty_query_returns_empty_list(self):
        result = self.service.retrieve_relevant_memories("   ")

        self.assertEqual(result, [])
        self.conversation_manager.get_memories.assert_not_called()

    def test_invalid_memory_retrieval_limit(self):
        for limit in (0, -1, 1.5, True):
            with self.subTest(limit=limit):
                with self.assertRaises(ValueError):
                    self.service.retrieve_relevant_memories(
                        "laptop",
                        limit=limit
                    )

    def test_memory_retrieval_database_failure(self):
        self.conversation_manager.get_memories.side_effect = RuntimeError(
            "Database unavailable"
        )

        result = self.service.retrieve_relevant_memories("laptop")

        self.assertEqual(result, [])




    def test_save_valid_memory(self):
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
            "personal", "favorite_color", "Magenta"
        )

    def test_reject_memory_without_matching_evidence(self):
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
        self.ai_service.generate_response.return_value = '{"memories": []}'

        result = self.service.extract_and_save("Hello KIRO.")

        self.assertEqual(result, 0)
        self.conversation_manager.save_memory.assert_not_called()

    def test_invalid_json_response(self):
        self.ai_service.generate_response.return_value = "Invalid JSON"

        result = self.service.extract_and_save(
            "My favorite color is Magenta."
        )

        self.assertEqual(result, 0)
        self.conversation_manager.save_memory.assert_not_called()

    def test_empty_user_message(self):
        result = self.service.extract_and_save("   ")

        self.assertEqual(result, 0)
        self.ai_service.generate_response.assert_not_called()

    def test_parse_markdown_wrapped_json(self):
        # Accept JSON surrounded by Markdown code fences.
        self.ai_service.generate_response.return_value = (
            '```json\n'
            '{"memories": [{"category": "personal", '
            '"key": "surname", "value": "Dighore", '
            '"evidence": "My surname is Dighore."}]}\n'
            '```'
        )

        result = self.service.extract_and_save("My surname is Dighore.")

        self.assertEqual(result, 1)
        self.conversation_manager.save_memory.assert_called_once_with(
            "personal", "surname", "Dighore"
        )

    def test_parse_json_with_extra_text(self):
        # Accept valid JSON surrounded by extra response text.
        self.ai_service.generate_response.return_value = (
            'Here is the extracted data:\n'
            '{"memories": [{"category": "personal", '
            '"key": "surname", "value": "Dighore", '
            '"evidence": "My surname is Dighore."}]}\n'
            'Extraction complete.'
        )

        result = self.service.extract_and_save("My surname is Dighore.")

        self.assertEqual(result, 1)
        self.conversation_manager.save_memory.assert_called_once()

    def test_normalize_memory_keys(self):
        # Different key formats should produce one normalized key.
        self.ai_service.generate_response.return_value = (
            '{"memories": ['
            '{"category": "personal", "key": "Favorite Color", '
            '"value": "Blue", "evidence": "My favorite color is Blue."},'
            '{"category": "personal", "key": "favorite-color", '
            '"value": "Magenta", "evidence": "My favorite color is Magenta."}'
            ']}'
        )

        result = self.service.extract_and_save(
            "My favorite color is Blue. My favorite color is Magenta."
        )

        self.assertEqual(result, 2)

        calls = self.conversation_manager.save_memory.call_args_list

        self.assertEqual(calls[0].args[:2], ("personal", "favorite_color"))
        self.assertEqual(calls[1].args[:2], ("personal", "favorite_color"))

    def test_existing_memory_key_can_be_updated(self):
        # The same normalized key is passed to the database for an update.
        self.ai_service.generate_response.return_value = (
            '{"memories": [{"category": "personal", '
            '"key": "favorite-color", "value": "Magenta", '
            '"evidence": "My favorite color is Magenta."}]}'
        )

        result = self.service.extract_and_save(
            "My favorite color is Magenta."
        )

        self.assertEqual(result, 1)
        self.conversation_manager.save_memory.assert_called_once_with(
            "personal", "favorite_color", "Magenta"
        )

    def test_accept_evidence_with_punctuation_difference(self):
        # Evidence should match even when punctuation differs.
        self.ai_service.generate_response.return_value = (
            '{"memories": [{"category": "personal", '
            '"key": "surname", "value": "Dighore", '
            '"evidence": "My surname is Dighore"}]}'
        )

        result = self.service.extract_and_save(
            "My surname is Dighore."
        )

        self.assertEqual(result, 1)
        self.conversation_manager.save_memory.assert_called_once_with(
            "personal", "surname", "Dighore"
        )

    def test_accept_evidence_with_extra_whitespace(self):
        # Evidence should match despite repeated whitespace.
        self.ai_service.generate_response.return_value = (
            '{"memories": [{"category": "personal", '
            '"key": "surname", "value": "Dighore", '
            '"evidence": "My surname is Dighore."}]}'
        )

        result = self.service.extract_and_save(
            "My surname is  Dighore."
        )

        self.assertEqual(result, 1)
        self.conversation_manager.save_memory.assert_called_once_with(
            "personal", "surname", "Dighore"
        )



    def test_ai_extraction_failure(self):
        # Memory extraction should fail safely if the AI service raises an error.
        self.ai_service.generate_response.side_effect = RuntimeError(
            "AI service unavailable"
        )

        result = self.service.extract_and_save(
            "My name is Manish."
        )

        self.assertEqual(result, 0)
        self.conversation_manager.save_memory.assert_not_called()

    def test_database_save_failure(self):
        # A database failure should not crash memory extraction.
        self.ai_service.generate_response.return_value = (
            '{"memories": [{"category": "personal", '
            '"key": "name", "value": "Manish", '
            '"evidence": "My name is Manish."}]}'
        )

        self.conversation_manager.save_memory.side_effect = RuntimeError(
            "Database unavailable"
        )

        result = self.service.extract_and_save(
            "My name is Manish."
        )

        self.assertEqual(result, 0)
        self.conversation_manager.save_memory.assert_called_once()

    def test_continue_saving_after_one_memory_fails(self):
        # A failed memory should not prevent the next valid memory from saving.
        self.ai_service.generate_response.return_value = (
            '{"memories": ['
            '{"category": "personal", "key": "name", '
            '"value": "Manish", "evidence": "My name is Manish."},'
            '{"category": "personal", "key": "surname", '
            '"value": "Dighore", "evidence": "My surname is Dighore."}'
            ']}'
        )

        self.conversation_manager.save_memory.side_effect = [
            RuntimeError("Database write failed"),
            True
        ]

        result = self.service.extract_and_save(
            "My name is Manish. My surname is Dighore."
        )

        self.assertEqual(result, 1)
        self.assertEqual(
            self.conversation_manager.save_memory.call_count, 2
        )

    def test_invalid_memories_structure(self):
        # Reject invalid memories data instead of crashing.
        self.ai_service.generate_response.return_value = (
            '{"memories": "invalid"}'
        )

        result = self.service.extract_and_save(
            "My name is Manish."
        )

        self.assertEqual(result, 0)
        self.conversation_manager.save_memory.assert_not_called()



    def test_maximum_five_memories_saved(self):
        # KIRO must save no more than five memories.
        self.ai_service.generate_response.return_value = (
            '{"memories": ['
            '{"category": "personal", "key": "name", '
            '"value": "Manish", "evidence": "My name is Manish."},'
            '{"category": "personal", "key": "surname", '
            '"value": "Dighore", "evidence": "My surname is Dighore."},'
            '{"category": "personal", "key": "city", '
            '"value": "Nagpur", "evidence": "My city is Nagpur."},'
            '{"category": "personal", "key": "role", '
            '"value": "Developer", "evidence": "My role is Developer."},'
            '{"category": "personal", "key": "project", '
            '"value": "KIRO", "evidence": "My project is KIRO."},'
            '{"category": "personal", "key": "color", '
            '"value": "Blue", "evidence": "My favorite color is Blue."}'
            ']}'
        )

        result = self.service.extract_and_save(
            "My name is Manish. My surname is Dighore. "
            "My city is Nagpur. My role is Developer. "
            "My project is KIRO. My favorite color is Blue."
        )

        self.assertEqual(result, 5)
        self.assertEqual(
            self.conversation_manager.save_memory.call_count, 5
        )

    def test_reject_memory_with_missing_or_invalid_fields(self):
        # Reject memories with missing or invalid required fields.
        self.ai_service.generate_response.return_value = (
            '{"memories": ['
            '{"key": "name", "value": "Manish", '
            '"evidence": "My name is Manish."},'
            '{"category": "personal", "value": "Manish", '
            '"evidence": "My name is Manish."},'
            '{"category": "personal", "key": "name", '
            '"evidence": "My name is Manish."},'
            '{"category": "personal", "key": "name", '
            '"value": "Manish"},'
            '{"category": "personal", "key": "name", '
            '"value": null, "evidence": "My name is Manish."}'
            ']}'
        )

        result = self.service.extract_and_save(
            "My name is Manish."
        )

        self.assertEqual(result, 0)
        self.conversation_manager.save_memory.assert_not_called()

    def test_reject_non_string_ai_response(self):
        # Non-string AI responses must be handled safely.
        for response in (None, [], {}):
            with self.subTest(response=response):
                self.ai_service.generate_response.return_value = response
                self.conversation_manager.save_memory.reset_mock()

                result = self.service.extract_and_save(
                    "My name is Manish."
                )

                self.assertEqual(result, 0)
                self.conversation_manager.save_memory.assert_not_called()

    def test_existing_memories_preserved_after_ai_failure(self):
        # An AI extraction failure must not modify existing memories.
        with tempfile.TemporaryDirectory() as temp_dir:
            database_path = Path(temp_dir) / "test_memory.db"
            backup_path = Path(temp_dir) / "backups"

            with patch(
                "kiro.services.database_service.DATABASE_PATH",
                str(database_path)
            ), patch(
                "kiro.services.database_service.DATABASE_BACKUP_PATH",
                str(backup_path)
            ):
                conversation_manager = ConversationManager()
                conversation_manager.save_memory(
                    "personal", "name", "Manish"
                )

                ai_service = MagicMock()
                ai_service.generate_response.side_effect = RuntimeError(
                    "AI service unavailable"
                )

                memory_service = MemoryService(
                    ai_service,
                    conversation_manager
                )

                result = memory_service.extract_and_save(
                    "My surname is Dighore."
                )

                memories = conversation_manager.get_memories()

                self.assertEqual(result, 0)
                self.assertEqual(len(memories), 1)
                self.assertEqual(memories[0]["category"], "personal")
                self.assertEqual(memories[0]["key"], "name")
                self.assertEqual(memories[0]["value"], "Manish")



    def test_reject_question_as_memory(self):
        # A question must not create a personal memory.
        self.ai_service.generate_response.return_value = (
            '{"memories": [{"category": "personal", '
            '"key": "favorite_color", "value": "Blue", '
            '"evidence": "Is my favorite color Blue?"}]}'
        )

        result = self.service.extract_and_save(
            "Is my favorite color Blue?"
        )

        self.assertEqual(result, 0)
        self.conversation_manager.save_memory.assert_not_called()


    def test_reject_hypothetical_statement_as_memory(self):
        # A hypothetical statement must not create a personal memory.
        self.ai_service.generate_response.return_value = (
            '{"memories": [{"category": "personal", '
            '"key": "favorite_color", "value": "Blue", '
            '"evidence": "If my favorite color were Blue."}]}'
        )

        result = self.service.extract_and_save(
            "If my favorite color were Blue."
        )

        self.assertEqual(result, 0)
        self.conversation_manager.save_memory.assert_not_called()

    def test_reject_negated_claim_as_memory(self):
        # A negated claim must not create a personal memory.
        self.ai_service.generate_response.return_value = (
            '{"memories": [{"category": "personal", '
            '"key": "favorite_color", "value": "Blue", '
            '"evidence": "My favorite color is not Blue."}]}'
        )

        result = self.service.extract_and_save(
            "My favorite color is not Blue."
        )

        self.assertEqual(result, 0)
        self.conversation_manager.save_memory.assert_not_called()



    def test_end_to_end_duplicate_memory_prevention(self):
        # Use an isolated temporary SQLite database.
        with tempfile.TemporaryDirectory() as temp_dir:
            database_path = Path(temp_dir) / "test_memory.db"
            backup_path = Path(temp_dir) / "backups"

            with patch(
                "kiro.services.database_service.DATABASE_PATH",
                str(database_path)
            ), patch(
                "kiro.services.database_service.DATABASE_BACKUP_PATH",
                str(backup_path)
            ):
                conversation_manager = ConversationManager()

                ai_service = MagicMock()
                ai_service.generate_response.side_effect = [
                    '{"memories": [{"category": "Personal", '
                    '"key": "First Name", "value": "Manish", '
                    '"evidence": "My first name is Manish."}]}',

                    '{"memories": [{"category": "personal", '
                    '"key": "first_name", "value": "Manish", '
                    '"evidence": "My first name is Manish."}]}'
                ]

                memory_service = MemoryService(
                    ai_service,
                    conversation_manager
                )

                message = "My first name is Manish."

                memory_service.extract_and_save(message)
                memory_service.extract_and_save(message)

                memories = conversation_manager.get_memories()

                self.assertEqual(len(memories), 1)
                self.assertEqual(memories[0]["category"], "personal")
                self.assertEqual(memories[0]["key"], "first_name")
                self.assertEqual(memories[0]["value"], "Manish")




    def test_end_to_end_memory_update(self):
        # Use an isolated temporary SQLite database.
        with tempfile.TemporaryDirectory() as temp_dir:
            database_path = Path(temp_dir) / "test_memory.db"
            backup_path = Path(temp_dir) / "backups"

            with patch(
                "kiro.services.database_service.DATABASE_PATH",
                str(database_path)
            ), patch(
                "kiro.services.database_service.DATABASE_BACKUP_PATH",
                str(backup_path)
            ):
                conversation_manager = ConversationManager()

                ai_service = MagicMock()
                ai_service.generate_response.side_effect = [
                    '{"memories": [{"category": "personal", '
                    '"key": "favorite_color", "value": "Blue", '
                    '"evidence": "My favorite color is Blue."}]}',

                    '{"memories": [{"category": "personal", '
                    '"key": "favorite_color", "value": "Magenta", '
                    '"evidence": "My favorite color is Magenta."}]}'
                ]

                memory_service = MemoryService(
                    ai_service,
                    conversation_manager
                )

                first_result = memory_service.extract_and_save(
                    "My favorite color is Blue."
                )

                second_result = memory_service.extract_and_save(
                    "My favorite color is Magenta."
                )

                memories = conversation_manager.get_memories()

                self.assertEqual(first_result, 1)
                self.assertEqual(second_result, 1)
                self.assertEqual(len(memories), 1)
                self.assertEqual(memories[0]["category"], "personal")
                self.assertEqual(memories[0]["key"], "favorite_color")
                self.assertEqual(memories[0]["value"], "Magenta")




if __name__ == "__main__":
    unittest.main()

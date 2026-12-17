
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from io import StringIO
from contextlib import redirect_stdout

from kiro.main import main


class FakeConversation:
    def __init__(self, statuses):
        self.statuses = iter(statuses)

    @property
    def database_available(self):
        return next(self.statuses)


class FakeKiroEngine:
    def __init__(self, statuses):
        self.conversation = FakeConversation(statuses)
        self.ai_service = SimpleNamespace(last_response_time=0.1)
        self.state = SimpleNamespace(is_active=True)

    def start(self):
        pass

    def stop(self):
        self.state.is_active = False

    def chat(self, prompt):
        return "Test response"


class TestMainDatabaseNotifications(unittest.TestCase):

    def test_database_unavailable_at_startup(self):
        fake_kiro = FakeKiroEngine([False, False])

        with patch("kiro.main.KiroEngine", return_value=fake_kiro):
            with patch("builtins.input", side_effect=["exit"]):
                output = StringIO()

                with redirect_stdout(output):
                    main()

        self.assertIn(
            "Database unavailable. Running in temporary memory mode.",
            output.getvalue()
        )

    def test_database_disconnect_and_recovery_notifications(self):
        fake_kiro = FakeKiroEngine([True, False, False, True])

        with patch("kiro.main.KiroEngine", return_value=fake_kiro):
            with patch(
                "builtins.input",
                side_effect=["hello", "hello again", "hello", "exit"]
            ):
                output = StringIO()

                with redirect_stdout(output):
                    main()

        result = output.getvalue()

        self.assertIn("Database connection lost.", result)
        self.assertIn(
            "Database connection restored successfully.",
            result
        )


if __name__ == "__main__":
    unittest.main()

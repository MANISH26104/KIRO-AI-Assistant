
import json
import unittest
from unittest.mock import patch, MagicMock
import urllib.error

from kiro.services import AIService


class TestAIServiceConnection(unittest.TestCase):

    def setUp(self):
        self.service = AIService()

    @patch("kiro.services.ai_service.urllib.request.urlopen")
    def test_connection_and_model_available(self, mock_urlopen):
        # Simulate an Ollama server with the configured model.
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
        # Simulate a connected server with no available models.
        response = MagicMock()
        response.status = 200
        response.read.return_value = b'{"models": []}'

        mock_urlopen.return_value.__enter__.return_value = response

        status = self.service.get_status()

        self.assertTrue(status["connected"])
        self.assertFalse(status["model_available"])

    @patch("kiro.services.ai_service.urllib.request.urlopen")
    def test_connection_failure(self, mock_urlopen):
        # Simulate an unavailable Ollama server.
        mock_urlopen.side_effect = urllib.error.URLError("Server unavailable")

        status = self.service.get_status()

        self.assertFalse(status["connected"])
        self.assertFalse(status["model_available"])



    @patch("kiro.services.ai_service.urllib.request.urlopen")
    def test_valid_ai_response(self, mock_urlopen):
        # Simulate a valid response from the AI model.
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
    def test_response_time_logging(self, mock_urlopen, mock_timer, mock_logger):
        # Simulate a successful AI response.
        response = MagicMock()
        response.status = 200
        response.read.return_value = json.dumps({
            "message": {"content": "KIRO performance test."}
        }).encode("utf-8")

        mock_urlopen.return_value.__enter__.return_value = response

        # Simulate a request that takes 1.5 seconds.
        mock_timer.side_effect = [10.0, 11.5]

        result = self.service.generate_response("Hello")

        self.assertEqual(result, "KIRO performance test.")
        mock_logger.assert_called_once_with(
            "AI response generated successfully in %.2f seconds.",
            1.5
        )




    @patch("kiro.services.ai_service.urllib.request.urlopen")
    def test_invalid_response_structure(self, mock_urlopen):
        # Simulate an unexpected AI response structure.
        response = MagicMock()
        response.status = 200
        response.read.return_value = b'{"unexpected": "data"}'

        mock_urlopen.return_value.__enter__.return_value = response

        result = self.service.generate_response("Hello")

        self.assertIsNone(result)

    @patch("kiro.services.ai_service.urllib.request.urlopen")
    def test_empty_ai_response(self, mock_urlopen):
        # Simulate an AI response containing empty text.
        response = MagicMock()
        response.status = 200
        response.read.return_value = b'{"message": {"content": "   "}}'

        mock_urlopen.return_value.__enter__.return_value = response

        result = self.service.generate_response("Hello")

        self.assertIsNone(result)

    @patch("kiro.services.ai_service.urllib.request.urlopen")
    def test_invalid_json_response(self, mock_urlopen):
        # Simulate malformed JSON returned by the server.
        response = MagicMock()
        response.status = 200
        response.read.return_value = b"Invalid JSON"

        mock_urlopen.return_value.__enter__.return_value = response

        result = self.service.generate_response("Hello")

        self.assertIsNone(result)

    @patch("kiro.services.ai_service.urllib.request.urlopen")
    def test_http_error(self, mock_urlopen):
        # Simulate an HTTP error returned by the Ollama server.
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
    def test_connection_recovery_after_failure(self, mock_urlopen, mock_sleep):
        # Simulate a temporary connection failure followed by success.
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
        # Simulate a timeout followed by a successful AI response.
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
    def test_http_400_does_not_retry(self, mock_urlopen, mock_sleep):
        # HTTP 400 is a client error, so another attempt is unnecessary.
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



if __name__ == "__main__":
    unittest.main()

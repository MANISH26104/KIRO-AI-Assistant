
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


if __name__ == "__main__":
    unittest.main()

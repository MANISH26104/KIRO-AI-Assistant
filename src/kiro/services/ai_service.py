
import json
import time
import urllib.error
import urllib.request

from kiro.services.memory_service import MemoryService
from kiro.core.logger import logger
from kiro.core.config import (
    AI_MODEL,
    AI_BASE_URL,
    AI_TIMEOUT,
    AI_MAX_RETRIES,
    AI_RETRY_DELAY
)


class AIService:
    def __init__(self):
        self.is_connected = False
        self.model_name = AI_MODEL
        self.base_url = AI_BASE_URL
        self.timeout = AI_TIMEOUT
        self.last_response_time = None

        # Configure retry attempts and delay for failed AI requests.
        self.max_retries = AI_MAX_RETRIES
        self.retry_delay = AI_RETRY_DELAY

    
    def _get_models(self):
        # Fetch available models and update the connection status.
        url = f"{self.base_url.rstrip('/')}/api/tags"

        try:
            with urllib.request.urlopen(url, timeout=self.timeout) as response:
                if response.status != 200:
                    self.is_connected = False
                    logger.warning("Ollama connection returned an unsuccessful status.")
                    return None

                data = response.read().decode("utf-8")

            result = json.loads(data)

            # Validate the top-level JSON response.
            if not isinstance(result, dict):
                self.is_connected = False
                logger.warning("Ollama returned an invalid response structure.")
                return None

            models = result.get("models")

            # Validate the models list.
            if not isinstance(models, list):
                self.is_connected = False
                logger.warning("Ollama returned an invalid model list.")
                return None

            self.is_connected = True
            logger.info("Ollama connection established successfully.")
            return models

        except (urllib.error.URLError, TimeoutError, OSError, ValueError, UnicodeError):
            self.is_connected = False
            logger.warning("Unable to connect to Ollama or retrieve model information.")
            return None



    def check_connection(self):
        # Check whether the Ollama API is reachable.
        self._get_models()
        return self.is_connected

    def check_model(self):
        # Check whether the configured model is available.
        models = self._get_models()

        if models is None:
            logger.warning("AI model availability check failed.")
            return False

        model_available = any(
            model.get("name", "") == self.model_name
            for model in models
            if isinstance(model, dict)
        )

        if model_available:
            logger.info("Configured AI model '%s' is available.", self.model_name)
        else:
            logger.warning("Configured AI model '%s' is unavailable.", self.model_name)

        return model_available

    def generate_response(self, prompt, conversation_history=None):
        url = f"{self.base_url.rstrip('/')}/api/chat"

        # Copy previous messages before adding the current prompt.
        messages = list(conversation_history or [])

        messages.append({
            "role": "user",
            "content": prompt
        })

        payload = {
            "model": self.model_name,
            "messages": messages,
            "think": False,
            "stream": False
        }

        data = json.dumps(payload).encode("utf-8")

        request = urllib.request.Request(
            url,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST"
        )

        # Measure the total AI request processing time.
        self.last_response_time = None
        start_time = time.perf_counter()

        # Retry failed requests using the configured retry settings.
        for attempt in range(self.max_retries + 1):
            try:
                with urllib.request.urlopen(
                    request,
                    timeout=self.timeout
                ) as response:
                    if response.status != 200:
                        self.is_connected = False
                        logger.warning("AI request returned an unsuccessful status.")
                        return None

                    result = json.loads(response.read().decode("utf-8"))

                # Validate the structure of the AI response.
                if not isinstance(result, dict):
                    logger.warning("AI returned an invalid response structure.")
                    return None

                message = result.get("message")

                if not isinstance(message, dict):
                    logger.warning("AI response is missing the message object.")
                    return None

                content = message.get("content")

                # Reject missing, invalid, or empty response content.
                if not isinstance(content, str) or not content.strip():
                    logger.warning("AI returned an empty or invalid response.")
                    return None

                self.is_connected = True

                response_time = time.perf_counter() - start_time
                self.last_response_time = response_time

                logger.info(
                    "AI response generated successfully in %.2f seconds.",
                    response_time
                )

                return content.strip()

            except urllib.error.HTTPError as error:
                # Retry temporary server errors and rate limits.
                status_code = error.code
                error.close()

                self.is_connected = False

                if status_code != 429 and not 500 <= status_code <= 599:
                    logger.error("AI request failed with HTTP status %s.", status_code)
                    return None

                logger.warning(
                    "AI request failed with HTTP status %s (attempt %s/%s).",
                    status_code,
                    attempt + 1,
                    self.max_retries + 1
                )

            except (urllib.error.URLError, TimeoutError, OSError) as error:
                # Handle temporary network and timeout failures.
                self.is_connected = False

                logger.warning(
                    "AI connection failed (attempt %s/%s): %s",
                    attempt + 1,
                    self.max_retries + 1,
                    error
                )

            except (ValueError, UnicodeError):
                # Stop retrying when the server returns invalid JSON or text.
                self.is_connected = False
                logger.exception("AI returned an invalid response.")
                return None

            # Wait before the next attempt, but not after the final failure.
            if attempt < self.max_retries:
                time.sleep(self.retry_delay)

        logger.error("AI request failed after all retry attempts.")
        return None

    def chat(self, prompt, conversation_manager):
        # Reject invalid or empty prompts.
        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError("Prompt must be a non-empty string.")

        prompt = prompt.strip()

        start_time = time.perf_counter()

        # Retrieve the 10 most recent conversation messages.
        history = conversation_manager.get_recent_history(limit=10)

        # Retrieve explicitly saved long-term memories.
        memories = conversation_manager.get_memories()

        # Build memory context when saved memories are available.
        if memories:
            memory_context = "\n".join(
                f"- {memory['category']}: {memory['key']} = {memory['value']}"
                for memory in memories
            )
        else:
            memory_context = "No long-term memories are currently saved."

        # Always provide memory instructions, even when no memories exist.
        system_message = {
            "role": "system",
            "content": (
                "You are KIRO, a personal AI assistant.\n\n"

                "MEMORY SYSTEM:\n"
                "1. You have a local SQLite-based long-term memory system. "
                "Saved memories are retrieved and provided in this prompt.\n"
                "2. Long-term saved memories and recent conversation history "
                "are two different sources of context.\n"
                "3. Use saved memories and recent conversation history when "
                "relevant to the user's question.\n"
                "4. Do not assume that every user message is permanently saved. "
                "Memory extraction happens after a successful chat response, "
                "and saving is not guaranteed for every message.\n"
                "5. Never claim that a fact is permanently saved unless it "
                "actually appears in the saved memories provided to you.\n"
                "6. Never invent, guess, or falsely claim personal information. "
                "If a requested fact is unavailable in both saved memories "
                "and recent conversation history, honestly say that you do not know.\n"
                "7. Do not claim that the memory system does not exist. "
                "If no saved memories are provided, say that no long-term "
                "memory is currently available for that fact.\n\n"

                "SAVED LONG-TERM MEMORIES:\n"
                f"{memory_context}"
            )
        }

        # Place system instructions before recent conversation history.
        history = [system_message] + history

        # Generate a response using conversation and memory context.
        response = self.generate_response(
            prompt,
            conversation_history=history
        )

               # Save messages only after receiving a valid response.
        if isinstance(response, str) and response.strip():
            conversation_manager.add_message("user", prompt)
            conversation_manager.add_message("assistant", response)

            # Extract and save long-term memories.
            try:
                memory_service = MemoryService(self, conversation_manager)
                memory_service.extract_and_save(prompt)
            except Exception as error:
                logger.warning("Automatic memory extraction failed: %s", error)

        # Calculate total chat processing time.
        if isinstance(response, str) and response.strip():
            self.last_response_time = time.perf_counter() - start_time

        return response



    def get_status(self):
        # Fetch connection and model information in one request.
        models = self._get_models()

        model_available = False

        if models is not None:
            model_available = any(
                model.get("name", "") == self.model_name
                for model in models
                if isinstance(model, dict)
            )

        return {
            "connected": self.is_connected,
            "model": self.model_name,
            "model_available": model_available,
            "base_url": self.base_url,
            "timeout": self.timeout
        }

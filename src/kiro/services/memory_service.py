
import json

from kiro.core.logger import logger


class MemoryService:
    def __init__(self, ai_service, conversation_manager):
        # Reuse the existing AI and database services.
        self.ai_service = ai_service
        self.conversation_manager = conversation_manager

    def extract_and_save(self, user_message):
        # Reject invalid user messages.
        if not isinstance(user_message, str) or not user_message.strip():
            return 0

        prompt = f"""
You are KIRO's memory extraction system.

Identify personal facts explicitly stated by the user
in the message below.

Rules:
- Extract only facts directly stated by the user.
- Do not infer, guess, or add information.
- Ignore questions, hypothetical examples, and negated claims.
- Include the exact supporting sentence as evidence.
- The value must appear in the evidence text.
- Extract at most 5 facts.
- If there are no facts, return an empty list.

Return ONLY valid JSON in this format:
{{
    "memories": [
        {{
            "category": "personal",
            "key": "favorite_color",
            "value": "Magenta",
            "evidence": "My favorite color is Magenta."
        }}
    ]
}}

User message:
{user_message}
"""

        # Ask the AI to extract structured memory information.
        response = self.ai_service.generate_response(prompt)

        if not response:
            logger.warning("Memory extraction returned no response.")
            return 0

        try:
            # Parse the AI-generated JSON.
            result = json.loads(response)
            memories = result.get("memories", [])

            if not isinstance(memories, list):
                return 0

            saved_count = 0

            for memory in memories[:5]:
                if not isinstance(memory, dict):
                    continue

                category = memory.get("category")
                key = memory.get("key")
                value = memory.get("value")
                evidence = memory.get("evidence")

                # Validate all required fields.
                if not all(
                    isinstance(item, str) and item.strip()
                    for item in (category, key, value, evidence)
                ):
                    continue

                # Require the evidence to exist in the original message.
                if evidence.casefold() not in user_message.casefold():
                    continue

                # Require the extracted value to appear in its evidence.
                if value.casefold() not in evidence.casefold():
                    continue

                # Save only facts that pass validation.
                self.conversation_manager.save_memory(
                    category,
                    key,
                    value
                )
                saved_count += 1

            logger.info("Memory extraction completed. Saved: %s", saved_count)
            return saved_count

        except (json.JSONDecodeError, AttributeError, TypeError):
            logger.warning("Memory extraction returned invalid JSON.")
            return 0

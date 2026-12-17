
from datetime import datetime

from kiro.core.engine import KiroEngine
from kiro.core.logger import logger


def main():
    print("\n========== KIRO AI ==========")
    print("Initializing...")

    kiro = KiroEngine()

    database_was_available = kiro.conversation.database_available

    if not database_was_available:
        print(
            "WARNING: Database unavailable. "
            "Running in temporary memory mode."
        )

    try:
        kiro.start()

        print("System ready.")
        print("Type 'exit' to quit.\n")

        while True:
            try:
                prompt = input("You: ").strip()
            except EOFError:
                print("\nKIRO: Goodbye!")
                break

            if prompt.lower() in ("exit", "quit"):
                print("KIRO: Goodbye!")
                break

            if not prompt:
                continue

            response = kiro.chat(prompt)

            # Check database connection status after each chat.
            database_is_available = kiro.conversation.database_available

            if database_was_available and not database_is_available:
                print(
                    "\nKIRO: WARNING - Database connection lost. "
                    "Conversation is running in temporary memory mode."
                )

            elif not database_was_available and database_is_available:
                print(
                    "\nKIRO: Database connection restored successfully."
                )

            database_was_available = database_is_available

            if response is not None:
                print(f"\nKIRO: {response}")

                # Display the current date, time, and AI response duration.
                current_time = datetime.now().strftime(
                    "%d-%m-%Y | %H:%M:%S"
                )
                response_time = kiro.ai_service.last_response_time

                if response_time is not None:
                    print(
                        f"\n[{current_time}] "
                        f"[Response time: {response_time:.2f} sec]\n"
                    )
                else:
                    print(
                        f"\n[{current_time}] "
                        "[Response time: unavailable]\n"
                    )

            else:
                current_time = datetime.now().strftime(
                    "%d-%m-%Y | %H:%M:%S"
                )
                print("\nKIRO: AI service is currently unavailable.")
                print(
                    f"[{current_time}] "
                    "[Response time: unavailable]\n"
                )

    except KeyboardInterrupt:
        print("\nKIRO: Shutting down...")

    except Exception:
        logger.exception("An unexpected error occurred in KIRO.")
        print("\nKIRO: An unexpected error occurred. Please check the logs.")

    finally:
        if kiro.state.is_active:
            kiro.stop()


if __name__ == "__main__":
    main()

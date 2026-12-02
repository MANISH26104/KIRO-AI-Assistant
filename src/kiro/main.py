
from kiro.core.engine import KiroEngine
from kiro.core.logger import logger


def main():
    # Display application startup information.
    print("KIRO AI Assistant")
    print("Initializing system...")

    kiro = KiroEngine()

    try:
        # Start the KIRO engine.
        kiro.start()

        print("System initialized successfully.")
        print("\nKIRO is ready. Type 'exit' to quit.\n")

        # Keep accepting messages until the user exits.
        while True:
            prompt = input("You: ").strip()

            # Exit the chat loop when requested.
            if prompt.lower() in ("exit", "quit"):
                print("KIRO: Goodbye!")
                break

            # Ignore empty messages.
            if not prompt:
                continue

            # Send the message to KIRO's AI service.
            response = kiro.chat(prompt)

            if response is not None:
                print(f"KIRO: {response}")
            else:
                print("KIRO: AI service is currently unavailable.")

    except KeyboardInterrupt:
        print("\nKIRO: Shutting down...")

    except Exception:
        # Log unexpected errors without exposing technical details to the user.
        logger.exception("An unexpected error occurred in KIRO.")
        print("KIRO: An unexpected error occurred. Please check the logs.")

    finally:
        # Always attempt to stop KIRO safely.
        if kiro.state.is_active:
            kiro.stop()


if __name__ == "__main__":
    main()

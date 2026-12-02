
from kiro.core.engine import KiroEngine


def main():
    # Display application startup information.
    print("KIRO AI Assistant")
    print("Initializing system...")

    # Initialize and start the KIRO engine.
    kiro = KiroEngine()
    kiro.start()

    print("System initialized successfully.")
    print("\nKIRO is ready. Type 'exit' to quit.\n")

    try:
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

    finally:
        # Always stop KIRO when the chat loop ends.
        kiro.stop()


if __name__ == "__main__":
    main()

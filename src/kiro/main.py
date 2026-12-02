
from kiro.core.engine import KiroEngine


def main():
    # Display application startup information.
    print("KIRO AI Assistant")
    print("Initializing system...")

    # Create and start the KIRO engine.
    kiro = KiroEngine()
    kiro.start()

    print("System initialized successfully.")

    # Stop KIRO when the application exits.
    kiro.stop()


if __name__ == "__main__":
    main()

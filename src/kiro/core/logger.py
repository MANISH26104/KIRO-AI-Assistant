
import logging

from kiro.core.config import APP_NAME, DEBUG


logger = logging.getLogger(APP_NAME)

# Debug mode shows detailed logs; normal mode shows only warnings and errors.
logger.setLevel(logging.DEBUG if DEBUG else logging.WARNING)

# Prevent duplicate console handlers during module reloads.
if not logger.handlers:
    console_handler = logging.StreamHandler()

    # Control which messages appear in the terminal.
    console_handler.setLevel(
        logging.DEBUG if DEBUG else logging.WARNING
    )

    # Use detailed formatting in debug mode and compact formatting otherwise.
    if DEBUG:
        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
        )
    else:
        formatter = logging.Formatter(
            "%(levelname)s: %(message)s"
        )

    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

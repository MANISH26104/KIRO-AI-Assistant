
import logging

from kiro.core.config import APP_NAME


logger = logging.getLogger(APP_NAME)

# Set the minimum logging level for KIRO.
logger.setLevel(logging.INFO)

# Prevent duplicate console handlers during module reloads.
if not logger.handlers:
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)

    # Keep log messages consistent and easy to read.
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
    )

    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

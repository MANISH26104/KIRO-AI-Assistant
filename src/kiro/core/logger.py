
import logging

from kiro.core.config import APP_NAME


logger = logging.getLogger(APP_NAME)

logger.setLevel(logging.INFO)

console_handler = logging.StreamHandler()
console_handler.setLevel(logging.INFO)

formatter = logging.Formatter(
    "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
)

console_handler.setFormatter(formatter)

logger.addHandler(console_handler)

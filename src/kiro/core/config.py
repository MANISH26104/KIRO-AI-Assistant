
APP_NAME = "KIRO"
APP_VERSION = "0.1.0"
APP_DESCRIPTION = "Personal AI Assistant"

DEBUG = False


# AI Configuration
AI_PROVIDER = "ollama"
AI_MODEL = "qwen3.5:4b"
AI_BASE_URL = "http://localhost:11434"
AI_TIMEOUT = 60



# AI Reliability Configuration
AI_MAX_RETRIES = 2  # Retry failed requests up to 2 times.
AI_RETRY_DELAY = 1  # Wait 1 second between retry attempts.

# Database Configuration
DATABASE_PATH = "D:/Project/KIRO/data/kiro_memory.db"

# Store SQLite database backups inside the KIRO data directory.
DATABASE_BACKUP_PATH = "D:/Project/KIRO/data/backups"
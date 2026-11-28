
# KIRO AI Assistant

KIRO is a personal AI assistant designed with an offline-first approach.

## Project Goals

- Text and voice interaction
- Local AI model integration
- Personal memory management
- Windows automation
- Permission-based task execution
- Privacy and security

## Technology Stack

- Python
- Ollama
- FastAPI
- PySide6
- SQLite

## Project Structure

```text
KIRO/
├── src/
│   └── kiro/
├── tests/
├── docs/
├── assets/
├── data/
├── logs/
└── pyproject.toml
```

## Development

Activate the virtual environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

Run KIRO:

```powershell
$env:PYTHONPATH = "src"
python -m kiro.main
```

## Project Status

Initial development phase.

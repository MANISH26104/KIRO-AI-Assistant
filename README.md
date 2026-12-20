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

## Ollama Setup & Connection

KIRO uses Ollama to run its local AI model.

### 1. Start Ollama Server

Open a separate PowerShell terminal and run:

```powershell
& "D:\Project\Ollama\ollama.exe" serve
```

Keep this terminal running while using KIRO.

### 2. Check Installed Models

```powershell
& "D:\Project\Ollama\ollama.exe" list
```

Make sure the required model (`qwen3.5:4b`) is installed.

### 3. Verify Ollama Connection

```powershell
Invoke-RestMethod http://localhost:11434/api/tags
```

If the command returns model information, the Ollama server is accessible.

### 4. Troubleshooting

If KIRO cannot connect to Ollama:

1. Check whether the Ollama server is running.
2. Verify that `localhost:11434` is accessible.
3. Confirm that the required model is installed.
4. Restart the Ollama server if necessary.

## Development

Activate the virtual environment:

```powershell
.\.venv\Scripts\Activate.ps1
```


```
Select-String -Path tests/test_ai_service.py -Pattern '^\s+def test_'

This will list all existing test methods without displaying the entire file.
```

Run KIRO:

```powershell
$env:PYTHONPATH = "src"
python -m kiro.main
```

## Project Status

Initial development phase.

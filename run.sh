#!/bin/bash
# Run script for dynamic theme engine
# Automatically detects and uses virtual environment if available
# Falls back to system Python if venv not found (with warning)

# Get the directory where this script is located (works even if called from elsewhere)
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
VENV_DIR="$SCRIPT_DIR/.venv"
VENV_PYTHON="$VENV_DIR/bin/python"

# Check if virtual environment exists and is valid
if [ -d "$VENV_DIR" ] && [ -f "$VENV_PYTHON" ]; then
    # Use virtual environment's Python interpreter
    echo "Using virtual environment: $VENV_DIR"
    PYTHON_CMD="$VENV_PYTHON"
else
    # Virtual environment not found - warn user and fall back to system Python
    echo "WARNING: Virtual environment not found at $VENV_DIR"
    echo "To set up virtual environment, run:"
    echo "  make setup"
    echo "Or manually:"
    echo "  python3 -m venv .venv"
    echo "  source .venv/bin/activate"
    echo "  pip install -r requirements.txt"
    echo ""
    echo "Continuing with system Python (may not have dependencies installed)..."
    PYTHON_CMD="python3"
fi

# Execute the dynamic theme engine with all passed arguments
"$PYTHON_CMD" -m dynamic_theme.main "$@"



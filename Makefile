# Makefile for Dynamic Theme Engine
# Makes it easy to run common tasks

.PHONY: help install run run-daemon stop test clean setup

VENV = .venv
PYTHON = $(VENV)/bin/python
PIP = $(VENV)/bin/pip

help: ## Show this help message
	@echo "Dynamic Theme Engine - Available commands:"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-15s\033[0m %s\n", $$1, $$2}'

setup: ## Initial setup: create venv and install dependencies
	@echo "Setting up virtual environment..."
	python3 -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements.txt
	@echo ""
	@echo "Setup complete! Activate with: source $(VENV)/bin/activate"

install: setup ## Alias for setup

run: ## Run the theme engine (foreground)
	@if [ ! -d "$(VENV)" ]; then \
		echo "ERROR: Virtual environment not found. Run 'make setup' first."; \
		exit 1; \
	fi
	$(PYTHON) -m dynamic_theme.main

run-daemon: ## Run the theme engine in background (daemon mode)
	@if [ ! -d "$(VENV)" ]; then \
		echo "ERROR: Virtual environment not found. Run 'make setup' first."; \
		exit 1; \
	fi
	$(PYTHON) -m dynamic_theme.main --daemon

test: ## Test color extraction (requires wallpaper path)
	@if [ ! -d "$(VENV)" ]; then \
		echo "ERROR: Virtual environment not found. Run 'make setup' first."; \
		exit 1; \
	fi
	@if [ -z "$(WALLPAPER)" ]; then \
		echo "Usage: make test WALLPAPER=/path/to/wallpaper.jpg"; \
		exit 1; \
	fi
	$(PYTHON) -c "from dynamic_theme.color_extractor import ColorExtractor; from dynamic_theme.config import Config; c = Config(); e = ColorExtractor(c); colors = e.extract_colors('$(WALLPAPER)'); print('Extracted colors:', colors)"

clean: ## Remove virtual environment and cache files
	rm -rf $(VENV)
	find . -type d -name __pycache__ -exec rm -r {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	@echo "Cleaned up!"

update: ## Update dependencies
	@if [ ! -d "$(VENV)" ]; then \
		echo "ERROR: Virtual environment not found. Run 'make setup' first."; \
		exit 1; \
	fi
	$(PIP) install --upgrade -r requirements.txt
	@echo "Dependencies updated!"

check: ## Check if venv exists and is set up correctly
	@if [ -d "$(VENV)" ]; then \
		echo "Virtual environment found"; \
		$(PYTHON) --version; \
		$(PIP) list | grep -E "(Pillow|numpy)" || echo "WARNING: Dependencies may not be installed"; \
	else \
		echo "ERROR: Virtual environment not found. Run 'make setup' first."; \
	fi



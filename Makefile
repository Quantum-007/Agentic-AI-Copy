.PHONY: install test dev build backend-dev console-dev

PYTHON ?= python3
VENV := .venv
PIP := $(VENV)/bin/pip
PYTEST := $(VENV)/bin/pytest
UVICORN := $(VENV)/bin/uvicorn

install:
	$(PYTHON) -m venv $(VENV)
	$(PIP) install -r backend/requirements.txt
	cd console && npm install

test:
	cd backend && ../$(PYTEST) -q
	cd console && npm test

dev:
	@echo "Start the API and console in two terminals:"
	@echo "  make backend-dev"
	@echo "  make console-dev"

backend-dev:
	cd backend && ../$(UVICORN) app.main:app --host 0.0.0.0 --port 8000 --reload

console-dev:
	cd console && npm run dev

build:
	cd console && npm run build

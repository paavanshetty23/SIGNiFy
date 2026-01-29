.PHONY: help setup dev up down logs build clean restart shell-backend shell-frontend test

help:
	@echo "Signify - Docker Commands"
	@echo "========================="
	@echo ""
	@echo "🐳 Docker Commands (Recommended):"
	@echo "  make setup       - Create .env file from example"
	@echo "  make dev         - Start in development mode with hot reload"
	@echo "  make up          - Start in production mode"
	@echo "  make down        - Stop all containers"
	@echo "  make logs        - View container logs"
	@echo "  make build       - Rebuild containers"
	@echo "  make restart     - Restart all containers"
	@echo "  make clean       - Remove containers, volumes, and data"
	@echo ""
	@echo "🔧 Development Commands:"
	@echo "  make shell-backend   - Open shell in backend container"
	@echo "  make shell-frontend  - Open shell in frontend container"
	@echo ""
	@echo "📦 Local Development (without Docker):"
	@echo "  make setup-local     - Install dependencies locally"
	@echo "  make run-backend     - Run backend locally"
	@echo "  make run-frontend    - Run frontend locally"
	@echo ""
	@echo "After setup, edit .env and add your GROQ_API_KEY"

# Docker-based commands (recommended)
setup:
	@echo Creating .env file from example...
	@if not exist .env (copy .env.example .env && echo Created .env - Please edit and add your GROQ_API_KEY) else (echo .env already exists)

dev:
	@echo "Starting Signify in development mode..."
	@echo "Backend: http://localhost:8000"
	@echo "Frontend: http://localhost:5173"
	@echo "API Docs: http://localhost:8000/docs"
	docker-compose -f docker-compose.dev.yml up

up:
	@echo "Starting Signify in production mode..."
	@echo "Application: http://localhost"
	@echo "API Docs: http://localhost:8000/docs"
	docker-compose up -d
	@echo ""
	@echo "✓ Signify is running!"
	@echo "  Frontend: http://localhost"
	@echo "  Backend: http://localhost:8000"
	@echo ""
	@echo "View logs: make logs"
	@echo "Stop: make down"

down:
	@echo "Stopping Signify..."
	docker-compose down
	docker-compose -f docker-compose.dev.yml down

logs:
	docker-compose logs -f

build:
	@echo "Building containers..."
	docker-compose build
	docker-compose -f docker-compose.dev.yml build

restart:
	@echo "Restarting Signify..."
	docker-compose restart
	docker-compose -f docker-compose.dev.yml restart

clean:
	@echo "Cleaning up containers, volumes, and data..."
	docker-compose down -v
	docker-compose -f docker-compose.dev.yml down -v
	@echo "✓ Cleanup complete!"

shell-backend:
	docker-compose exec backend /bin/bash

shell-frontend:
	docker-compose exec frontend /bin/sh

# Local development (without Docker)
setup-local:
	@echo "Setting up local development environment..."
	@echo ""
	@echo "Backend setup..."
	cd backend && python3 -m venv venv
	cd backend && . venv/bin/activate && pip install -r requirements.txt
	cd backend && . venv/bin/activate && python -m spacy download en_core_web_sm || echo "Warning: spaCy model download failed"
	@if [ ! -f backend/.env ]; then cp backend/.env.template backend/.env; fi
	@echo ""
	@echo "Frontend setup..."
	cd frontend && npm install
	@echo ""
	@echo "✓ Local setup complete!"
	@echo "Edit backend/.env and add your GROQ_API_KEY"

run-backend:
	@echo "Starting backend server locally..."
	cd backend && . venv/bin/activate && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

run-frontend:
	@echo "Starting frontend development server locally..."
	cd frontend && npm run dev

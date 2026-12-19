.PHONY: help install test test-verbose test-coverage run clean format lint type-check all test-backend test-frontend test-e2e test-all ci-test docker-up docker-down docker-logs dev-backend dev-frontend dev up down status logs run-host docker-check

.PHONY: deploy-help deploy-test

deploy-help:  ## Show the Linux deployment operator interface (no mutation)
	python3 deploy/deployment.py --help

deploy-test:  ## Run deployment safety regression tests (no Docker writes)
	python3 -m unittest discover -s deploy/tests -v

# Default target
.DEFAULT_GOAL := help

help:  ## Show this help message
	@echo "AirMedSim - Available commands:"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-20s\033[0m %s\n", $$1, $$2}'

install:  ## Install dependencies with Poetry
	poetry install

# Simulations run inside the backend image, which has every Python dependency,
# so a host needs only Docker (no Poetry, no PyYAML). The repo is mounted at
# /repo and the container runs as the invoking user so output files are not
# owned by root on Linux. Use `make run-host` for the Poetry toolchain.
DOCKER_SIM = docker compose run --rm --no-deps -T \
	--user "$$(id -u):$$(id -g)" -e HOME=/tmp \
	-v "$(CURDIR):/repo" -w /repo --entrypoint python backend

docker-check:
	@docker info >/dev/null 2>&1 || { echo "ERROR: Docker is not running. Start Docker and retry (or use 'make run-host' with Poetry)."; exit 1; }

run: docker-check  ## Run simulation with default configuration (Docker; no host Python needed)
	$(DOCKER_SIM) run_simulation.py

run-host:  ## Run simulation with the host Poetry toolchain (needs 'make install')
	poetry run python run_simulation.py

run-output: docker-check  ## Run simulation and save results to results/run.json (Docker)
	@mkdir -p results
	$(DOCKER_SIM) run_simulation.py --output results/run.json

test:  ## Run all tests
	poetry run pytest

test-verbose:  ## Run tests with verbose output
	poetry run pytest -v

test-coverage:  ## Run tests with coverage report
	poetry run pytest --cov=src/airmedsim --cov-report=term-missing --cov-report=html

test-unit:  ## Run only unit tests
	poetry run pytest tests/unit/

test-backend:  ## Run backend API tests
	cd web/backend && poetry run pytest tests/ -v

test-backend-coverage:  ## Run backend tests with coverage report
	cd web/backend && poetry run pytest tests/ --cov=. --cov-report=term-missing --cov-report=html

# Test targets use their own PID file so they never clobber a `make dev`
# backend's .backend.pid, and refuse to start if :8000 is already taken.
test-frontend:  ## Run frontend E2E tests with Playwright (auto-starts backend)
	@if ! python3 scripts/port_free.py 8000; then \
		echo "ERROR: :8000 is already in use (make dev running? run 'make dev-stop' first)"; \
		exit 1; \
	fi
	@echo "Starting backend server..."
	@cd web/backend && { poetry run uvicorn api:app --host 127.0.0.1 --port 8000 > /dev/null 2>&1 & echo $$! > .test-backend.pid; }
	@echo "Waiting for backend to be ready (timeout: 60s; needs DATABASE_URL)..."
	@bash -c 'pid=$$(cat web/backend/.test-backend.pid); end=$$((SECONDS+60)); while [ $$SECONDS -lt $$end ]; do kill -0 "$$pid" 2>/dev/null || { echo "ERROR: backend exited (is DATABASE_URL set?)"; rm -f web/backend/.test-backend.pid; exit 1; }; curl -s -m 2 -o /dev/null http://localhost:8000/api/ && exit 0; sleep 0.5; done; echo "ERROR: backend not ready after 60s"; kill "$$pid" 2>/dev/null; rm -f web/backend/.test-backend.pid; exit 1'
	@echo "Backend ready, running frontend tests..."
	@(cd web/frontend && npm test); \
	TEST_EXIT=$$?; \
	echo "Stopping backend server..."; \
	kill `cat web/backend/.test-backend.pid` 2>/dev/null || true; \
	rm -f web/backend/.test-backend.pid; \
	exit $$TEST_EXIT

test-frontend-ui:  ## Run frontend tests in UI mode (auto-starts backend)
	@if ! python3 scripts/port_free.py 8000; then \
		echo "ERROR: :8000 is already in use (make dev running? run 'make dev-stop' first)"; \
		exit 1; \
	fi
	@echo "Starting backend server..."
	@cd web/backend && { poetry run uvicorn api:app --host 127.0.0.1 --port 8000 > /dev/null 2>&1 & echo $$! > .test-backend.pid; }
	@echo "Waiting for backend to be ready (timeout: 60s; needs DATABASE_URL)..."
	@bash -c 'pid=$$(cat web/backend/.test-backend.pid); end=$$((SECONDS+60)); while [ $$SECONDS -lt $$end ]; do kill -0 "$$pid" 2>/dev/null || { echo "ERROR: backend exited (is DATABASE_URL set?)"; rm -f web/backend/.test-backend.pid; exit 1; }; curl -s -m 2 -o /dev/null http://localhost:8000/api/ && exit 0; sleep 0.5; done; echo "ERROR: backend not ready after 60s"; kill "$$pid" 2>/dev/null; rm -f web/backend/.test-backend.pid; exit 1'
	@echo "Backend ready, opening Playwright UI..."
	@echo "Note: You must manually stop the backend when done (kill \`cat web/backend/.test-backend.pid\`)"
	@cd web/frontend && npm run test:ui

test-e2e:  ## Alias for test-frontend
	@$(MAKE) test-frontend

test-all:  ## Run all tests (unit, backend, frontend)
	@echo "Running unit tests..."
	@$(MAKE) test-unit
	@echo "\nRunning backend API tests..."
	@$(MAKE) test-backend
	@echo "\nRunning frontend E2E tests..."
	@$(MAKE) test-frontend

ci-test:  ## Run tests as in CI pipeline
	@echo "Running code quality checks..."
	@$(MAKE) format-check
	@$(MAKE) lint
	@echo "\nRunning unit tests..."
	@$(MAKE) test-unit
	@echo "\nRunning backend API tests..."
	@$(MAKE) test-backend

test-watch:  ## Run tests in watch mode (requires pytest-watch)
	poetry run ptw

format:  ## Format code with Black
	poetry run black src/ tests/ examples/ web/backend/ scripts/ run_simulation.py && cd web/frontend && npm run format

format-check:  ## Check code formatting without modifying files
	poetry run black --check src/ tests/ examples/ web/backend/ scripts/ run_simulation.py

lint:  ## Run flake8 linter
	poetry run flake8 src/ tests/ examples/ web/backend/ scripts/ run_simulation.py

type-check:  ## Run mypy type checker
	poetry run mypy src/ tests/ examples/ scripts/ run_simulation.py --exclude web/backend/tests/
	poetry run mypy web/backend/ --exclude web/backend/tests/

check: format-check lint type-check  ## Run all code quality checks

clean:  ## Remove generated files and caches
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".mypy_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "htmlcov" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name ".coverage" -delete 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	rm -rf build/ dist/ 2>/dev/null || true
	rm -rf web/frontend/test-results web/frontend/.playwright 2>/dev/null || true

shell:  ## Start Poetry shell
	poetry shell

jupyter:  ## Start Jupyter Lab
	poetry run jupyter lab

notebook:  ## Start Jupyter Notebook
	poetry run jupyter notebook

all: format lint type-check test  ## Run formatter, linter, type checker, and tests

.PHONY: install-dev
install-dev: install  ## Install all dependencies including dev dependencies
	@echo "Development environment ready!"

.PHONY: update
update:  ## Update dependencies
	poetry update

.PHONY: show-deps
show-deps:  ## Show dependency tree
	poetry show --tree

.PHONY: version
version:  ## Show current version
	@poetry version

# One-command Docker stack (primary operator UX)
#
#   make up      start the whole stack (postgres, osrm, backend, frontend, nginx)
#   make down    stop it
#   make status  show what is running
#
# Requires: Docker Desktop/engine running. OSRM map data is a volume-mounted
# prerequisite - run `make setup-osrm` once if data/osrm is empty.
up:  ## Start the whole stack in Docker (one command)
	@bash scripts/docker_preflight.sh
	docker compose up -d --build
	@echo ""
	@echo "AirMedSim stack starting."
	@binding=$$(docker compose port nginx 9000) && echo "  App (nginx):  http://localhost:$${binding##*:}"
	@echo "  Frontend:     http://localhost:9003"
	@echo "  Backend API:  http://localhost:9002  (docs at /docs)"
	@echo "  OSRM:         http://localhost:9001"
	@echo "  Postgres:     localhost:9004"
	@echo ""
	@echo "Follow logs: make logs    Stop: make down"

down:  ## Stop the whole stack
	docker compose down
	@echo "AirMedSim stack stopped."

status:  ## Show stack container status
	docker compose ps

logs:  ## Follow stack logs
	docker compose logs -f

# Docker commands
docker-up: up  ## Alias for 'make up'

docker-down: down  ## Alias for 'make down'

docker-logs:  ## Show Docker service logs
	docker compose logs -f

docker-restart:  ## Restart Docker services
	docker compose restart

docker-ps:  ## Show running Docker containers
	docker compose ps

docker-logs-backend:  ## Show backend logs
	docker compose logs -f backend

docker-logs-frontend:  ## Show frontend logs
	docker compose logs -f frontend

docker-logs-nginx:  ## Show nginx logs
	docker compose logs -f nginx

# Development server commands
dev-backend:  ## Start backend development server
	cd web/backend && poetry run uvicorn api:app --reload --host 0.0.0.0 --port 8000

dev-frontend:  ## Start frontend dev server (API defaults to the host backend on :8000)
	cd web/frontend && VITE_API_URL=$${VITE_API_URL:-http://localhost:8000} npm run dev

# Host backend talks to the Dockerised postgres on its published port.
DEV_DATABASE_URL ?= postgresql://airmedsim:airmedsim_dev@localhost:9004/airmedsim

dev:  ## Local hybrid dev: Docker infra + host backend/frontend (needs host Poetry/Node)
	@echo "==================================================================="
	@echo "Starting AirMedSim Dev Environment (hybrid: Docker infra + host servers)"
	@echo "==================================================================="
	@echo ""
	@echo "For the full stack in Docker instead, use: make up"
	@echo ""
	@echo "Checking that :8000 is free..."
	@if ! python3 scripts/port_free.py 8000; then \
		echo "ERROR: something is already listening on :8000 (stale backend? run 'make dev-stop')"; \
		exit 1; \
	fi
	@echo "Checking OSRM data..."
	@if [ ! -f data/osrm/montana-latest.osrm.mldgr ]; then \
		echo "ERROR: OSRM MLD data not found. Please run 'make setup-osrm' first."; \
		exit 1; \
	fi
	@echo "✓ OSRM data ready"
	@echo ""
	@echo "Checking backend dependencies..."
	@cd web/backend && poetry install --no-interaction > /dev/null 2>&1 || { echo "Failed to install backend dependencies. Run 'cd web/backend && poetry install'"; exit 1; }
	@echo "✓ Backend dependencies ready"
	@echo ""
	@echo "Starting Docker infrastructure only (postgres, osrm-montana)..."
	@docker compose up -d postgres osrm-montana
	@echo ""
	@echo "Waiting for OSRM to be ready (timeout: 120s)..."
	@bash -c 'end=$$((SECONDS+120)); while [ $$SECONDS -lt $$end ]; do curl -sf -m 3 "http://localhost:9001/route/v1/driving/-112.0391,46.5891;-113.9940,46.8721" >/dev/null 2>&1 && exit 0; sleep 1; done; echo "ERROR: OSRM not ready on :9001 after 120s (docker compose logs osrm-montana)"; exit 1'
	@echo "✓ OSRM routing service ready at http://localhost:9001"
	@echo ""
	@echo "Applying database migrations..."
	@cd web/backend && DATABASE_URL=$(DEV_DATABASE_URL) poetry run python db_bootstrap.py
	@echo "Starting backend server in background..."
	@cd web/backend && { DATABASE_URL=$(DEV_DATABASE_URL) OSRM_URL=http://localhost:9001 poetry run uvicorn api:app --reload --host 0.0.0.0 --port 8000 > backend.log 2>&1 & echo $$! > .backend.pid; }
	@echo "Waiting for backend to be ready (timeout: 30s)..."
	@bash -c 'pid=$$(cat web/backend/.backend.pid); end=$$((SECONDS+30)); while [ $$SECONDS -lt $$end ]; do kill -0 "$$pid" 2>/dev/null || { echo "ERROR: backend exited. See web/backend/backend.log"; tail -20 web/backend/backend.log; exit 1; }; curl -sf -m 2 -o /dev/null http://localhost:8000/health && exit 0; sleep 0.5; done; echo "ERROR: backend not healthy after 30s. See web/backend/backend.log"; tail -20 web/backend/backend.log; exit 1'
	@echo "✓ Backend API ready at http://localhost:8000"
	@echo ""
	@echo "==================================================================="
	@echo "✓ Services Started:"
	@echo ""
	@echo "  OSRM:     http://localhost:9001"
	@echo "  Backend:  http://localhost:8000 (API docs: /docs)"
	@echo ""
	@echo "Next: Start frontend in this terminal:"
	@echo ""
	@echo "  make dev-frontend"
	@echo ""
	@echo "Or manually:"
	@echo "  cd web/frontend && npm run dev"
	@echo ""
	@echo "To stop all services:"
	@echo "  make dev-stop"
	@echo "==================================================================="

dev-stop:  ## Stop all development services
	@echo "Stopping all services..."
	@-kill `cat web/backend/.backend.pid` 2>/dev/null || true
	@-rm -f web/backend/.backend.pid
	@$(MAKE) docker-down
	@echo "✓ All services stopped"

setup-osrm:  ## Download and process OSRM data for Montana
	@bash scripts/setup_osrm.sh

# Simulation commands (using API with database persistence)
run-simulation:  ## Run montana_simulation and save to database (requires docker services)
	@echo "Running montana_simulation via API..."
	@binding=$$(docker compose port nginx 9000) && \
	curl -X POST "http://localhost:$${binding##*:}/api/simulation/run" \
	  -H "Content-Type: application/json" \
	  -d '{"config_name": "montana_simulation", "dispatch_strategy": "closest_available"}' \
	  | python -m json.tool
	@echo ""
	@echo "✓ Simulation completed and saved to database"

list-simulations:  ## List all simulation runs in database
	@docker compose exec -T postgres psql -U airmedsim airmedsim -c "SELECT id, config_name, dispatch_strategy, status, started_at FROM simulation_runs ORDER BY id DESC LIMIT 10;"

view-simulation:  ## View simulation results (usage: make view-simulation ID=8)
	@if [ -z "$(ID)" ]; then \
		echo "ERROR: Please specify simulation ID. Usage: make view-simulation ID=8"; \
		exit 1; \
	fi
	@docker compose exec -T postgres psql -U airmedsim airmedsim -c "SELECT run_id, total_requests, completed_transfers, avg_wait_time_minutes, avg_transport_time_minutes FROM simulation_results WHERE run_id = $(ID);"

clear-simulations:  ## Delete all simulation runs from database
	@echo "WARNING: This will delete all simulation runs and their associated data."
	@read -p "Are you sure? (y/N): " confirm; \
	if [ "$$confirm" = "y" ] || [ "$$confirm" = "Y" ]; then \
		docker compose exec -T postgres psql -U airmedsim airmedsim -c "DELETE FROM simulation_runs; SELECT 'All simulation runs deleted' AS status;"; \
		echo "✓ All simulation runs deleted"; \
	else \
		echo "Cancelled"; \
	fi

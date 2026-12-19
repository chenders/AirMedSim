# Windows 11 Setup Guide for AirMedSim

This guide provides instructions for setting up and running AirMedSim on Windows 11.

## Prerequisites

### Required Software

1. **Python 3.12+**
   - Download from [python.org](https://www.python.org/downloads/)
   - During installation, check "Add Python to PATH"

2. **Poetry** (Python package manager)
   ```powershell
   (Invoke-WebRequest -Uri https://install.python-poetry.org -UseBasicParsing).Content | python -
   ```

3. **Node.js 18+** (for frontend)
   - Download from [nodejs.org](https://nodejs.org/)

4. **Docker Desktop for Windows**
   - Download from [docker.com](https://www.docker.com/products/docker-desktop/)
   - Ensure WSL 2 backend is enabled (recommended)

5. **Git for Windows**
   - Download from [git-scm.com](https://git-scm.com/download/win)

### PowerShell Configuration

Some scripts require PowerShell execution policy to be set:

```powershell
# Run PowerShell as Administrator
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

## Quick Start

### 1. Clone the Repository

```powershell
git clone https://github.com/chenders/AirMedSim.git
cd AirMedSim
```

### 2. Install Dependencies

```powershell
# Install Python dependencies
poetry install

# Install frontend dependencies
cd web\frontend
npm install
cd ..\..
```

### 3. Set Up Git Hooks

```powershell
# Use the PowerShell script
.\scripts\install_git_hooks.ps1

# Or alternatively
.\scripts\setup_hooks.ps1
```

### 4. Start the Application with Docker

```powershell
# Start all services
docker compose up -d

# Check status
docker compose ps
```

### 5. Access the Application

- Frontend: http://localhost:9003
- Backend API: http://localhost:9002
- API Documentation: http://localhost:9002/docs

## Running Scripts

### OSRM Routing Setup

To set up OSRM routing data for a specific state:

```powershell
# Setup for Montana (default)
.\scripts\setup_osrm.ps1

# Setup for any US state
.\scripts\setup_osrm_region.ps1 PA  # Pennsylvania
.\scripts\setup_osrm_region.ps1 AZ  # Arizona
```

### Region Configuration Generation

Generate simulation configurations for any US county:

```powershell
poetry run python scripts\generate_region_config.py "Montgomery County" PA
poetry run python scripts\generate_region_config.py "Maricopa County" AZ --output config\maricopa.yaml
```

### Development Servers (without Docker)

Start both backend and frontend development servers:

```powershell
.\start-web.ps1
```

### Frontend Formatting

Format frontend files with Prettier:

```powershell
.\scripts\format-frontend.ps1 "path\to\file.tsx"
```

## Script Reference

| Bash Script (Linux/macOS) | PowerShell Script (Windows) | Description |
|--------------------------|----------------------------|-------------|
| `scripts/setup_osrm.sh` | `scripts/setup_osrm.ps1` | Setup Montana OSRM routing data |
| `scripts/setup_osrm_region.sh` | `scripts/setup_osrm_region.ps1` | Setup OSRM for any US state |
| `scripts/install_git_hooks.sh` | `scripts/install_git_hooks.ps1` | Install git pre-push hooks |
| `scripts/setup_hooks.sh` | `scripts/setup_hooks.ps1` | Setup git hooks (alternative) |
| `scripts/format-frontend.sh` | `scripts/format-frontend.ps1` | Format frontend files |
| `start-web.sh` | `start-web.ps1` | Start dev servers |

## Docker Configuration

Docker Desktop for Windows handles path conversion automatically. Volume mounts in `docker-compose.yml` work without modification.

### Common Docker Commands

```powershell
# Start all services
docker compose up -d

# View logs
docker compose logs -f backend

# Restart a service
docker compose restart backend

# Stop all services
docker compose down

# Rebuild containers
docker compose build --no-cache
```

### Database Access

```powershell
# Connect to PostgreSQL
docker compose exec postgres psql -U airmedsim -d airmedsim

# Run Alembic migrations
docker compose exec backend alembic upgrade head
```

## Troubleshooting

### PowerShell Script Execution Blocked

If you see "running scripts is disabled on this system":

```powershell
# Run as Administrator
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### Docker Volume Permission Issues

If you encounter permission errors with Docker volumes:

1. Ensure Docker Desktop is running with WSL 2 backend
2. Try restarting Docker Desktop
3. Check file sharing settings in Docker Desktop > Settings > Resources > File Sharing

### Git Hooks Not Running

Git hooks on Windows may not execute shell scripts directly. Use the PowerShell installation scripts:

```powershell
.\scripts\install_git_hooks.ps1
```

### Python PATH Issues

If `poetry` or `python` commands are not found:

1. Ensure Python is added to PATH during installation
2. Restart your terminal/PowerShell session
3. Verify with: `python --version` and `poetry --version`

### Node.js/npm Issues

If npm commands fail:

1. Ensure Node.js is installed and in PATH
2. Try clearing npm cache: `npm cache clean --force`
3. Delete `node_modules` and reinstall: `rm -r node_modules; npm install`

### Docker Connection Issues

If Docker containers can't communicate:

1. Check that Docker Desktop is running
2. Verify no firewall is blocking ports 9000-9004
3. Try `docker compose down` followed by `docker compose up -d`

## Development Workflow

### Running Tests

```powershell
# Python tests
poetry run pytest tests\ -v

# Frontend tests
cd web\frontend
npm test
cd ..\..

# Type checking
poetry run mypy src\
cd web\frontend
npm run type-check
cd ..\..
```

### Code Formatting

```powershell
# Python formatting
poetry run black src\ tests\ scripts\

# Python linting
poetry run flake8 src\

# Frontend formatting
cd web\frontend
npm run format
npm run lint
cd ..\..
```

### Building for Production

Use the reviewed Linux deployment tooling in [`../deploy/README.md`](../deploy/README.md).
The old `docker-compose.prod.yml` is retired and fails closed. Production preparation
requires a clean checkout; Windows host development remains separate from Linux
production activation.

## WSL Alternative

For a more Unix-like experience on Windows, you can use Windows Subsystem for Linux (WSL):

1. Install WSL 2 with Ubuntu:
   ```powershell
   wsl --install -d Ubuntu
   ```

2. Open Ubuntu terminal and follow the Linux setup instructions in the main README

3. Docker Desktop integrates with WSL 2 automatically

This approach allows you to use the bash scripts directly without needing PowerShell equivalents.

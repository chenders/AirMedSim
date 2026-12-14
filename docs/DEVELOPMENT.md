# Development Guide

This guide covers development setup, testing, and contribution workflow for AirMedSim.

## Prerequisites

**For the Docker stack (recommended):** Docker, `make`, `bash`, `curl`, and a
Google Maps API key (`GOOGLE_MAPS_API_KEY` in the root `.env`). See the README
quick start — `make up` runs everything; no host Python/Node/Poetry is needed.

**For local host development:**

- **Python 3.12** - Core simulation engine and backend
- **Node.js 20+** and npm - Frontend development
- **Poetry** - Python dependency management
- **Git** - Version control
- **Google Maps API Key** - For mapping and geocoding
- **Docker** - For OSRM routing and infrastructure services

## Initial Setup

### 1. Clone the Repository

```bash
git clone https://github.com/yourusername/AirMedSim.git
cd AirMedSim
```

### 2. Install Poetry

If you don't have Poetry installed:

```bash
curl -sSL https://install.python-poetry.org | python3 -
```

Add Poetry to your PATH (the installer will show you how).

### 3. Install Python Dependencies

```bash
poetry install
```

This creates a virtual environment and installs all dependencies from `pyproject.toml`.

### 4. Install Frontend Dependencies

```bash
cd web/frontend
npm install
cd ../..
```

### 5. Set Up Environment Variables

Create a `.env` file in the project root:

```bash
GOOGLE_MAPS_API_KEY=your_google_maps_api_key_here
```

Create a `.env.local` file in `web/frontend/`:

```bash
VITE_GOOGLE_MAPS_API_KEY=your_google_maps_api_key_here
```

**Getting a Google Maps API Key:**
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select an existing one
3. Enable the following APIs:
   - Maps JavaScript API
   - Geocoding API
4. Create credentials (API Key)
5. Restrict the key to your domains (optional but recommended)

## Running the Application

### Hybrid mode: Docker infrastructure + host servers (`make dev`)

Prerequisites: OSRM data built once (`make setup-osrm`), host Python 3.12 +
Poetry, Node 20+.

```bash
make dev            # postgres + OSRM in Docker, migrations, host API on :8000
make dev-frontend   # host Vite on :5173, API pointed at :8000 (VITE_API_URL overrides)
make dev-stop       # stop the host API and the Docker services
```

`make dev` points the host backend at the Dockerised database
(`localhost:9004`) and OSRM (`localhost:9001`), and fails fast with a log tail
if the API exits or is not healthy within 30 s, or if something already
listens on `:8000`.

**Known limitation:** simulations read their OSRM host from the scenario
config (`config/montana_simulation.yaml`, `routing.osrm_host:
http://osrm-montana:5000`), which only resolves inside Docker. In hybrid mode
simulations therefore fall back to straight-line routing unless you set
`routing.osrm_host: http://localhost:9001` in a local copy of the config. Use
`make up` for road-routed simulations.

### Backend API (manual)

The backend requires `DATABASE_URL`. Against the Dockerised database:

Start the FastAPI backend server:

```bash
cd web/backend
export DATABASE_URL=postgresql://airmedsim:airmedsim_dev@localhost:9004/airmedsim
poetry run python db_bootstrap.py   # apply migrations
poetry run uvicorn api:app --reload
```

The API will be available at:
- **API**: http://localhost:8000
- **Interactive Docs**: http://localhost:8000/docs
- **Alternative Docs**: http://localhost:8000/redoc

### Frontend Development Server

In a new terminal:

```bash
cd web/frontend
npm run dev
```

The frontend will be available at:
- **App**: http://localhost:5173

Hot module replacement (HMR) is enabled, so changes will reload automatically.

## Testing

### Backend Tests

Run all backend tests with coverage:

```bash
cd web/backend
poetry run pytest tests/ -v
```

Run specific test files:

```bash
poetry run pytest tests/test_api.py -v
```

Generate coverage report:

```bash
poetry run pytest tests/ --cov=. --cov-report=html
open htmlcov/index.html
```

### Frontend Tests

Run Playwright E2E tests:

```bash
cd web/frontend
npm test
```

Run tests with UI mode (interactive):

```bash
npm run test:ui
```

Run tests in headed mode (see browser):

```bash
npm run test:headed
```

View test report:

```bash
npm run test:report
```

Debug tests:

```bash
npm run test:debug
```

**Test Structure:**
- `tests/e2e/app.spec.ts` - Main application tests
- `tests/e2e/simulation.spec.ts` - Simulation viewer tests
- Additional test files for specific features

### Simulation Engine Tests

Run simulation engine unit tests:

```bash
poetry run pytest src/airmedsim/tests/ -v
```

## Development Workflow

### 1. Create a Feature Branch

```bash
git checkout -b feature/your-feature-name
```

### 2. Make Changes

Follow these guidelines:

**Python Code:**
- Use type hints for all function signatures
- Follow PEP 8 style guidelines
- Add docstrings for public functions and classes
- Keep functions focused and small

**TypeScript/React Code:**
- Use functional components with hooks
- Follow ESLint rules (configured in project)
- Use TypeScript types, avoid `any`
- Keep components focused and reusable

**CSS/Styling:**
- Use Tailwind utility classes
- Avoid custom CSS unless absolutely necessary
- Follow the custom theme in `tailwind.config.js`
- Keep responsive design in mind

### 3. Run Tests

Ensure all tests pass before committing:

```bash
# Backend tests
cd web/backend && poetry run pytest tests/ -v

# Frontend tests
cd web/frontend && npm test

# Simulation tests
poetry run pytest src/airmedsim/tests/ -v
```

### 4. Commit Changes

```bash
git add .
git commit -m "feat: add your feature description"
```

Use conventional commit messages:
- `feat:` - New feature
- `fix:` - Bug fix
- `docs:` - Documentation changes
- `test:` - Test additions or changes
- `refactor:` - Code refactoring
- `style:` - Code style changes (formatting, etc.)
- `chore:` - Build process or dependency updates

### 5. Push and Create Pull Request

```bash
git push origin feature/your-feature-name
```

Then create a pull request on GitHub with:
- Clear description of changes
- Link to related issues
- Screenshots for UI changes
- Test results

## Code Quality Tools

### Python Linting and Formatting

Format code with Black:

```bash
poetry run black src/ tests/
```

Check code quality with flake8:

```bash
poetry run flake8 src/ tests/
```

Run type checking with mypy:

```bash
poetry run mypy src/
```

### TypeScript/JavaScript Linting

Lint frontend code:

```bash
cd web/frontend
npm run lint
```

Format frontend code with Prettier:

```bash
cd web/frontend
npm run format
```

### Automatic Formatting with Claude Code

If you're using Claude Code for development, the project is configured with **PostToolUse hooks** that automatically format files after Claude edits them:

**Python Files:**
- Automatically runs `poetry run black` on `.py` files after any Edit, Write, or MultiEdit operation
- Ensures all Python code adheres to Black's formatting standards
- Runs silently in the background

**Frontend Files:**
- Automatically runs `npx prettier --write` on TypeScript, JavaScript, JSON, CSS, and other frontend files in `web/frontend/`
- Maintains consistent formatting across the entire frontend codebase
- Triggered after any file modification

**Benefits:**
- Prevents formatting-related CI/CD failures
- Eliminates manual formatting steps
- Ensures consistency across all AI-generated code
- Matches the pre-push hook requirements

**Configuration:**
The hooks are configured in `.claude/settings.local.json`. See `.claude/README.md` for detailed documentation.

**Manual Formatting:**
While Claude Code handles automatic formatting, you can still run formatters manually:
- Python: `poetry run black src/ tests/ web/backend/`
- Frontend: `cd web/frontend && npm run format`

## Project Structure

```
AirMedSim/
├── src/airmedsim/           # Core simulation engine
│   ├── simulation/          # Discrete-event simulation logic
│   ├── data/                # Data loading and processing
│   ├── core/                # Core entities (Patient, Hospital, etc.)
│   └── tests/               # Simulation tests
├── web/                     # Web application
│   ├── backend/             # FastAPI backend
│   │   ├── api.py          # Main API file
│   │   └── tests/          # Backend tests
│   └── frontend/            # React + TypeScript frontend
│       ├── src/            # Source code
│       │   ├── components/ # React components
│       │   ├── hooks/      # Custom React hooks
│       │   ├── services/   # API client
│       │   └── types/      # TypeScript types
│       └── tests/e2e/      # Playwright E2E tests
├── data/                    # Data files and cache
├── docs/                    # Documentation
├── config/                  # Configuration files
└── outputs/                 # Simulation results
```

## Common Tasks

### Adding a New API Endpoint

1. Add route in `web/backend/api.py`:

```python
@app.get("/api/your-endpoint")
async def your_endpoint():
    return {"data": "your data"}
```

2. Add tests in `web/backend/tests/test_api.py`:

```python
def test_your_endpoint():
    response = client.get("/api/your-endpoint")
    assert response.status_code == 200
```

3. Update frontend API client in `web/frontend/src/services/api.ts`:

```typescript
export async function fetchYourData(): Promise<YourDataType> {
  const response = await fetch(`${API_BASE_URL}/api/your-endpoint`);
  return response.json();
}
```

### Adding a New React Component

1. Create component file in `web/frontend/src/components/YourComponent.tsx`:

```typescript
interface YourComponentProps {
  data: string;
}

export function YourComponent({ data }: YourComponentProps) {
  return (
    <div className="p-4">
      {data}
    </div>
  );
}
```

2. Add tests in `web/frontend/tests/e2e/your-component.spec.ts`

3. Import and use in parent component

### Adding Hospital Data

Hospital data is automatically fetched from CMS and cached. To refresh:

1. Delete `data/hospitals_cache.json`
2. Restart the backend server
3. The data will be re-fetched and geocoded

### Running a Custom Simulation

1. Create configuration in `config/your_simulation.yaml`
2. Run simulation script:

```bash
poetry run python run_montana_simulation.py
```

3. Results saved to `outputs/` directory

## Troubleshooting

### Backend Won't Start

- Check Poetry virtual environment: `poetry env info`
- Reinstall dependencies: `poetry install`
- Check Python version: `python --version` (should be 3.12)

### Frontend Won't Start

- Delete `node_modules` and reinstall: `rm -rf node_modules && npm install`
- Check Node version: `node --version` (should be 20+)
- Clear Vite cache: `rm -rf web/frontend/.vite`

### Tests Failing

- Ensure both backend and frontend servers are running for E2E tests
- Check that API is accessible at http://localhost:8000
- Clear test artifacts: `rm -rf web/frontend/test-results`

### Maps Not Loading

- Verify `VITE_GOOGLE_MAPS_API_KEY` is set in `.env.local`
- Check browser console for API key errors
- Ensure Maps JavaScript API is enabled in Google Cloud Console

## Contributing Guidelines

1. **Code Style**: Follow existing patterns and conventions
2. **Tests**: Add tests for all new functionality
3. **Documentation**: Update docs for API or architecture changes
4. **Commits**: Use conventional commit messages
5. **Pull Requests**: Keep PRs focused on a single feature or fix

## Getting Help

- Check existing [GitHub Issues](https://github.com/yourusername/AirMedSim/issues)
- Review [Architecture Documentation](ARCHITECTURE.md)
- Read [Project Plan](PROJECT_PLAN.md)
- Ask questions in pull request discussions

## Resources

- [SimPy Documentation](https://simpy.readthedocs.io/)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [React Documentation](https://react.dev/)
- [Tailwind CSS Documentation](https://tailwindcss.com/)
- [Playwright Documentation](https://playwright.dev/)
- [TypeScript Handbook](https://www.typescriptlang.org/docs/)

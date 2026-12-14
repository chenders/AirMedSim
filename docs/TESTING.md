# Testing Guide for AirMedSim

Comprehensive testing setup for the AirMedSim project, covering backend (Python/pytest), frontend (Playwright), and CI/CD.

## Quick Start

```bash
# Run all tests
make test-all

# Run specific test suites
make test              # Backend simulation tests
make test-backend      # Web API tests
make test-frontend     # Frontend E2E tests
```

## Backend Tests (pytest)

### Unit Tests
Tests for core simulation logic, entities, and utilities.

**Location:** `tests/unit/`

**Run:**
```bash
make test-unit
# or
poetry run pytest tests/unit/ -v
```

### Web API Tests
Tests for FastAPI backend endpoints.

**Location:** `web/backend/tests/`

**Run:**
```bash
make test-backend
# or
cd web/backend && poetry run pytest tests/ -v
```

**Test Coverage:**
- ✅ GET /api/hospitals - Hospital data retrieval
- ✅ GET /api/config - Configuration loading
- ✅ GET /api/results - Results file serving
- ✅ POST /api/simulation/run - Simulation execution
- ✅ GET /api/simulation/runs - List saved simulations
- ✅ GET /api/reports/executive/{run_id} - PDF executive report
- ✅ GET /api/reports/detailed/{run_id} - PDF detailed report
- ✅ POST /api/reports/comparison - PDF comparison report
- ✅ CORS configuration
- ✅ Error handling and validation

### Running Specific Tests

```bash
# Run single test file
poetry run pytest tests/unit/test_entities.py -v

# Run single test class
poetry run pytest tests/unit/test_entities.py::TestHospital -v

# Run single test
poetry run pytest tests/unit/test_entities.py::TestHospital::test_has_capacity -v

# Run tests matching pattern
poetry run pytest -k "hospital" -v

# Run with coverage
poetry run pytest --cov=src/airmedsim --cov-report=html
```

## Frontend Tests (Playwright)

### E2E Tests
End-to-end tests for the web visualization interface.

**Location:** `web/frontend/tests/e2e/`

**Important:** Frontend tests require the backend API to be running. The `make test-frontend` command automatically starts and stops the backend for you.

**Run:**
```bash
# Recommended: Automatically starts/stops backend
make test-frontend

# Manual approach (requires backend running separately)
# Terminal 1: cd web/backend && poetry run uvicorn api:app
# Terminal 2: cd web/frontend && npm test
```

### Interactive Testing

```bash
# UI Mode (recommended for development) - automatically starts backend
make test-frontend-ui
# Note: Backend stays running for UI mode. Stop manually when done:
# kill `cat web/backend/.test-backend.pid` && rm web/backend/.test-backend.pid

# Manual approach with backend running separately:
# Terminal 1: cd web/backend && poetry run uvicorn api:app
# Terminal 2: cd web/frontend && npm run test:ui

# Headed mode (see browser) - requires backend running
cd web/frontend && npm run test:headed

# Debug specific test - requires backend running
cd web/frontend && npx playwright test --debug hospital-map.spec.ts
```

### Test Coverage

**Note:** All frontend tests call the real backend API. They do not use mocked data (except for intentional error testing).

**Hospital Map Tests** (`hospital-map.spec.ts`):
- ✅ Application loads with header
- ✅ Loading state displays
- ✅ Hospital statistics calculate correctly
- ✅ Map container renders
- ✅ Legend displays hospital types
- ✅ Instructions appear
- ✅ Responsive layout
- ✅ No console errors

**Simulation Loading Tests** (`simulation-loading.spec.ts`):
- ✅ Loading state when simulation clicked
- ✅ Simulation viewer displays on successful load
- ✅ Error handling for missing simulation files

**Simulation Viewer Tests** (`simulation-viewer.spec.ts`):
- ✅ Playback controls display
- ✅ Metrics dashboard renders
- ✅ Simulation summary shows
- ✅ Close button functionality
- ✅ Play/pause toggle

**Main App Tests** (`app.spec.ts`):
- ✅ Application header and layout
- ✅ Hospital data loading
- ✅ Map integration with Google Maps
- ✅ Error handling (intentionally mocked for testing errors)
- ✅ Accessibility compliance

### Playwright Reports

After running tests, view the HTML report:
```bash
cd web/frontend && npm run test:report
```

## Code Quality Checks

### Formatting
```bash
make format        # Auto-format with Black
make format-check  # Check formatting without changes
```

### Linting
```bash
make lint          # Run flake8
```

### Type Checking
```bash
make type-check    # Run mypy
```

### All Quality Checks
```bash
make check         # Run format-check, lint, and type-check
```

## CI/CD Integration

### GitHub Actions Workflows

**Main CI Pipeline** (`.github/workflows/ci.yml`):
- ✅ Backend unit tests
- ✅ Backend API tests
- ✅ Frontend Playwright tests
- ✅ Code quality checks (Black, flake8, mypy)
- ✅ Build validation
- ✅ Integration test (full simulation)

**Deploy Pipeline** (`.github/workflows/deploy.yml`):
- ✅ Frontend production build
- ✅ Docker image building
- ✅ Triggered on releases

### Running CI Locally

```bash
# Run all CI checks
make ci-test

# Individual CI steps
make format-check  # Black formatting check
make lint          # Flake8 linting
make type-check    # Mypy type checking
make test          # Backend tests
make test-backend  # API tests
```

## Test Configuration

### pytest Configuration
**File:** `pyproject.toml` (main tests) and `web/backend/pytest.ini` (API tests)

**Markers:**
- `@pytest.mark.api` - API endpoint tests
- `@pytest.mark.slow` - Slow-running tests (skip in CI)
- `@pytest.mark.integration` - Integration tests

**Run marked tests:**
```bash
# Run only API tests
pytest -m api

# Skip slow tests
pytest -m "not slow"

# Run integration tests
pytest -m integration
```

### Playwright Configuration
**File:** `web/frontend/playwright.config.ts`

**Features:**
- Automatic dev server startup
- Screenshot on failure
- Trace on retry
- HTML reporter
- Chromium browser only (fast)

## Writing New Tests

### Backend Test Example

```python
# tests/unit/test_my_feature.py
import pytest
from airmedsim.core.entities import Hospital, Location

class TestMyFeature:
    def test_something(self):
        """Test description"""
        # Arrange
        hospital = Hospital(...)

        # Act
        result = hospital.some_method()

        # Assert
        assert result == expected
```

### Frontend Test Example

```typescript
// web/frontend/tests/e2e/my-feature.spec.ts
import { test, expect } from '@playwright/test';

test.describe('My Feature', () => {
  test('should do something', async ({ page }) => {
    await page.goto('/');
    await expect(page.getByText('Something')).toBeVisible();
  });
});
```

## Troubleshooting

### Backend Tests Fail
```bash
# Ensure dependencies are installed
poetry install

# Check if modules can be imported
poetry run python -c "import airmedsim; print('OK')"

# Run with verbose output
poetry run pytest -vv --tb=long
```

### Frontend Tests Fail
```bash
# Ensure dependencies are installed
cd web/frontend && npm install

# Install/update Playwright browsers
npx playwright install chromium

# Run in debug mode
npx playwright test --debug

# Check if dev server starts
npm run dev

# If backend auto-start fails:
# 1. Check if backend dependencies installed: cd web/backend && poetry install
# 2. Check if port 8000 already in use: lsof -ti:8000
# 3. Kill any existing backend: kill $(lsof -ti:8000)
# 4. Clean up PID file: rm -f web/backend/.test-backend.pid
# 5. Run backend manually: cd web/backend && poetry run uvicorn api:app
```

### CI Fails
- Check GitHub Actions logs for specific error
- Run equivalent command locally: `make ci-test`
- Ensure all dependencies in `pyproject.toml` and `package.json`
- Verify Python version (3.11+) and Node version (20+)

## Coverage Goals

- **Backend:** 65% current (target >80%)
- **Frontend:** All critical user paths tested (15+ E2E test files)
- **API:** All endpoints have tests
- **Integration:** Full simulation runs successfully
- **Total Tests:** 244+ passing tests

## Performance Benchmarks

- Unit tests: <10 seconds
- API tests: <30 seconds
- E2E tests: <2 minutes
- Full CI pipeline: <5 minutes

## Best Practices

1. **Write tests first** (TDD) for new features
2. **Keep tests isolated** - no dependencies between tests
3. **Use descriptive names** - test names should explain what they test
4. **Mock external dependencies** - don't call real APIs in tests
5. **Test edge cases** - not just happy paths
6. **Keep tests fast** - mark slow tests with `@pytest.mark.slow`
7. **Update tests with code** - don't let tests get stale
8. **Run tests before committing** - use `make ci-test`

## Resources

- [pytest documentation](https://docs.pytest.org/)
- [Playwright documentation](https://playwright.dev/)
- [Testing Best Practices](https://testingjavascript.com/)
- [FastAPI Testing](https://fastapi.tiangolo.com/tutorial/testing/)

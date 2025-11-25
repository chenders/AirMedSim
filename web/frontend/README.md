# AirMedSim: Inter-Hospital Patient Transfer Simulation System

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![React 18](https://img.shields.io/badge/react-18-blue.svg)](https://reactjs.org/)
[![TypeScript](https://img.shields.io/badge/typescript-5.6-blue.svg)](https://www.typescriptlang.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

A discrete-event simulation system designed to analyze and optimize inter-hospital patient transfer coordination, with a focus on improving outcomes for rural and underserved populations.

![AirMedSim Screenshot](airmed%20simulaation.png)

## The Problem

Inter-hospital patient transfers currently face critical inefficiencies:
- **Median transfer time: 17 hours** (some cases taking up to 10 days)
- **70% increase in mortality** for rural sepsis patients
- **$6,897 additional cost** per transfer
- **Manual coordination** requiring dozens of phone calls per transfer
- **76% of transfers arrive overnight** when physician oversight is minimal

For Native American reservations and rural areas, these problems are magnified by:
- Geographic isolation (some reservations larger than entire states)
- Only **60% of healthcare needs funded** (IHS spending $2,849 per person vs. $7,717 national average)
- Limited facilities lacking basic equipment

## Solution

AirMedSim provides a discrete-event simulation framework to test and optimize transfer coordination strategies before real-world implementation. The system models:

- **Hospital network topology** with real facility data (beds, capabilities, locations)
- **Patient transfer requests** with configurable demand patterns
- **Ambulance fleets** (ground and air) with realistic capacity and routing
- **Coordination strategies** including centralized dispatch and regional hubs
- **Performance metrics** tracking wait times, utilization, and transfer success rates

## Features

### Simulation Engine
- **Discrete-event simulation** with priority queuing
- **Real hospital data** from CMS datasets for Montana
- **Configurable scenarios** for testing different strategies
- **Performance analytics** with detailed metrics tracking

### Web Visualization
- **Interactive map** showing Montana hospital network
- **Real-time playback** of simulation events
- **Animated ambulance movements** with status indicators
- **Metrics dashboard** tracking key performance indicators
- **Custom Tailwind UI** with responsive design

### Data Pipeline
- **Automated data collection** from CMS hospital datasets
- **Geocoding integration** for accurate hospital locations
- **Data validation** ensuring quality and completeness
- **Caching layer** for optimal performance

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 20+ and npm
- Poetry (Python package manager)

### Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/AirMedSim.git
cd AirMedSim

# Install Python dependencies
poetry install

# Install frontend dependencies
cd web/frontend
npm install
```

### Environment Setup

Create `.env` files with required API keys:

**Root `.env`:**
```bash
GOOGLE_MAPS_API_KEY=your_google_maps_api_key_here
```

**`web/frontend/.env.local`:**
```bash
VITE_GOOGLE_MAPS_API_KEY=your_google_maps_api_key_here
```

### Running the System

**1. Start the Backend API:**
```bash
cd web/backend
poetry run uvicorn api:app --reload
```

**2. Start the Frontend (in a new terminal):**
```bash
cd web/frontend
npm run dev
```

**3. Access the Application:**
- Frontend: http://localhost:5173
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

## Project Structure

```
AirMedSim/
├── src/airmedsim/           # Core simulation engine
│   ├── simulation/          # Discrete-event simulation logic
│   ├── data/                # Data loading and processing
│   └── config/              # Configuration management
├── web/                     # Web application
│   ├── backend/             # FastAPI backend
│   │   ├── api.py          # API endpoints
│   │   └── tests/          # Backend tests
│   └── frontend/            # React + TypeScript frontend
│       ├── src/            # Source code
│       │   ├── components/ # React components
│       │   ├── hooks/      # Custom React hooks
│       │   └── services/   # API client
│       └── tests/e2e/      # Playwright E2E tests
├── data/                    # Data files and cache
├── docs/                    # Documentation
└── outputs/                 # Simulation results
```

## Documentation

- [Project Plan](docs/PROJECT_PLAN.md) - Detailed development roadmap
- [API Documentation](http://localhost:8000/docs) - Interactive API docs (when backend is running)
- [Architecture Overview](docs/ARCHITECTURE.md) - System design and components
- [Development Guide](docs/DEVELOPMENT.md) - Contributing and development workflow

## Testing

### Backend Tests
```bash
cd web/backend
poetry run pytest tests/ -v
```

### Frontend Tests
```bash
cd web/frontend
npm test                    # Run Playwright tests
npm run test:ui            # Run tests with UI
npm run test:report        # View test report
```

### Simulation Tests
```bash
poetry run pytest src/airmedsim/tests/ -v
```

## Technology Stack

**Backend:**
- Python 3.11+ with Poetry
- FastAPI for REST API
- SimPy for discrete-event simulation
- Pandas for data processing
- Pytest for testing

**Frontend:**
- React 18 with TypeScript
- Vite for build tooling
- Tailwind CSS v3 for styling
- @vis.gl/react-google-maps for mapping
- Recharts for data visualization
- Playwright for E2E testing

**Data:**
- CMS Hospital Compare datasets
- Google Maps Geocoding API

## Current Status

### Implemented ✅
- Hospital data pipeline with real CMS data
- Core simulation engine with discrete-event logic
- OSRM integration for realistic road network routing
- Weather integration with NOAA API
- Multiple ambulance types (BLS/ALS/CCT ground, air)
- FastAPI backend with REST endpoints
- React frontend with interactive map visualization
- Simulation playback with animated ambulance tracking (0.5x-20x speed)
- Performance metrics dashboard with real-time KPIs
- Analytics dashboard with charts (Recharts)
- PDF report generation (executive, detailed, comparison)
- Tailwind CSS custom theme with resizable panels
- E2E test suite with Playwright (15+ test files)
- PostgreSQL database persistence with asyncpg
- Multi-region support with comparative analysis
- Policy optimization with multi-objective analysis
- Machine learning demand forecasting (SMA, ETS, ARIMA)

### In Progress 🚧
- Advanced LSTM models for complex seasonal patterns
- Anomaly detection for unusual demand patterns
- E2E test stability improvements for CI

### Planned 📋
- What-if scenario analysis
- WebSocket for real-time streaming
- Crew scheduling constraints

## Contributing

Contributions are welcome! Please see our [Development Guide](docs/DEVELOPMENT.md) for details on:
- Setting up your development environment
- Running tests
- Code style guidelines
- Submitting pull requests

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- Hospital data from Centers for Medicare & Medicaid Services (CMS)
- Mapping powered by Google Maps Platform
- Simulation framework built with SimPy

## Contact

For questions or collaboration inquiries, please open an issue on GitHub.

---

**Note:** This is a research and educational project. Simulation results should be validated with domain experts before implementation in real-world healthcare settings.

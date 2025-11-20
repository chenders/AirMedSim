# AirMedSim: Inter-Hospital Patient Transfer Coordination Simulation

A discrete event simulation framework for modeling and optimizing inter-hospital patient transfer coordination, with a focus on improving outcomes for rural and underserved populations.

## Problem Statement

Inter-hospital patient transfers currently suffer from critical inefficiencies:
- **Median transfer time: 17 hours** (some cases take up to 10 days)
- **70% increase in mortality** for rural sepsis patients
- Manual coordination requiring dozens of phone calls
- Particularly severe barriers for Native American reservations

The **Arizona Surge Line** proved that centralized coordination can achieve **59-minute median transfers** with **84% placement rates**. AirMedSim aims to simulate and optimize coordination strategies to replicate this success.

## Project Status

**Current Phase: Phase 1 - Foundation & Proof of Concept**

### Completed
- ✅ Core entity models (Patient, Hospital, Ambulance, TransferRequest)
- ✅ Configuration management system (YAML-based)
- ✅ Basic SimPy discrete event simulation engine
- ✅ Patient arrival process (Poisson distribution)
- ✅ Ambulance dispatch and resource management
- ✅ Event logging and metrics collection
- ✅ Command-line interface
- ✅ Unit tests for core entities

### Current Capabilities
The simulation can currently model:
- Patient arrivals with configurable rates and priorities
- Single or multiple ambulances as limited resources
- Basic transfer workflow (request → dispatch → transport → delivery)
- Timestamp tracking for all state transitions
- KPI calculation (wait times, transport times, total times)

## Quick Start

### Installation

1. **Install Poetry** (if not already installed):
   ```bash
   curl -sSL https://install.python-poetry.org | python3 -
   ```

2. **Install dependencies:**
   ```bash
   make install
   # Or: poetry install
   ```

### Common Commands (using Makefile)

```bash
make help          # Show all available commands
make test          # Run all tests with coverage
make run           # Run simulation with default config
make format        # Format code with Black
make lint          # Run flake8 linter
make check         # Run all code quality checks
make clean         # Remove generated files and caches
```

### Running a Simulation

Run the basic simulation with default configuration:

```bash
make run
# Or: poetry run python run_simulation.py
```

Run with custom configuration:

```bash
poetry run python run_simulation.py --config config/simulation_config.yaml
```

Save results to JSON:

```bash
make run-output
# Or: poetry run python run_simulation.py --output results/run1.json
```

### Running Tests

```bash
make test              # Run all tests with coverage
make test-verbose      # Run tests with verbose output
make test-unit         # Run only unit tests
```

Or using Poetry directly:
```bash
poetry run pytest              # All tests
poetry run pytest -v           # Verbose
poetry run pytest tests/unit/  # Unit tests only
```

## Project Structure

```
AirMedSim/
├── config/                       # Configuration files
│   └── simulation_config.yaml    # Main simulation parameters
├── src/
│   └── airmedsim/
│       ├── core/                 # Core domain entities
│       │   └── entities.py       # Patient, Hospital, Ambulance, etc.
│       ├── simulation/           # Simulation engine
│       │   └── engine.py         # SimPy-based simulation
│       ├── data/                 # Data ingestion and generation
│       ├── visualization/        # Plotting and dashboards
│       └── utils/                # Utilities
│           └── config.py         # Configuration management
├── tests/
│   ├── unit/                     # Unit tests
│   └── integration/              # Integration tests
├── data/                         # Data files
│   ├── raw/                      # Raw source data
│   ├── processed/                # Cleaned data
│   └── synthetic/                # Generated synthetic data
├── docs/                         # Documentation
├── notebooks/                    # Jupyter notebooks for analysis
├── run_simulation.py             # CLI runner
└── requirements.txt              # Python dependencies
```

## Configuration

Edit `config/simulation_config.yaml` to customize:

- **Simulation duration** and parameters
- **Patient arrival rates** and priority distributions
- **Hospital** locations and capabilities
- **Ambulance** fleet composition and speeds
- **Operational parameters** (scene times, dispatch times, etc.)

Example configuration:
```yaml
simulation:
  duration_hours: 24
  arrival_rate_per_hour: 2.0

resources:
  ambulances:
    - id: "AMB001"
      transport_mode: "GROUND_ALS"
      speed_mph: 50.0
```

## Development Roadmap

### Phase 1: Foundation (Current - Weeks 1-6)
- [x] Project structure and core entities
- [x] Basic SimPy simulation
- [x] Configuration system
- [x] Unit tests
- [ ] M/M/1 queueing theory validation

### Phase 2: Multi-Hospital Network (Weeks 7-14)
- [ ] CMS Hospital data integration
- [ ] Multiple hospitals with different capabilities
- [ ] OSRM routing for realistic distances
- [ ] PostgreSQL event sourcing database
- [ ] Multiple ambulance types

### Phase 3: Enhanced Realism (Weeks 15-22)
- [ ] Synthetic data generator
- [ ] NOAA weather integration
- [ ] Time-dependent arrival patterns
- [ ] Dynamic bed capacity
- [ ] Priority queueing

### Phase 4: Policy Comparison (Weeks 23-30)
- [ ] Multiple dispatch algorithms
- [ ] Design of experiments framework
- [ ] Statistical analysis and comparison
- [ ] Sensitivity analysis

### Phase 5: Visualization (Weeks 31-38)
- [ ] React dashboard
- [ ] Google Maps/Leaflet integration
- [ ] Real-time animation
- [ ] Interactive scenario comparison

### Phase 6: Validation & Publication (Weeks 39-46)
- [ ] Expert clinical validation
- [ ] Comprehensive documentation
- [ ] Academic publication
- [ ] Funding proposal

## Key Performance Indicators (KPIs)

The simulation tracks:

- **Wait time**: Request to dispatch
- **Response time**: Dispatch to arrival at origin
- **Scene time**: Time at origin hospital
- **Transport time**: Origin to destination travel
- **Total time**: Request to completion
- **Resource utilization**: Ambulance busy percentage
- **Transfer success rate**: Completed vs. requested

## Technology Stack

- **Simulation**: SimPy (discrete event simulation)
- **Data**: pandas, numpy, scipy
- **Database**: PostgreSQL with SQLAlchemy (Phase 2+)
- **Routing**: OSRM (Phase 2+)
- **Visualization**: matplotlib, seaborn (current); React + Deck.gl (Phase 5)
- **Testing**: pytest, hypothesis
- **Configuration**: YAML
- **Deployment**: Docker (Phase 2+)

## Contributing

This is currently a research project. For questions or collaboration:
- Review `CLAUDE.md` for detailed project context and goals
- Ensure all tests pass before committing
- Follow PEP 8 style guidelines
- Add tests for new functionality

## License

[To be determined]

## References

See `CLAUDE.md` for comprehensive research citations and background on:
- Inter-hospital transfer coordination crisis
- Existing solutions (Arizona Surge Line, CentralLogic, etc.)
- Healthcare interoperability standards (HL7 FHIR, Epic, Cerner)
- Simulation methodology
- Validation requirements

## Acknowledgments

This project aims to address the critical healthcare access disparities affecting rural communities and Native American reservations through evidence-based simulation and optimization.

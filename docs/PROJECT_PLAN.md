# AirMedSim: Visualization Enhancement Plan

## Overview
Interactive simulation playback system with animated ambulance movements, real-time metrics, and playback controls.

## Project Status

### Phase 1: Foundation ✅ COMPLETED
- Core simulation engine with SimPy
- Patient arrival process (Poisson distribution)
- Basic ambulance dispatch logic
- Event logging and metrics collection

### Phase 2: Backend & Data ✅ COMPLETED
- FastAPI backend with REST endpoints
- CMS hospital data integration
- Geocoding with Google Maps API
- Response caching for performance
- Hospital network for Montana (55 hospitals)

### Phase 3: Web Visualization ✅ COMPLETED
- React 18 frontend with TypeScript
- Google Maps integration (@vis.gl/react-google-maps)
- Interactive hospital map
- Custom Tailwind CSS v3 theme
- Playwright E2E testing

### Phase 4: Simulation Playback ✅ COMPLETED
- Real-time simulation playback engine
- Animated ambulance tracking with status colors
- Play/pause/reset/speed controls (0.5x to 20x)
- Timeline scrubber for seeking
- Live metrics dashboard
- Time series charts (wait times, transport times)
- Responsive design for mobile and desktop

### Phase 5: Enhanced Realism 🚧 IN PROGRESS
- [ ] Weather API integration (NOAA)
- [x] Multiple ambulance types (BLS/ALS/CCT ground, air) ✅
  - Ground BLS (Basic Life Support) - 45 mph, stable patients only
  - Ground ALS (Advanced Life Support) - 55 mph, critical/urgent patients
  - Ground CCT (Critical Care Transport) - 50 mph, all patient types
  - Air ambulances - 150 mph, 175-mile range, all patient types
  - Capability-based dispatch matching vehicle type to patient priority
  - Range limitations for air ambulances
  - Visual differentiation with vehicle-specific icons (🚁/🚑/🚐)
  - Comprehensive backend and E2E tests
- [x] OSRM routing for realistic road networks ✅
- [ ] Traffic-aware routing
- [ ] Crew scheduling constraints

### Phase 6: Database Integration 📋 PLANNED
- [ ] PostgreSQL for event sourcing
- [ ] Persistent simulation history
- [ ] Materialized views for analytics
- [ ] Historical data comparison

### Phase 7: Optimization & Validation 📋 PLANNED
- [ ] Multiple dispatch algorithms (closest, predictive, priority)
- [ ] Bed reservation strategies
- [ ] Vehicle positioning optimization
- [ ] Clinical stakeholder validation
- [ ] Statistical sensitivity analysis

## Technology Stack

### Simulation Engine
- Python 3.11+ with Poetry
- SimPy for discrete-event simulation
- Pandas for data processing

### Backend
- FastAPI for REST API
- Pydantic for data validation
- HTTPX for external APIs
- Python-dotenv for configuration

### Frontend
- React 18 with functional components
- TypeScript 5.6 for type safety
- Vite for build tooling
- Tailwind CSS v3 with custom theme
- @vis.gl/react-google-maps for mapping
- Recharts for data visualization
- Playwright for E2E testing

### Data Sources
- CMS Hospital Compare (hospital data)
- Google Maps Geocoding API
- NOAA Weather API (planned)
- OSRM routing engine (planned)

## Key Components Implemented

### Core Files Created:
1. `web/frontend/src/hooks/useSimulationPlayer.ts` - Animation engine
2. `web/frontend/src/components/PlaybackControls.tsx` - Playback UI
3. `web/frontend/src/components/MetricsDashboard.tsx` - Statistics & charts
4. `web/frontend/src/components/AnimatedAmbulance.tsx` - Moving ambulance markers
5. `web/frontend/src/components/SimulationViewer.tsx` - Main container
6. Updated `web/frontend/src/App.tsx` - Integrated simulation mode
7. `tailwind.config.js` - Custom purple gradient theme
8. `tests/e2e/app.spec.ts` - E2E test suite

### Features Delivered:
- ✅ Real-time simulation playback with smooth animations
- ✅ Play/pause/reset/speed controls
- ✅ Timeline scrubber for seeking
- ✅ Live metrics dashboard with 4 key statistics
- ✅ Time series charts
- ✅ Color-coded ambulance markers by status:
  - 🔵 Idle (at base)
  - 🟡 Dispatched/En route
  - 🟢 At scene (loading patient)
  - 🔴 Transporting patient
  - ⚪ Returning to base
- ✅ Multiple ambulance types with visual differentiation:
  - 🚁 Air ambulances (helicopters)
  - 🚑 Ground ALS/CCT ambulances
  - 🚐 Ground BLS ambulances
- ✅ Capability-based dispatch (matching vehicle to patient priority)
- ✅ Range limitations for air ambulances (175 miles)
- ✅ Hospital markers with info windows
- ✅ Resizable panels with localStorage persistence
- ✅ Responsive design
- ✅ Custom gradient UI theme
- ✅ Zero TypeScript errors
- ✅ Comprehensive test coverage (52 backend, 14+ E2E tests)

## Animation System

### Event Processing
1. Load simulation events from results JSON
2. Create timeline of all events sorted by timestamp
3. Track ambulance states by processing events
4. Interpolate positions between waypoints
5. Calculate metrics at current simulation time

### Position Interpolation
Smooth movement using linear interpolation:
```typescript
function interpolatePosition(
  start: Position,
  end: Position,
  progress: number // 0-1
): Position {
  return {
    lat: start.lat + (end.lat - start.lat) * progress,
    lng: start.lng + (end.lng - start.lng) * progress
  };
}
```

### Animation Loop
Uses `requestAnimationFrame` for 60fps animation with time compression (168-hour simulation → configurable playback speed).

## File Structure
```
AirMedSim/
├── src/airmedsim/           # Simulation engine
│   ├── simulation/          # SimPy discrete-event logic
│   ├── data/                # CMS data loading
│   └── core/                # Core entities
├── web/
│   ├── backend/             # FastAPI backend
│   │   ├── api.py          # REST endpoints
│   │   └── tests/          # Backend tests
│   └── frontend/            # React frontend
│       ├── src/
│       │   ├── components/ # React components
│       │   ├── hooks/      # Custom hooks
│       │   ├── services/   # API client
│       │   └── types/      # TypeScript types
│       └── tests/e2e/      # Playwright tests
├── data/                    # Hospital data cache
├── docs/                    # Documentation
│   ├── ARCHITECTURE.md     # System architecture
│   ├── DEVELOPMENT.md      # Development guide
│   └── PROJECT_PLAN.md     # This file
└── config/                  # Simulation configs
```

## Quick Start

### 1. Install Dependencies
```bash
# Backend
poetry install

# Frontend
cd web/frontend && npm install
```

### 2. Set Up Environment
Create `.env` with `GOOGLE_MAPS_API_KEY`
Create `web/frontend/.env.local` with `VITE_GOOGLE_MAPS_API_KEY`

### 3. Run Application
```bash
# Terminal 1: Backend
cd web/backend && poetry run uvicorn api:app --reload

# Terminal 2: Frontend
cd web/frontend && npm run dev
```

### 4. Access
- Frontend: http://localhost:5173
- API Docs: http://localhost:8000/docs

## Testing

### E2E Tests
```bash
cd web/frontend
npm test                    # Run all tests
npm run test:ui            # Interactive UI mode
npm run test:report        # View HTML report
```

### Backend Tests
```bash
cd web/backend
poetry run pytest tests/ -v
```

## Current Capabilities

The system can currently:
- Model patient arrivals with configurable rates and priority levels
- Simulate multiple ambulance types (BLS/ALS/CCT ground, air) as limited resources
- Capability-based dispatch matching vehicle type to patient priority
- Range limitations for air ambulances (175-mile operational radius)
- Track full transfer workflow (request → dispatch → transport → delivery)
- OSRM routing with realistic road networks and actual travel distances
- Visualize hospital network on interactive map with color-coded markers
- Animate ambulance movements with real-time playback
- Display live metrics and performance charts
- Resizable UI panels with persistent user preferences
- Load and replay simulation results
- Comprehensive test coverage (52 backend tests, 14+ E2E tests)

## Next Steps

1. **Weather integration** - Add NOAA API for air transport constraints
   - Icing conditions, fog, IMC weather restrictions
   - Real-time weather impact on dispatch decisions
   - Historical weather patterns for simulation validation
2. **Traffic-aware routing** - Enhance OSRM with time-of-day traffic patterns
   - Peak hour congestion modeling
   - Dynamic route selection based on traffic
   - Rural vs urban speed adjustments
3. **Crew scheduling constraints** - Add realistic staffing limitations
   - Shift schedules and handoffs
   - Fatigue modeling
   - Availability patterns by time of day
4. **Database layer** - Add PostgreSQL for event sourcing
   - Persistent simulation history
   - Materialized views for analytics
   - Historical data comparison
5. **Validation study** - Compare simulation to real transfer data
   - Statistical sensitivity analysis
   - Clinical stakeholder validation
   - Parameter calibration from historical records

## Key Performance Indicators

### Time-Based Metrics
- Call-to-dispatch time (target: < 10 min)
- Dispatch-to-arrival time (target: < 30 min)
- Scene time (target: < 15 min)
- Total transfer time (target: < 4 hours critical cases)

### Resource Utilization
- Ambulance utilization rate
- Hospital bed occupancy (target: 85-95%)
- Vehicle queue length

### Clinical Quality
- Transfer refusal rate
- Adverse events per 1000 transfers
- Appropriate transfer rate

## Benefits

1. **Visual Understanding** - See exactly how transfers flow
2. **Validation** - Verify simulation behaves correctly
3. **Presentation** - Compelling visualization for stakeholders
4. **Debugging** - Identify bottlenecks visually
5. **Comparison** - Compare different dispatch strategies
6. **Education** - Teaching tool for EMS systems

## Future Enhancements

- WebSocket support for live simulations
- Multiple strategy comparison (side-by-side)
- Hospital capacity visualization
- Transfer queue visualization
- Export animation as video
- VR/3D visualization mode
- Microservices architecture for independent scaling
- Real-time collaboration features

---

**Status**: ✅ Core visualization system complete and functional
**Next**: Enhanced realism features (weather, routing, multi-vehicle)

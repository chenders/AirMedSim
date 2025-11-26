# AirMedSim Architecture

## System Overview

AirMedSim is built as a modern web application with three main components:

1. **Simulation Engine** (Python/SimPy) - Discrete-event simulation core
2. **Backend API** (FastAPI) - RESTful API serving hospital data and simulation results
3. **Frontend** (React/TypeScript) - Interactive visualization and playback

## Architecture Diagram

```
┌─────────────────┐
│   React Frontend│
│   (Port 5173)   │
│                 │
│  - Interactive  │
│    Hospital Map │
│  - Simulation   │
│    Playback     │
│  - Metrics      │
│    Dashboard    │
└────────┬────────┘
         │ HTTP/REST
         ▼
┌─────────────────┐
│  FastAPI Backend│
│   (Port 8000)   │
│                 │
│  - Hospital API │
│  - Simulation   │
│    Results API  │
│  - Config API   │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  SimPy Engine   │
│                 │
│  - Discrete-    │
│    Event Sim    │
│  - Resource     │
│    Management   │
│  - Event Queue  │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   Data Layer    │
│                 │
│  - CMS Hospital │
│    Data         │
│  - Simulation   │
│    Results      │
│  - Cache (JSON) │
└─────────────────┘
```

## Component Details

### Frontend (React + TypeScript + Tailwind)

**Key Technologies:**
- **React 18** with functional components and hooks
- **TypeScript 5.6** for type safety
- **Vite** for fast development and optimized builds
- **Tailwind CSS v3** for styling with custom theme
- **@vis.gl/react-google-maps** for mapping
- **Recharts** for data visualization
- **Playwright** for E2E testing

**Components:**
- `App.tsx` - Main application container with hospital data loading
- `Map.tsx` - Google Maps integration with hospital markers
- `SimulationViewer.tsx` - Simulation playback container
- `PlaybackControls.tsx` - Play/pause/speed controls
- `MetricsDashboard.tsx` - Real-time metrics display
- `AnimatedAmbulance.tsx` - Ambulance marker with status

**Custom Hooks:**
- `useSimulationPlayer.ts` - Manages simulation playback state and animation
  - Implements a 6-phase ambulance state machine
  - Handles event-driven position calculation
  - Supports multi-transfer scenarios with transfer_id tracking

**State Management:**
- React hooks (useState, useEffect, useCallback)
- Props drilling for component communication
- Local state for UI interactions

### Backend (FastAPI + Python)

**API Endpoints:**

```
GET /api/hospitals
  - Returns list of all Montana hospitals with geocoded locations
  - Cached in data/hospitals_cache.json
  - Response: { hospitals: Hospital[], count: number }

GET /api/config/{simulation_name}
  - Returns simulation configuration
  - Includes ambulance fleet definition
  - Response: { ambulances: Ambulance[], ... }

GET /api/results/{filename}
  - Returns simulation results
  - Includes events and summary statistics
  - Response: { summary: Summary, events: Event[] }
```

**Data Models:**
```python
class Hospital(BaseModel):
    id: str
    name: str
    latitude: float
    longitude: float
    city: str
    type: str
    total_beds: int
    has_emergency: bool
    rating: Optional[float]

class Ambulance(BaseModel):
    id: str
    base_hospital: str
    vehicle_type: str  # 'helicopter' | 'ground'
    capacity: int

class Event(BaseModel):
    time: float
    type: str
    ambulance_id: str
    details: dict
```

**CORS Configuration:**
- Allows localhost:5173 for development
- Configurable for production deployments

### Simulation Engine (SimPy)

**Core Components:**

```python
# Environment
env = simpy.Environment()

# Resources
ambulances = [simpy.Resource(env, capacity=1) for _ in fleet]
hospital_beds = {h.id: simpy.Container(env, capacity=h.beds, init=h.beds) for h in hospitals}

# Processes
def patient_generator(env, hospitals, ambulances):
    """Generates patient transfer requests"""
    while True:
        yield env.timeout(random.expovariate(arrival_rate))
        env.process(handle_transfer(env, ...))

def handle_transfer(env, patient, hospitals, ambulances):
    """Manages individual transfer lifecycle"""
    # 1. Request ambulance
    # 2. Travel to origin
    # 3. Load patient
    # 4. Travel to destination
    # 5. Unload patient
    # 6. Release ambulance
```

**Event Collection:**
- All state changes logged with timestamps
- Events stored in list for post-processing
- Summary statistics calculated after simulation

**Ambulance Lifecycle Events:**

The simulation engine emits a complete sequence of events for each transfer,
enabling smooth animation without teleportation:

```
1. ambulance_dispatched      - Ambulance assigned to transfer
   Fields: transfer_id, ambulance_id, origin_lat/lng, destination_lat/lng

2. ambulance_arrived_at_scene - Ambulance reaches patient location
   Fields: transfer_id, ambulance_id

3. patient_loaded            - Patient loaded into ambulance
   Fields: transfer_id, ambulance_id

4. ambulance_departed_scene  - Ambulance leaves for destination
   Fields: transfer_id, ambulance_id, route_geometry (optional)

5. ambulance_arrived_at_hospital - Ambulance reaches destination
   Fields: transfer_id, ambulance_id, destination_lat/lng, travel_time_to_hospital

6. transfer_completed        - Patient handoff complete
   Fields: transfer_id, wait_time, total_time

7. ambulance_returning       - Ambulance starts return to base
   Fields: transfer_id, ambulance_id, origin_lat/lng (hospital), destination_lat/lng (base)

8. ambulance_returned        - Ambulance back at base, ready for next dispatch
   Fields: transfer_id, ambulance_id, base_lat/lng, return_travel_time
```

**Ambulance State Machine (Frontend):**

The `useSimulationPlayer` hook tracks ambulance positions through 6 phases:

```
┌─────────┐   dispatch   ┌──────────────────┐
│  idle   │ ───────────► │ en_route_to_scene│
└─────────┘              └────────┬─────────┘
     ▲                            │ arrived_at_scene
     │                            ▼
     │                   ┌──────────────────┐
     │                   │    at_scene      │
     │                   └────────┬─────────┘
     │                            │ departed_scene
     │                            ▼
     │                   ┌──────────────────────┐
     │                   │ en_route_to_hospital │
     │                   └────────┬─────────────┘
     │                            │ arrived_at_hospital
     │                            ▼
     │                   ┌──────────────────┐
     │                   │   at_hospital    │
     │                   └────────┬─────────┘
     │                            │ ambulance_returning
     │                            ▼
     │                   ┌──────────────────┐
     │   returned        │    returning     │
     └───────────────────┴──────────────────┘
```

Each phase calculates position by interpolating between waypoints based on
elapsed time and event timestamps.

### Data Pipeline

**Hospital Data Collection:**

1. Download from CMS Hospital Compare dataset
2. Filter for Montana hospitals
3. Geocode addresses using Google Maps API
4. Cache results in JSON format
5. Validate data quality

**Caching Strategy:**
- Hospital data cached for 30 days
- Simulation results stored permanently
- Configuration files version controlled

## Data Flow

### Loading Hospital Data

```
User → Frontend → Backend → Cache Check → CMS API → Geocoding → Cache → Response
```

### Running Simulation

```
User Config → SimPy Engine → Event Generation → Results JSON → Backend → Frontend Playback
```

### Playback Animation

```
Simulation Results → useSimulationPlayer Hook → State Updates → Component Re-renders → Animated Map
```

## Deployment Architecture

### Development

```
Terminal 1: cd web/backend && poetry run uvicorn api:app --reload
Terminal 2: cd web/frontend && npm run dev
```

### Production (Future)

```
Docker Compose:
  - Nginx reverse proxy
  - FastAPI backend (Gunicorn + Uvicorn workers)
  - React frontend (static build)
  - PostgreSQL database (planned)
```

## Technology Choices Rationale

**Why SimPy?**
- Pure Python discrete-event simulation
- Excellent for queueing systems
- Well-documented with healthcare examples
- Easy integration with Python ecosystem

**Why FastAPI?**
- Fast, modern Python web framework
- Automatic API documentation (OpenAPI/Swagger)
- Type hints and validation with Pydantic
- Async support for scalability

**Why React + TypeScript?**
- Component-based architecture
- Strong typing prevents bugs
- Large ecosystem of libraries
- Excellent developer experience

**Why Tailwind CSS?**
- Utility-first approach
- Consistent design system
- Minimal CSS bundle size
- Easy customization

**Why @vis.gl/react-google-maps?**
- Official Google Maps integration
- React-friendly API
- Advanced features (deck.gl integration)
- Better than previous react-google-maps library

## Performance Considerations

**Frontend:**
- Marker clustering for dense hospital networks
- Virtualized scrolling for event feeds
- WebSocket updates instead of polling
- Lazy loading of simulation data

**Backend:**
- Response caching with TTL
- Async request handling
- Efficient JSON serialization
- Connection pooling (future with PostgreSQL)

**Simulation:**
- Efficient event queue (heapq in SimPy)
- Minimal state tracking
- Batch result processing
- Configurable time step granularity

## Security Considerations

**API Security:**
- CORS whitelisting
- Input validation with Pydantic
- No sensitive data in responses
- Rate limiting (future)

**Data Privacy:**
- Synthetic patient data only
- No PHI in current implementation
- Geographic data publicly available
- Simulation results anonymized

## Testing Strategy

**Frontend:**
- E2E tests with Playwright
- Unit tests with Vitest (useSimulationPlayer state machine tests)
- Visual regression tests

**Backend:**
- Unit tests with pytest
- API integration tests
- Data validation tests

**Simulation:**
- Unit tests for core logic
- Validation against analytical models
- Sensitivity analysis

## Future Enhancements

**Planned Architecture Changes:**

1. **Database Integration**
   - PostgreSQL for persistent storage
   - Event sourcing for simulation history
   - Materialized views for analytics

2. **Real-time Collaboration**
   - WebSocket for live updates
   - Multi-user simulation runs
   - Shared scenarios

3. **Advanced Analytics**
   - Time-series analysis
   - Statistical comparison tools
   - Optimization algorithms

4. **Microservices**
   - Separate simulation engine service
   - Dedicated data ingestion service
   - Independent scaling

## Dependencies

**Backend:**
```
fastapi>=0.104.0
uvicorn[standard]>=0.24.0
pydantic>=2.4.0
pandas>=2.1.0
simpy>=4.0.0
python-dotenv>=1.0.0
httpx>=0.25.0
```

**Frontend:**
```
react@18.3.1
typescript@5.6.2
@vis.gl/react-google-maps@1.7.1
tailwindcss@3.4.18
@playwright/test@1.49.1
vite@6.0.5
```

## Configuration

**Environment Variables:**
- `GOOGLE_MAPS_API_KEY` - For geocoding and mapping
- `VITE_GOOGLE_MAPS_API_KEY` - Frontend map rendering
- `API_BASE_URL` - Backend API endpoint (production)

**Configuration Files:**
- `tailwind.config.js` - Tailwind theme customization
- `vite.config.ts` - Vite build configuration
- `playwright.config.ts` - E2E test configuration
- `pyproject.toml` - Python dependencies

## Monitoring and Observability (Future)

- Application metrics (Prometheus)
- Error tracking (Sentry)
- Performance monitoring (APM)
- Log aggregation (ELK stack)

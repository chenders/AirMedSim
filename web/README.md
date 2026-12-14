# AirMedSim Web Visualization

Interactive web dashboard for visualizing Montana hospital transfer network and simulation results.

## Features

- **Interactive Map**: Google Maps showing all 55 Montana hospitals
- **Hospital Details**: Click markers to view capacity, type, services
- **Real-time Stats**: Dashboard with key network metrics
- **Color-coded Markers**:
  - 🔴 Red: Acute Care Hospitals (Regional Centers)
  - 🔵 Blue: Critical Access Hospitals (Rural)
  - 🟢 Green: Veterans Administration

## Quick Start

### Full stack in Docker (recommended)

No host Python or Node required. Needs Docker, `make`, `bash`, `curl` and a
Google Maps API key in the root `.env` as `GOOGLE_MAPS_API_KEY` (`make up`
creates `.env` from `.env.example` on first run; the map shows an error until
the key is set):

```bash
make setup-osrm   # first time only: build Montana routing data
make up           # start the whole stack
```

Open **http://localhost:9000** (nginx). Frontend is also on
http://localhost:9003, backend API on http://localhost:9002. Stop with
`make down`.

### Local host development

#### Prerequisites

- Python 3.12 with Poetry
- Node.js 20+
- Google Maps API key in `web/frontend/.env.local` as
  `VITE_GOOGLE_MAPS_API_KEY=...` (Vite only reads `VITE_`-prefixed variables)

#### Start Everything (Easy Way)

```bash
# From project root
./start-web.sh
```

This starts both backend (port 8000) and frontend (port 5173).

### Start Manually

**Backend:**
```bash
# From project root
poetry run python web/backend/api.py
```

**Frontend:**
```bash
cd web/frontend
npm run dev
```

Then open: http://localhost:5173

## API Endpoints

- `GET /api/hospitals` - Get Montana hospital network
- `GET /api/config?config_name=montana_simulation` - Get simulation config
- `GET /api/results/{filename}` - Load simulation results
- `POST /api/simulation/run` - Run new simulation

## Technology Stack

**Backend:**
- FastAPI (Python web framework)
- Serves hospital data and simulation results
- CORS enabled for local development

**Frontend:**
- React 18 + TypeScript
- Vite (fast dev server)
- @vis.gl/react-google-maps (official Google Maps for React)
- Recharts (for future metrics visualization)
- Axios (HTTP client)

## Project Structure

```
web/
├── backend/
│   ├── api.py              # FastAPI server
│   └── requirements.txt    # Backend dependencies
└── frontend/
    ├── src/
    │   ├── components/
    │   │   └── Map.tsx          # Google Maps component
    │   ├── services/
    │   │   └── api.ts           # API client
    │   ├── types/
    │   │   └── index.ts         # TypeScript types
    │   ├── App.tsx              # Main app
    │   └── App.css              # Styles
    ├── package.json
    └── .env.local          # Google Maps API key
```

## Implemented Features

- ✅ Simulation playback with animated ambulances (smooth interpolation)
- ✅ Real-time metrics dashboard with charts (Recharts)
- ✅ Play/pause/speed controls (0.5x to 20x)
- ✅ Multiple ambulance types with visual icons (🚁 🚑 🚐)
- ✅ Analytics dashboard with KPI statistics
- ✅ PDF report generation (executive, detailed, comparison)
- ✅ Resizable panels with localStorage persistence

## Planned Enhancements

- [ ] Scenario comparison view (side-by-side)
- [ ] Export screenshots and recordings
- [ ] WebSocket for real-time streaming
- [ ] What-if scenario builder

## Development

**Hot Reload:** Both servers support hot reload - changes appear instantly.

**Environment Variables:**
- `VITE_GOOGLE_MAPS_API_KEY` - Google Maps API key
- `VITE_API_URL` - Backend API URL (default: http://localhost:8000)

**Build for Production:**
```bash
cd web/frontend
npm run build
```

## Troubleshooting

**"Failed to load hospital data":**
- Make sure backend is running on port 8000
- Check `poetry run python web/backend/api.py` output for errors

**Map not loading:**
- Verify Google Maps API key in `web/frontend/.env.local`
- Check browser console for API key errors

**Port already in use:**
- Backend: Change port in `api.py` (default 8000)
- Frontend: Vite will auto-increment (5173, 5174, etc.)

# AirMedSim Visualization Enhancement Plan

## Overview
Interactive simulation playback system with animated ambulance movements, real-time metrics, and playback controls.

## Architecture

### 1. Type System ✅ COMPLETED
Located in: `web/frontend/src/types/index.ts`

**New Types Added:**
- `Position` - lat/lng coordinates
- `AmbulanceState` - tracks ambulance position and status
- `AnimationState` - manages playback state
- `TimeSeriesDataPoint` - for charts
- `SimulationMetrics` - live statistics

### 2. Components to Build

#### A. PlaybackControls Component
**File**: `web/frontend/src/components/PlaybackControls.tsx`

**Features:**
- Play/Pause/Reset buttons
- Speed selector (1x, 2x, 5x, 10x)
- Timeline scrubber (drag to any simulation time)
- Current time display (e.g., "2.5 hours / 168 hours")
- Progress bar

**Props:**
```typescript
interface PlaybackControlsProps {
  isPlaying: boolean;
  currentTime: number;
  totalDuration: number;
  speed: number;
  onPlay: () => void;
  onPause: () => void;
  onReset: () => void;
  onSpeedChange: (speed: number) => void;
  onSeek: (time: number) => void;
}
```

#### B. AnimatedAmbulance Component
**File**: `web/frontend/src/components/AnimatedAmbulance.tsx`

**Features:**
- Renders ambulance marker on Google Maps
- Animates position using requestAnimationFrame
- Shows path (polyline) from origin → scene → hospital → base
- Color-coded by status:
  - 🔵 Idle (at base)
  - 🟡 Dispatched/En route
  - 🟢 At scene (loading patient)
  - 🔴 Transporting patient
  - ⚪ Returning to base

**Props:**
```typescript
interface AnimatedAmbulanceProps {
  ambulanceState: AmbulanceState;
  map: google.maps.Map;
}
```

#### C. MetricsDashboard Component
**File**: `web/frontend/src/components/MetricsDashboard.tsx`

**Features:**
- Live statistics panel
- Key metrics:
  - Active transfers (current)
  - Completed transfers
  - Average wait time
  - Average transport time
  - Hospital utilization (%)

**Charts** (using Recharts or Chart.js):
- Line chart: Wait times over simulation time
- Line chart: Transport times over simulation time
- Bar chart: Transfers by hour
- Heatmap: Hospital utilization

**Props:**
```typescript
interface MetricsDashboardProps {
  metrics: SimulationMetrics;
  currentTime: number;
}
```

#### D. SimulationPlayer Hook
**File**: `web/frontend/src/hooks/useSimulationPlayer.ts`

**Responsibilities:**
- Load simulation results from API
- Parse events into timeline
- Manage animation state (playing, paused, time, speed)
- Update ambulance positions based on events
- Calculate metrics at current time
- Handle playback controls (play, pause, seek, speed)

**Usage:**
```typescript
const {
  isPlaying,
  currentTime,
  speed,
  ambulances,
  metrics,
  play,
  pause,
  reset,
  setSpeed,
  seek
} = useSimulationPlayer(simulationResults);
```

### 3. Animation Algorithm

#### Event Processing
1. **Load simulation events** from results JSON
2. **Create timeline** of all events sorted by timestamp
3. **Track ambulance states** by processing events:
   - `ambulance_dispatched` → start en route to scene
   - Arrival at scene (calculated) → load patient
   - Departure from scene → en route to hospital
   - Arrival at hospital → deliver patient
   - Departure from hospital → return to base

#### Position Interpolation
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

#### Animation Loop
```typescript
function animate() {
  const delta = (Date.now() - lastUpdate) / 1000; // seconds
  const simTimeDelta = delta * speed; // scaled by playback speed

  currentTime += simTimeDelta;

  // Update ambulance positions
  ambulances.forEach(amb => {
    if (amb.path && amb.path.length > 1) {
      // Interpolate along path
      const segment = getCurrentSegment(amb, currentTime);
      amb.position = interpolate Position(segment.start, segment.end, segment.progress);
    }
  });

  // Update metrics
  metrics = calculateMetrics(events, currentTime);

  if (isPlaying) {
    requestAnimationFrame(animate);
  }
}
```

### 4. Integration with Existing App

**Update `App.tsx`:**
```typescript
// Add state for simulation mode
const [simulationResults, setSimulationResults] = useState<SimulationResults | null>(null);
const [showSimulation, setShowSimulation] = useState(false);

// Add button to load and play simulation
<button onClick={() => loadSimulation('montana_baseline.json')}>
  Load Simulation
</button>

{showSimulation && simulationResults && (
  <SimulationViewer results={simulationResults} hospitals={hospitals} />
)}
```

### 5. Required Dependencies

Install charting library:
```bash
cd web/frontend
npm install recharts
npm install @types/recharts --save-dev
```

Or Chart.js alternative:
```bash
npm install chart.js react-chartjs-2
```

### 6. File Structure
```
web/frontend/src/
├── components/
│   ├── AnimatedAmbulance.tsx     [NEW]
│   ├── MetricsDashboard.tsx      [NEW]
│   ├── PlaybackControls.tsx      [NEW]
│   ├── SimulationViewer.tsx      [NEW] (container)
│   └── Map.tsx                    [EXISTS]
├── hooks/
│   ├── useSimulationPlayer.ts    [NEW]
│   └── useAnimationFrame.ts      [NEW]
├── utils/
│   ├── animationHelpers.ts       [NEW]
│   └── metricsCalculator.ts      [NEW]
└── types/
    └── index.ts                   [UPDATED] ✅
```

### 7. Implementation Steps

1. ✅ **Type Definitions** - DONE
2. ✅ **Install Dependencies** - recharts installed
3. ✅ **Create useSimulationPlayer hook** - core animation logic implemented
4. ✅ **Build PlaybackControls** - UI for controlling playback completed
5. ✅ **Build AnimatedAmbulance** - moving markers on map completed
6. ✅ **Build MetricsDashboard** - statistics and charts completed
7. ✅ **Create SimulationViewer** - container component completed
8. ✅ **Integrate with App.tsx** - simulation mode toggle added
9. **Test with real simulation results** - Ready for testing
10. **Polish and optimize** - Future enhancements

### 8. Next Steps

**Immediate:**
1. Install chart library: `cd web/frontend && npm install recharts @types/recharts`
2. Create `useSimulationPlayer.ts` hook
3. Build `PlaybackControls.tsx` component
4. Test with existing Montana simulation results

**Future Enhancements:**
- WebSocket support for live simulations
- ✅ Multiple ambulance types (ground, helicopter, fixed-wing) - IMPLEMENTED
- ✅ Air ambulance altitude visualization - IMPLEMENTED
- Hospital capacity visualization (bed availability)
- Transfer request queue visualization
- Comparison mode (multiple strategies side-by-side)
- Export animation as video
- VR/3D visualization mode

### 9. Sample Usage

```typescript
// In App.tsx
import { SimulationViewer } from './components/SimulationViewer';

function App() {
  // ... existing code ...

  const [simResults, setSimResults] = useState(null);

  const loadSimulation = async () => {
    const results = await apiClient.getResults('montana_baseline.json');
    setSimResults(results);
  };

  return (
    <div className="app">
      {!simResults ? (
        <>
          {/* Current hospital map view */}
          <button onClick={loadSimulation}>▶️ Load Simulation</button>
        </>
      ) : (
        <SimulationViewer
          results={simResults}
          hospitals={hospitals}
          onClose={() => setSimResults(null)}
        />
      )}
    </div>
  );
}
```

## Benefits

1. **Visual Understanding** - See exactly how transfers flow through the system
2. **Validation** - Verify simulation behaves as expected
3. **Presentation** - Compelling visualization for stakeholders
4. **Debugging** - Identify bottlenecks and issues
5. **Comparison** - Easily compare different dispatch strategies
6. **Education** - Teaching tool for understanding EMS systems

## Technical Notes

- Use `requestAnimationFrame` for smooth 60fps animation
- Implement time compression (168-hour simulation → 3-minute playback)
- Cache position calculations for performance
- Use Web Workers for heavy computation if needed
- Implement virtualization for large number of events (1000+)

---

**Status**: ✅ **IMPLEMENTATION COMPLETE** - All core components built and integrated
**Next**: Test with real simulation data, then optimize and add polish

## Components Implemented

### Core Files Created:
1. `web/frontend/src/hooks/useSimulationPlayer.ts` - Animation engine (300+ lines)
2. `web/frontend/src/components/PlaybackControls.tsx` + CSS - Playback UI
3. `web/frontend/src/components/MetricsDashboard.tsx` + CSS - Statistics & charts
4. `web/frontend/src/components/AnimatedAmbulance.tsx` + CSS - Moving ambulance markers
5. `web/frontend/src/components/SimulationViewer.tsx` + CSS - Main container
6. Updated `web/frontend/src/App.tsx` - Integrated simulation mode toggle

### Features Delivered:
- ✅ Real-time simulation playback with smooth animations
- ✅ Play/pause/reset/speed controls (0.5x to 20x speed)
- ✅ Timeline scrubber for seeking to any simulation time
- ✅ Live metrics dashboard with 4 key statistics
- ✅ Time series charts for wait times and transport times
- ✅ Color-coded ambulance markers by status
- ✅ Hospital markers on map with info windows
- ✅ Responsive design for mobile and desktop
- ✅ Gradient UI with smooth transitions
- ✅ Zero TypeScript errors

### Ready to Test:
1. Start backend: `cd web/backend && poetry run uvicorn api:app --reload`
2. Run a simulation to generate results
3. Start frontend: `cd web/frontend && npm run dev`
4. Click "Load Simulation" button in the UI

## Air Ambulance Altitude Visualization

### Implementation (December 2024)

Air ambulances now display realistic altitude changes during flight with visual indicators.

#### Components Added:
- `useSmoothedAltitude.ts` - Hook for smooth altitude animation
- `AltitudeLabel` in `AnimatedAmbulance.tsx` - Shows altitude at all times when airborne

#### Flight Phases:
| Phase | Description | Altitude Label |
|-------|-------------|----------------|
| ground | On ground (idle, at_scene, at_hospital) | Hidden |
| climb | Climbing after takeoff | ↑ 750 ft |
| cruise | Level flight at altitude | 1.5K ft (no arrow) |
| descent | Descending for landing | ↓ 500 ft |
| hover | Helicopter hovering (future) | Shows altitude |

#### Aircraft Types:
| Type | Cruise Altitude | Climb/Descent Duration |
|------|-----------------|------------------------|
| Helicopter (`air`) | 1,500 ft AGL | 10% of flight each |
| Fixed-Wing (`air_fixed_wing`) | 8,000 ft AGL | 15% of flight each |

#### Visual Effects:
- Altitude label always visible when airborne (hidden only on ground)
- Directional arrows (↑/↓) shown during climb/descent phases only
- Altitude shown in K notation for 1000+ feet (e.g., "1.5K ft", "8.0K ft")
- Compact label positioned close to aircraft icon
- Scale effect: aircraft appears 10% larger when airborne
- Enhanced shadow effect when airborne

#### State Fields Added to `AmbulanceState`:
```typescript
altitude_agl_feet?: number;   // Current altitude in feet AGL
flight_phase?: FlightPhase;   // "ground" | "climb" | "cruise" | "descent" | "hover"
is_airborne?: boolean;        // True when aircraft is flying
```

#### Tests:
- `web/frontend/src/hooks/useSmoothedAltitude.test.ts` - 9 tests
- `web/frontend/src/hooks/useSimulationPlayer.test.ts` - "Air ambulance altitude" section (8 tests)
- `web/frontend/src/components/AnimatedAmbulance.test.tsx` - "Altitude Label" section (7 tests)

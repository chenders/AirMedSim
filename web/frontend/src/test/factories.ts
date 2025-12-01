/**
 * Shared test factories for creating consistent test data
 * Import these factories in test files instead of defining local helpers
 */

import type {
  Position,
  AmbulanceState,
  TransferState,
  SimulationEvent,
  SimulationResults,
  Ambulance,
} from "../types";

// ============================================================================
// Position / Coordinate Factories
// ============================================================================

/** Default Montana-area coordinates for testing */
export const TEST_POSITIONS = {
  base: { lat: 46.6, lng: -111.6 },
  origin: { lat: 46.4, lng: -111.4 },
  destination: { lat: 46.8, lng: -111.8 },
  eastHospital: { lat: 46.8, lng: -110.5 },
  westBase: { lat: 46.6, lng: -112.0 },
} as const;

/**
 * Create a Position object
 */
export function createPosition(
  lat: number = TEST_POSITIONS.base.lat,
  lng: number = TEST_POSITIONS.base.lng,
): Position {
  return { lat, lng };
}

// ============================================================================
// Route Geometry Factories
// ============================================================================

/** GeoJSON LineString type for route geometry */
export interface RouteGeometry {
  type: "LineString";
  coordinates: [number, number][]; // [lng, lat] pairs (GeoJSON standard)
}

/**
 * Create route geometry that simulates road curves
 */
export function createRouteGeometry(
  start: Position,
  end: Position,
  waypoints: number = 5,
): RouteGeometry {
  const coords: [number, number][] = [];
  for (let i = 0; i <= waypoints; i++) {
    const t = i / waypoints;
    // Add lateral offset to simulate road curves
    const curveFactor = Math.sin(t * Math.PI) * 0.05;
    const lat = start.lat + (end.lat - start.lat) * t + curveFactor;
    const lng = start.lng + (end.lng - start.lng) * t + curveFactor;
    coords.push([lng, lat]); // GeoJSON is [lng, lat]
  }
  return { type: "LineString", coordinates: coords };
}

// ============================================================================
// Ambulance Factories
// ============================================================================

/**
 * Create an Ambulance configuration object (for useSimulationPlayer)
 */
export function createAmbulanceConfig(
  id: string = "AMB001",
  baseLat: number = TEST_POSITIONS.base.lat,
  baseLon: number = TEST_POSITIONS.base.lng,
  transportMode: string = "GROUND_ALS",
  overrides: Partial<Ambulance> = {},
): Ambulance {
  return {
    id,
    base_lat: baseLat,
    base_lon: baseLon,
    transport_mode: transportMode,
    speed_mph: 60,
    ...overrides,
  };
}

/**
 * Create an AmbulanceState object (for component rendering)
 */
export function createAmbulanceState(
  overrides: Partial<AmbulanceState> = {},
): AmbulanceState {
  return {
    id: "AMB-001",
    status: "idle",
    position: { lat: TEST_POSITIONS.base.lat, lng: TEST_POSITIONS.base.lng },
    progress: 0,
    path: [],
    vehicle_type: "ground_als",
    operator: "Test Operator",
    service_type: "dedicated",
    ...overrides,
  };
}

// ============================================================================
// Transfer Factories
// ============================================================================

/**
 * Create a TransferState object (for TransferCard rendering)
 */
export function createTransferState(
  overrides: Partial<TransferState> = {},
): TransferState {
  return {
    transferId: "transfer-123456",
    stage: "requested",
    isActive: true,
    isCompleted: false,
    ...overrides,
  };
}

// ============================================================================
// Simulation Event Factories
// ============================================================================

/**
 * Create a transfer_requested event
 */
export function createTransferRequestEvent(
  transferId: string,
  timestamp: number,
  overrides: Partial<SimulationEvent> = {},
): SimulationEvent {
  return {
    event_type: "transfer_requested",
    timestamp,
    transfer_id: transferId,
    origin_hospital: "Origin Hospital",
    priority: "URGENT",
    condition: "sepsis",
    ...overrides,
  };
}

/**
 * Create an ambulance_dispatched event
 */
export function createDispatchEvent(
  transferId: string,
  timestamp: number,
  ambulanceId: string = "AMB-001",
  overrides: Partial<SimulationEvent> = {},
): SimulationEvent {
  return {
    event_type: "ambulance_dispatched",
    timestamp,
    transfer_id: transferId,
    ambulance_id: ambulanceId,
    destination_hospital: "Destination Hospital",
    ...overrides,
  };
}

/**
 * Create a transfer_completed event
 */
export function createCompletedEvent(
  transferId: string,
  timestamp: number,
  waitTime: number = 0.5,
  totalTime: number = 2.0,
  overrides: Partial<SimulationEvent> = {},
): SimulationEvent {
  return {
    event_type: "transfer_completed",
    timestamp,
    transfer_id: transferId,
    wait_time: waitTime,
    total_time: totalTime,
    ...overrides,
  };
}

/**
 * Create ambulance_arrived_at_scene event
 */
export function createArrivedAtSceneEvent(
  transferId: string,
  timestamp: number,
  ambulanceId: string = "AMB001",
): SimulationEvent {
  return {
    event_type: "ambulance_arrived_at_scene",
    timestamp,
    transfer_id: transferId,
    ambulance_id: ambulanceId,
  };
}

/**
 * Create ambulance_departed_scene event
 */
export function createDepartedSceneEvent(
  transferId: string,
  timestamp: number,
  ambulanceId: string = "AMB001",
  routeGeometry?: RouteGeometry,
): SimulationEvent {
  return {
    event_type: "ambulance_departed_scene",
    timestamp,
    transfer_id: transferId,
    ambulance_id: ambulanceId,
    ...(routeGeometry && { route_geometry: routeGeometry }),
  };
}

/**
 * Create ambulance_arrived_at_hospital event
 */
export function createArrivedAtHospitalEvent(
  transferId: string,
  timestamp: number,
  ambulanceId: string = "AMB001",
  destination?: Position,
): SimulationEvent {
  return {
    event_type: "ambulance_arrived_at_hospital",
    timestamp,
    transfer_id: transferId,
    ambulance_id: ambulanceId,
    ...(destination && {
      destination_lat: destination.lat,
      destination_lng: destination.lng,
    }),
    travel_time_to_hospital: 13,
  };
}

/**
 * Create ambulance_returning event
 */
export function createReturningEvent(
  transferId: string,
  timestamp: number,
  ambulanceId: string = "AMB001",
  origin?: Position,
  destination?: Position,
  routeGeometry?: RouteGeometry,
): SimulationEvent {
  return {
    event_type: "ambulance_returning",
    timestamp,
    transfer_id: transferId,
    ambulance_id: ambulanceId,
    ...(origin && { origin_lat: origin.lat, origin_lng: origin.lng }),
    ...(destination && {
      destination_lat: destination.lat,
      destination_lng: destination.lng,
    }),
    estimated_travel_time: 15,
    ...(routeGeometry && { route_geometry: routeGeometry }),
  };
}

/**
 * Create ambulance_returned event
 */
export function createReturnedEvent(
  transferId: string,
  timestamp: number,
  ambulanceId: string = "AMB001",
  baseLoc?: Position,
): SimulationEvent {
  return {
    event_type: "ambulance_returned",
    timestamp,
    transfer_id: transferId,
    ambulance_id: ambulanceId,
    ...(baseLoc && { base_lat: baseLoc.lat, base_lng: baseLoc.lng }),
    return_travel_time: 15,
  };
}

// ============================================================================
// Full Transfer Event Sequences
// ============================================================================

/**
 * Create a complete transfer lifecycle event sequence WITH route geometry
 */
export function createTransferEventsWithRoutes(
  transferId: string,
  ambulanceId: string,
  baseTime: number,
  origin: Position = TEST_POSITIONS.origin,
  destination: Position = TEST_POSITIONS.destination,
  baseLoc: Position = TEST_POSITIONS.base,
): SimulationEvent[] {
  const routeToScene = createRouteGeometry(baseLoc, origin, 5);
  const routeToHospital = createRouteGeometry(origin, destination, 5);
  const routeToBase = createRouteGeometry(destination, baseLoc, 5);

  return [
    {
      event_type: "ambulance_dispatched",
      timestamp: baseTime,
      transfer_id: transferId,
      ambulance_id: ambulanceId,
      origin_lat: origin.lat,
      origin_lng: origin.lng,
      destination_lat: destination.lat,
      destination_lng: destination.lng,
      route_geometry: routeToScene,
    },
    createArrivedAtSceneEvent(transferId, baseTime + 10, ambulanceId),
    {
      event_type: "patient_loaded",
      timestamp: baseTime + 12,
      transfer_id: transferId,
      ambulance_id: ambulanceId,
    },
    createDepartedSceneEvent(
      transferId,
      baseTime + 12,
      ambulanceId,
      routeToHospital,
    ),
    createArrivedAtHospitalEvent(
      transferId,
      baseTime + 25,
      ambulanceId,
      destination,
    ),
    createCompletedEvent(transferId, baseTime + 30, 10, 30),
    createReturningEvent(
      transferId,
      baseTime + 32,
      ambulanceId,
      destination,
      baseLoc,
      routeToBase,
    ),
    createReturnedEvent(transferId, baseTime + 47, ambulanceId, baseLoc),
  ];
}

/**
 * Create a complete transfer lifecycle event sequence WITHOUT route geometry
 */
export function createTransferEventsWithoutRoutes(
  transferId: string,
  ambulanceId: string,
  baseTime: number,
  origin: Position = TEST_POSITIONS.origin,
  destination: Position = TEST_POSITIONS.destination,
  baseLoc: Position = TEST_POSITIONS.base,
): SimulationEvent[] {
  return [
    {
      event_type: "ambulance_dispatched",
      timestamp: baseTime,
      transfer_id: transferId,
      ambulance_id: ambulanceId,
      origin_lat: origin.lat,
      origin_lng: origin.lng,
      destination_lat: destination.lat,
      destination_lng: destination.lng,
    },
    createArrivedAtSceneEvent(transferId, baseTime + 10, ambulanceId),
    {
      event_type: "patient_loaded",
      timestamp: baseTime + 12,
      transfer_id: transferId,
      ambulance_id: ambulanceId,
    },
    createDepartedSceneEvent(transferId, baseTime + 12, ambulanceId),
    createArrivedAtHospitalEvent(
      transferId,
      baseTime + 25,
      ambulanceId,
      destination,
    ),
    createCompletedEvent(transferId, baseTime + 30, 10, 30),
    createReturningEvent(
      transferId,
      baseTime + 32,
      ambulanceId,
      destination,
      baseLoc,
    ),
    createReturnedEvent(transferId, baseTime + 47, ambulanceId, baseLoc),
  ];
}

// ============================================================================
// Simulation Results Factories
// ============================================================================

/**
 * Create SimulationResults object with events
 */
export function createSimulationResults(
  events: SimulationEvent[],
  overrides: Partial<SimulationResults["summary"]> = {},
): SimulationResults {
  return {
    events,
    summary: {
      total_requests: 1,
      completed: 1,
      avg_wait_time: 10,
      avg_transport_time: 20,
      ...overrides,
    },
  };
}

/**
 * TypeScript type definitions for AirMedSim web visualization
 */

export interface Hospital {
  id: string;
  name: string;
  latitude: number;
  longitude: number;
  city?: string;
  type: string;
  total_beds: number;
  has_emergency: boolean;
  rating?: number | null;
}

export interface SimulationEvent {
  timestamp: number;
  event_type:
    | "patient_arrival"
    | "transfer_requested"
    | "ambulance_dispatched"
    | "ambulance_arrived_at_scene"
    | "patient_loaded"
    | "ambulance_departed_scene"
    | "ambulance_arrived_at_hospital"
    | "transfer_completed"
    | "ambulance_returned"
    | "admission_refused";
  transfer_id?: string;
  patient_id?: string;
  ambulance_id?: string;
  origin?: string;
  destination?: string;
  origin_hospital?: string;
  destination_hospital?: string;
  origin_lat?: number;
  origin_lng?: number;
  destination_lat?: number;
  destination_lng?: number;
  route_geometry?: string | { coordinates: [number, number][] }; // Polyline string or decoded coordinates
  priority?: string;
  condition?: string;
  wait_time?: number;
  transport_distance_km?: number;
  total_time?: number;
}

export interface SimulationResults {
  summary: {
    total_requests: number;
    completed: number;
    avg_wait_time: number;
    avg_transport_time: number;
  };
  events: SimulationEvent[];
  transfers?: Array<{
    id: string;
    patient_priority: string;
    requested_time: number;
    completion_time?: number;
    total_time?: number;
    state: string;
  }>;
}

export interface Ambulance {
  id: string;
  transport_mode: string;
  base_lat: number;
  base_lon: number;
  speed_mph: number;
  current_lat?: number;
  current_lon?: number;
}

export interface SimulationConfig {
  simulation: {
    duration_hours: number;
    warm_up_hours: number;
    replications: number;
    random_seed: number;
  };
  hospitals: Array<{
    id: string;
    name: string;
    lat: number;
    lon: number;
    total_beds: number;
    available_beds: number;
    type: string;
  }>;
  ambulances: Ambulance[];
  transfer_origins: Array<{
    id: string;
    name: string;
    lat: number;
    lon: number;
    arrival_rate: number;
  }>;
}

// Animation-specific types
export interface Position {
  lat: number;
  lng: number;
}

export interface AmbulanceState {
  id: string;
  position: Position;
  status:
    | "idle"
    | "dispatched"
    | "en_route_to_scene"
    | "at_scene"
    | "en_route_to_hospital"
    | "at_hospital"
    | "returning";
  vehicle_type?: "ground_bls" | "ground_als" | "ground_cct" | "air";
  currentTransferId?: string;
  path?: Position[];
  progress: number; // 0-1 for current segment
}

export interface AnimationState {
  isPlaying: boolean;
  currentTime: number; // simulation time in hours
  speed: number; // playback speed multiplier (1x, 2x, 5x, etc)
  ambulances: Map<string, AmbulanceState>;
}

export interface TimeSeriesDataPoint {
  time: number;
  value: number;
}

export interface SimulationMetrics {
  activeTransfers: number;
  completedTransfers: number;
  averageWaitTime: number;
  averageTransportTime: number;
  waitTimeSeries: TimeSeriesDataPoint[];
  transportTimeSeries: TimeSeriesDataPoint[];
  hospitalUtilization: Map<string, number>;
}

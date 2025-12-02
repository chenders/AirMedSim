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

export type ServiceType = "dedicated" | "dual_use";

/**
 * Flight phases for air ambulances
 */
export type FlightPhase = "ground" | "climb" | "cruise" | "descent" | "hover";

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
    | "ambulance_returning"
    | "ambulance_returned"
    | "admission_refused"
    // Aircraft flight phase events
    | "aircraft_startup"
    | "aircraft_takeoff"
    | "aircraft_landing"
    | "aircraft_shutdown";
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
  transport_time?: number; // Just the transport portion (scene to hospital)
  transport_distance_km?: number;
  total_time?: number; // Complete transfer duration (wait + scene + transport + handoff)
  // Fields for ambulance_arrived_at_hospital event
  travel_time_to_hospital?: number;
  // Fields for ambulance_returning event
  estimated_travel_time?: number;
  // Fields for ambulance_returned event
  base_lat?: number;
  base_lng?: number;
  return_travel_time?: number;
  // Ambulance type fields (from ambulance_dispatched event)
  transport_mode?: string;
  service_type?: ServiceType;
  operator?: string;
  // Aircraft flight phase fields (from aircraft_* events)
  altitude_agl_feet?: number;
  target_altitude_agl_feet?: number;
  flight_phase?: FlightPhase;
  location_lat?: number;
  location_lng?: number;
  is_hot_start?: boolean;
}

export interface SimulationResults {
  run_id?: number;
  config_name?: string;
  dispatch_strategy?: string;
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

/**
 * Complete simulation data for shareable URLs
 */
export interface SavedSimulation {
  run_id: number;
  config_name: string;
  dispatch_strategy: string;
  created_at: string;
  summary: SimulationResults["summary"];
  events: SimulationEvent[];
  transfers: SimulationResults["transfers"];
  config: SimulationConfig;
}

export interface Ambulance {
  id: string;
  transport_mode: string;
  base_lat: number;
  base_lon: number;
  speed_mph: number;
  current_lat?: number;
  current_lon?: number;
  // New fields for realistic EMS modeling
  service_type?: ServiceType;
  availability_factor?: number;
  operator?: string;
  max_range_miles?: number;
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
  vehicle_type?:
    | "ground_bls"
    | "ground_als"
    | "ground_cct"
    | "air"
    | "air_fixed_wing";
  currentTransferId?: string;
  path?: Position[];
  progress: number; // 0-1 for current segment
  // New fields for ambulance type visualization
  service_type?: ServiceType;
  operator?: string;
  // Air ambulance altitude tracking (AGL = Above Ground Level)
  altitude_agl_feet?: number; // Current altitude in feet AGL
  flight_phase?: FlightPhase; // Current flight phase
  is_airborne?: boolean; // True when aircraft is off the ground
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

// =============================================================================
// Transfer Panel Types (for transfer-centric event display)
// =============================================================================

/**
 * Transfer lifecycle stages for progress tracking
 */
export type TransferStage =
  | "requested"
  | "dispatched"
  | "en_route_to_scene"
  | "at_scene"
  | "en_route_to_hospital"
  | "at_hospital"
  | "completed";

/**
 * Aircraft telemetry data for air ambulances
 */
export interface AircraftTelemetry {
  altitude_agl_feet: number;
  flight_phase: FlightPhase;
  ground_speed_knots: number;
  eta_minutes: number;
  is_airborne: boolean;
  vehicle_type: "air" | "air_fixed_wing";
}

/**
 * Aggregated transfer state derived from simulation events
 */
export interface TransferState {
  transferId: string;
  stage: TransferStage;
  priority?: string;
  condition?: string;
  originHospital?: string;
  destinationHospital?: string;
  ambulanceId?: string;

  // Timing info (all in hours)
  requestedTime?: number;
  dispatchedTime?: number;
  arrivedAtSceneTime?: number;
  departedSceneTime?: number;
  arrivedAtHospitalTime?: number;
  completedTime?: number;

  // Computed timing
  waitTime?: number; // Time from request to dispatch
  totalTime?: number; // Total transfer duration

  // Status flags
  isActive: boolean;
  isCompleted: boolean;

  // Aircraft telemetry (for air ambulances only)
  aircraftTelemetry?: AircraftTelemetry;
}

// =============================================================================
// Analytics & Cost Analysis Types
// =============================================================================

export interface CostParameters {
  ambulance_per_mile_ground: number;
  ambulance_per_mile_air: number;
  ambulance_per_hour_ground: number;
  ambulance_per_hour_air: number;
  dispatcher_hourly_rate: number;
  paramedic_hourly_rate: number;
  emt_hourly_rate: number;
  cost_per_refused_transfer: number;
  cost_per_hour_delay: number;
  cost_per_adverse_event: number;
  value_per_successful_transfer: number;
  value_per_hour_saved: number;
  annual_cost_per_ambulance_ground: number;
  annual_cost_per_ambulance_air: number;
}

export interface CostBreakdown {
  policy_id: string;
  policy_name: string;
  costs: {
    ambulance_transport: number;
    ambulance_time: number;
    staff: number;
    refused_transfers: number;
    delays: number;
    adverse_events: number;
    total: number;
  };
  benefits: {
    successful_transfers: number;
    time_saved: number;
    total: number;
  };
  summary: {
    net_benefit: number;
    benefit_cost_ratio: number;
    roi_percent: number;
  };
}

export interface CostAnalysisResult {
  run_id: number;
  config_name: string;
  dispatch_strategy: string;
  cost_analysis: CostBreakdown;
  metrics_used: {
    total_transfers: number;
    completed_transfers: number;
    mean_wait_time: number;
    mean_transport_time: number;
    mean_total_time: number;
  };
}

export interface PolicyComparison {
  baseline_policy: string;
  alternative_policy: string;
  incremental_analysis: {
    incremental_cost: number;
    incremental_benefit: number;
    incremental_net_benefit: number;
    cost_effectiveness_ratio: number;
  };
  baseline_costs: CostBreakdown;
  alternative_costs: CostBreakdown;
}

export interface AnalyticsKPIs {
  run_id: number;
  config_name: string;
  dispatch_strategy: string;
  counts: {
    total_requests: number;
    completed: number;
    refused: number;
    completion_rate: number;
  };
  priority_breakdown: {
    critical: number;
    urgent: number;
    stable: number;
  };
  timing: {
    avg_wait_time_hours: number;
    avg_transport_time_hours: number;
    median_wait_time_hours: number;
    median_transport_time_hours: number;
    p95_wait_time_hours: number;
    p95_transport_time_hours: number;
    p95_total_time_hours: number;
  };
  costs: {
    total_costs: number;
    total_benefits: number;
    net_benefit: number;
    roi_percent: number;
    cost_per_transfer: number;
  };
}

export interface AnalyticsSummaryRun {
  run_id: number;
  config_name: string;
  dispatch_strategy: string;
  created_at: string;
  total_requests: number;
  completed: number;
  completion_rate: number;
  avg_wait_time_hours: number;
  avg_transport_time_hours: number;
}

// =============================================================================
// What-If Scenario Analysis Types
// =============================================================================

export type DispatchStrategy =
  | "closest_available"
  | "priority_weighted"
  | "load_balancing";

export interface ScenarioConfig {
  id?: number;
  name: string;
  description?: string;
  is_active?: boolean;
  simulation: {
    duration_hours: number;
    warm_up_hours: number;
    replications: number;
    random_seed: number;
  };
  demand: {
    arrival_rate_per_hour: number;
    priority_distribution: {
      critical: number;
      urgent: number;
      stable: number;
    };
    condition_distribution?: {
      cardiac: number;
      trauma: number;
      stroke: number;
      respiratory: number;
      other: number;
    };
  };
  infrastructure: {
    hospitals: Array<{
      id: string;
      name: string;
      lat: number;
      lon: number;
      total_beds: number;
      available_beds: number;
      type: string;
      trauma_level?: string;
    }>;
    ambulances: Array<{
      id: string;
      transport_mode: "ground_bls" | "ground_als" | "ground_cct" | "air";
      base_lat: number;
      base_lon: number;
      speed_mph: number;
      range_miles?: number;
    }>;
    transfer_origins: Array<{
      id: string;
      name: string;
      lat: number;
      lon: number;
      arrival_rate: number;
    }>;
  };
  dispatch_strategy?: DispatchStrategy;
  created_at?: string;
  updated_at?: string;
}

export interface ScenarioListItem {
  id: number;
  name: string;
  description: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface ScenarioComparisonResult {
  scenarios: Array<{
    config_name: string;
    dispatch_strategy: string;
    run_id: number;
    kpis: AnalyticsKPIs;
  }>;
  summary: {
    best_completion_rate: { config_name: string; value: number };
    best_wait_time: { config_name: string; value: number };
    best_net_benefit: { config_name: string; value: number };
  };
}

export interface ScenarioRunRequest {
  config_name: string;
  dispatch_strategy: DispatchStrategy;
  save_to_db?: boolean;
}

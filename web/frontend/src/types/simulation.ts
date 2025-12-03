/**
 * Simulation configuration and results type definitions
 */

import type { ServiceType, FlightPhase, Ambulance } from "./ambulance";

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
  route_geometry?: string | { coordinates: [number, number][] };
  priority?: string;
  condition?: string;
  wait_time?: number;
  transport_time?: number;
  transport_distance_km?: number;
  total_time?: number;
  travel_time_to_hospital?: number;
  estimated_travel_time?: number;
  base_lat?: number;
  base_lng?: number;
  return_travel_time?: number;
  transport_mode?: string;
  service_type?: ServiceType;
  operator?: string;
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

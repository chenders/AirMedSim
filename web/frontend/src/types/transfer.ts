/**
 * Transfer panel and lifecycle type definitions
 */

import type { FlightPhase } from "./ambulance";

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
  requestedTime?: number;
  dispatchedTime?: number;
  arrivedAtSceneTime?: number;
  departedSceneTime?: number;
  arrivedAtHospitalTime?: number;
  completedTime?: number;
  waitTime?: number;
  totalTime?: number;
  isActive: boolean;
  isCompleted: boolean;
  aircraftTelemetry?: AircraftTelemetry;
}

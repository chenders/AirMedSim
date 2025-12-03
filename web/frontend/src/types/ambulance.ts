/**
 * Ambulance and vehicle-related type definitions
 */

export type ServiceType = "dedicated" | "dual_use";

/**
 * Flight phases for air ambulances
 */
export type FlightPhase = "ground" | "climb" | "cruise" | "descent" | "hover";

export interface Ambulance {
  id: string;
  transport_mode: string;
  base_lat: number;
  base_lon: number;
  speed_mph: number;
  current_lat?: number;
  current_lon?: number;
  service_type?: ServiceType;
  availability_factor?: number;
  operator?: string;
  max_range_miles?: number;
}

export type VehicleType =
  | "ground_bls"
  | "ground_als"
  | "ground_cct"
  | "air"
  | "air_fixed_wing";

export type AmbulanceStatus =
  | "idle"
  | "dispatched"
  | "en_route_to_scene"
  | "at_scene"
  | "en_route_to_hospital"
  | "at_hospital"
  | "returning";

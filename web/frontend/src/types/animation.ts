/**
 * Animation and playback state type definitions
 */

import type {
  ServiceType,
  FlightPhase,
  VehicleType,
  AmbulanceStatus,
} from "./ambulance";

export interface Position {
  lat: number;
  lng: number;
}

export interface AmbulanceState {
  id: string;
  position: Position;
  status: AmbulanceStatus;
  vehicle_type?: VehicleType;
  currentTransferId?: string;
  path?: Position[];
  progress: number;
  service_type?: ServiceType;
  operator?: string;
  altitude_agl_feet?: number;
  flight_phase?: FlightPhase;
  is_airborne?: boolean;
}

export interface AnimationState {
  isPlaying: boolean;
  currentTime: number;
  speed: number;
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

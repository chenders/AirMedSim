/**
 * What-if scenario analysis type definitions
 */

import type { AnalyticsKPIs } from "./analytics";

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

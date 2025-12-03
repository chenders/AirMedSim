/**
 * Analytics and cost analysis type definitions
 */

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

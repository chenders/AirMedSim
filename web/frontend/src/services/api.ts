/**
 * API client for AirMedSim backend
 */

import axios from "axios";
import type {
  Hospital,
  SimulationResults,
  SimulationConfig,
  SavedSimulation,
  CostParameters,
  CostAnalysisResult,
  PolicyComparison,
  AnalyticsKPIs,
  AnalyticsSummaryRun,
  ScenarioConfig,
  ScenarioListItem,
  DispatchStrategy,
} from "../types";

import { computeApiBaseUrl } from "./apiUrl";
import { isNewRelicAvailable, trackApiError } from "./newrelic-browser";

// Dynamically determine API base URL based on current location
const getApiBaseUrl = () => {
  return computeApiBaseUrl(
    window.location.hostname,
    window.location.protocol,
    window.location.port,
    import.meta.env.VITE_API_URL,
  );
};

const API_BASE_URL = getApiBaseUrl();

/**
 * Generate a unique request ID for tracing.
 * Uses crypto.randomUUID() if available, falls back to a timestamp-based ID
 * for older browsers or non-HTTPS contexts.
 */
function generateRequestId(): string {
  if (
    typeof crypto !== "undefined" &&
    typeof crypto.randomUUID === "function"
  ) {
    return crypto.randomUUID();
  }
  // Fallback for older browsers or non-HTTPS contexts
  return `${Date.now()}-${Math.random().toString(36).substring(2, 11)}`;
}

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
  },
  timeout: 90000, // 90 seconds - enough for 30s simulation + overhead, fails before test timeout
});

// Add request interceptor to generate unique request IDs
api.interceptors.request.use(
  (config) => {
    // Generate a unique request ID for tracing
    config.headers["X-Request-ID"] = generateRequestId();
    return config;
  },
  (error) => Promise.reject(error),
);

// Add response interceptor for New Relic error tracking
api.interceptors.response.use(
  (response) => response,
  (error) => {
    // Report API errors to New Relic
    if (isNewRelicAvailable()) {
      trackApiError(
        error instanceof Error ? error : new Error(String(error)),
        error.config?.url,
        error.config?.method,
        error.response?.status,
      );
    }
    return Promise.reject(error);
  },
);

export const apiClient = {
  /**
   * Get list of Montana hospitals
   */
  async getHospitals(): Promise<Hospital[]> {
    const response = await api.get("/api/hospitals");
    return response.data.hospitals;
  },

  /**
   * Get simulation configuration
   */
  async getConfig(
    configName: string = "montana_simulation",
  ): Promise<SimulationConfig> {
    const response = await api.get(`/api/config?config_name=${configName}`);
    return response.data;
  },

  /**
   * Get simulation results from file
   */
  async getResults(filename: string): Promise<SimulationResults> {
    const response = await api.get(`/api/results/${filename}`);
    return response.data;
  },

  /**
   * Get complete simulation data by run ID (for shareable URLs)
   */
  async getSimulation(runId: number): Promise<SavedSimulation> {
    const response = await api.get(`/api/simulation/${runId}`);
    return response.data;
  },

  /**
   * Run a new simulation
   */
  async runSimulation(
    configName: string = "montana_simulation",
    dispatchStrategy: string = "closest_available",
  ): Promise<SimulationResults> {
    const response = await api.post("/api/simulation/run", null, {
      params: {
        config_name: configName,
        dispatch_strategy: dispatchStrategy,
      },
    });
    return response.data;
  },

  // ==========================================================================
  // Analytics & Cost Analysis APIs
  // ==========================================================================

  /**
   * Get cost parameters for economic analysis
   */
  async getCostParameters(): Promise<CostParameters> {
    const response = await api.get("/api/costs/parameters");
    return response.data.parameters;
  },

  /**
   * Analyze costs for a specific simulation run
   */
  async analyzeCosts(
    runId: number,
    customParams?: Partial<CostParameters>,
  ): Promise<CostAnalysisResult> {
    const response = await api.post(
      `/api/costs/analyze/${runId}`,
      customParams || null,
    );
    return response.data;
  },

  /**
   * Compare costs between two simulation runs
   */
  async compareCosts(
    baselineRunId: number,
    alternativeRunId: number,
  ): Promise<{ comparison: PolicyComparison }> {
    const response = await api.post("/api/costs/compare", null, {
      params: {
        run_id_baseline: baselineRunId,
        run_id_alternative: alternativeRunId,
      },
    });
    return response.data;
  },

  /**
   * Get comprehensive KPIs for a simulation run
   */
  async getAnalyticsKPIs(runId: number): Promise<AnalyticsKPIs> {
    const response = await api.get(`/api/analytics/kpis/${runId}`);
    return response.data;
  },

  /**
   * Get summary analytics across recent runs
   */
  async getAnalyticsSummary(
    limit: number = 10,
  ): Promise<{ runs: AnalyticsSummaryRun[]; count: number }> {
    const response = await api.get("/api/analytics/summary", {
      params: { limit },
    });
    return response.data;
  },

  /**
   * Export analytics data
   */
  async exportAnalytics(
    runId: number,
    format: "json" | "csv" = "json",
  ): Promise<{ format: string; data: string | object; filename: string }> {
    const response = await api.get(`/api/analytics/export/${runId}`, {
      params: { format },
    });
    return response.data;
  },

  /**
   * List simulation results from database
   */
  async listResults(limit: number = 10): Promise<{
    results: Array<{
      id: number;
      config_name: string;
      dispatch_strategy: string;
      created_at: string;
    }>;
    count: number;
  }> {
    const response = await api.get("/api/results", {
      params: { limit },
    });
    return response.data;
  },

  // ==========================================================================
  // PDF Report Generation APIs
  // ==========================================================================

  /**
   * Download executive summary PDF report
   */
  async downloadExecutiveReport(runId: number): Promise<void> {
    const response = await api.get(`/api/reports/executive/${runId}`, {
      responseType: "blob",
    });
    downloadBlob(response.data, `executive_report_run_${runId}.pdf`);
  },

  /**
   * Download detailed analysis PDF report
   */
  async downloadDetailedReport(runId: number): Promise<void> {
    const response = await api.get(`/api/reports/detailed/${runId}`, {
      responseType: "blob",
    });
    downloadBlob(response.data, `detailed_report_run_${runId}.pdf`);
  },

  /**
   * Download comparison PDF report for multiple runs
   */
  async downloadComparisonReport(runIds: number[]): Promise<void> {
    const response = await api.post("/api/reports/comparison", runIds, {
      responseType: "blob",
    });
    const filename = `comparison_report_runs_${runIds.join("_")}.pdf`;
    downloadBlob(response.data, filename);
  },

  // ==========================================================================
  // Scenario/Config Management APIs
  // ==========================================================================

  /**
   * List all scenario configurations
   */
  async listScenarios(
    isActive: boolean = true,
  ): Promise<{ configs: ScenarioListItem[] }> {
    const response = await api.get("/api/configs", {
      params: { is_active: isActive },
    });
    return response.data;
  },

  /**
   * Get a specific scenario configuration by name
   */
  async getScenario(configName: string): Promise<ScenarioConfig> {
    const response = await api.get(`/api/configs/${configName}`);
    return response.data.config;
  },

  /**
   * Create a new scenario configuration
   */
  async createScenario(scenario: ScenarioConfig): Promise<{ id: number }> {
    const response = await api.post("/api/configs", scenario);
    return response.data;
  },

  /**
   * Update an existing scenario configuration
   */
  async updateScenario(
    configName: string,
    scenario: Partial<ScenarioConfig>,
  ): Promise<void> {
    await api.put(`/api/configs/${configName}`, scenario);
  },

  /**
   * Delete a scenario configuration (soft delete)
   */
  async deleteScenario(configName: string): Promise<void> {
    await api.delete(`/api/configs/${configName}`);
  },

  /**
   * Run a scenario with specific dispatch strategy
   */
  async runScenario(
    configName: string,
    dispatchStrategy: DispatchStrategy,
    saveToDb: boolean = true,
  ): Promise<SimulationResults & { run_id: number }> {
    const response = await api.post("/api/simulation/run", null, {
      params: {
        config_name: configName,
        dispatch_strategy: dispatchStrategy,
        save_to_db: saveToDb,
      },
    });
    return response.data;
  },

  /**
   * Run multiple scenarios for comparison
   */
  async runMultipleScenarios(
    scenarios: Array<{
      config_name: string;
      dispatch_strategy: DispatchStrategy;
    }>,
  ): Promise<
    Array<
      SimulationResults & {
        run_id: number;
        config_name: string;
        dispatch_strategy: string;
      }
    >
  > {
    const results = [];
    for (const scenario of scenarios) {
      const result = await api.post("/api/simulation/run", null, {
        params: {
          config_name: scenario.config_name,
          dispatch_strategy: scenario.dispatch_strategy,
          save_to_db: true,
        },
      });
      results.push({
        ...result.data,
        config_name: scenario.config_name,
        dispatch_strategy: scenario.dispatch_strategy,
      });
    }
    return results;
  },

  // ==========================================================================
  // FR24 Analytics APIs
  // ==========================================================================

  /**
   * Get fleet summary statistics
   */
  async getFR24FleetSummary(): Promise<{
    total_aircraft: number;
    with_fr24_data: number;
    coverage_pct: number;
    total_flights: number;
    total_discoveries: number;
    total_positions: number;
    pending_downloads: number;
  }> {
    const response = await api.get("/api/fr24/analytics/fleet-summary");
    return response.data;
  },

  /**
   * Get coverage statistics by operator
   */
  async getFR24CoverageByOperator(): Promise<
    Array<{
      operator: string;
      aircraft_count: number;
      with_data: number;
      coverage_pct: number;
      flights: number;
    }>
  > {
    const response = await api.get("/api/fr24/analytics/coverage-by-operator");
    return response.data.operators;
  },

  /**
   * Get coverage statistics by state
   */
  async getFR24CoverageByState(): Promise<
    Array<{
      state: string;
      aircraft_count: number;
      with_data: number;
      coverage_pct: number;
      flights: number;
    }>
  > {
    const response = await api.get("/api/fr24/analytics/coverage-by-state");
    return response.data.states;
  },

  /**
   * Get flight pattern statistics
   */
  async getFR24FlightPatterns(): Promise<{
    duration: {
      mean: number;
      median: number;
      std_dev: number;
      p10: number;
      p25: number;
      p75: number;
      p90: number;
      min: number;
      max: number;
      count: number;
      distribution: Array<{ bucket: string; count: number }>;
    };
    speed: {
      mean: number;
      median: number;
      p10: number;
      p90: number;
      max: number;
      count: number;
      distribution: Array<{ bucket: string; count: number }>;
    };
    altitude: {
      mean: number;
      median: number;
      p10: number;
      p90: number;
      max: number;
      count: number;
      distribution: Array<{ bucket: string; count: number }>;
    };
    hourly_distribution: Array<{
      hour: number;
      flights: number;
      percentage: number;
    }>;
    daily_distribution: Array<{
      day: number;
      day_name: string;
      flights: number;
      percentage: number;
    }>;
  }> {
    const response = await api.get("/api/fr24/analytics/flight-patterns");
    return response.data;
  },

  /**
   * Get simulation calibration parameters
   */
  async getFR24CalibrationParams(): Promise<{
    flight_duration: {
      distribution: string;
      mean_minutes: number;
      median_minutes: number;
      std_dev_minutes: number;
      min_minutes: number;
      max_minutes: number;
    };
    flight_speed: {
      cruise_speed_kts: number;
      min_speed_kts: number;
      max_speed_kts: number;
      takeoff_landing_speed_kts: number;
    };
    altitude: {
      cruise_altitude_ft: number;
      min_altitude_ft: number;
      max_altitude_ft: number;
      climb_rate_fpm: number;
      descent_rate_fpm: number;
    };
    operations: {
      peak_hours_utc: number[];
      off_peak_multiplier: number;
      weekend_multiplier: number;
    };
    utilization: {
      avg_flights_per_day: number;
      max_flights_per_day: number;
      sample_size: number;
      aircraft_count: number;
      date_range_days: number;
    };
  }> {
    const response = await api.get("/api/fr24/analytics/calibration-params");
    return response.data;
  },

  /**
   * Get monthly flight volume
   */
  async getFR24MonthlyVolume(): Promise<
    Array<{
      month: string;
      flights: number;
      tracks: number;
    }>
  > {
    const response = await api.get("/api/fr24/analytics/monthly-volume");
    return response.data.months;
  },

  /**
   * Get most active aircraft
   */
  async getFR24ActiveAircraft(
    limit: number = 10,
  ): Promise<
    Array<{
      n_number: string;
      operator: string;
      flights: number;
      positions: number;
    }>
  > {
    const response = await api.get("/api/fr24/analytics/active-aircraft", {
      params: { limit },
    });
    return response.data.aircraft;
  },
};

/**
 * Helper function to trigger file download from blob
 */
function downloadBlob(blob: Blob, filename: string): void {
  const url = window.URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  window.URL.revokeObjectURL(url);
}

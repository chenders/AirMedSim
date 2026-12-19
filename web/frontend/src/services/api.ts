/**
 * API client for AirMedSim backend
 */

import axios from "axios";
import type { Polygon, LineString } from "geojson";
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
  // ==========================================================================
  // Rural Healthcare APIs
  // ==========================================================================

  /**
   * Get rural hospitals filtered by type and state
   */
  async getRuralHospitals(params?: {
    type?: string;
    state?: string;
    has_emergency?: boolean;
  }): Promise<{
    total: number;
    hospitals: Array<{
      cms_id: string;
      name: string;
      address: string | null;
      city: string;
      state: string;
      zip_code: string | null;
      county: string | null;
      phone: string | null;
      type: string;
      ownership: string | null;
      has_emergency: boolean;
      rating: number | null;
      total_beds: number;
      trauma_level: string | null;
      latitude: number;
      longitude: number;
    }>;
  }> {
    const response = await api.get("/api/rural-healthcare/hospitals", {
      params,
    });
    return response.data;
  },

  /**
   * Get IHS (Indian Health Service) facilities
   */
  async getIHSFacilities(): Promise<{
    total_hospitals: number;
    total_health_centers: number;
    hospitals: Array<{
      cms_id: string;
      name: string;
      city: string;
      state: string;
      type: string;
      has_emergency: boolean;
      total_beds: number;
      latitude: number;
      longitude: number;
    }>;
    health_centers: Array<{
      cms_id: string;
      name: string;
      city: string;
      state: string;
      type: string;
      has_emergency: boolean;
      total_beds: number;
      latitude: number;
      longitude: number;
    }>;
  }> {
    const response = await api.get("/api/rural-healthcare/ihs-facilities");
    return response.data;
  },

  /**
   * Get hospitals that are NOT IHS and NOT Critical Access (rural)
   * Returns general/acute care hospitals, VA, psychiatric, children's, etc.
   */
  async getOtherHospitals(params?: {
    state?: string;
    has_emergency?: boolean;
  }): Promise<{
    total: number;
    hospitals: Array<{
      cms_id: string;
      name: string;
      address: string | null;
      city: string;
      state: string;
      zip_code: string | null;
      county: string | null;
      phone: string | null;
      type: string;
      ownership: string | null;
      has_emergency: boolean;
      rating: number | null;
      total_beds: number;
      trauma_level: string | null;
      latitude: number;
      longitude: number;
    }>;
  }> {
    const response = await api.get("/api/rural-healthcare/other-hospitals", {
      params,
    });
    return response.data;
  },

  /**
   * Get coverage gaps - areas far from any hospital
   */
  async getCoverageGaps(params: {
    state: string;
    radius_miles?: number;
    grid_size_miles?: number;
  }): Promise<{
    state: string;
    coverage_radius_miles: number;
    grid_size_miles: number;
    total_gaps: number;
    avg_distance_to_nearest_miles: number;
    max_distance_to_nearest_miles: number;
    gaps: Array<{
      latitude: number;
      longitude: number;
      nearest_hospital_id: string;
      nearest_hospital_name: string;
      distance_to_nearest_miles: number;
    }>;
  }> {
    const response = await api.get("/api/rural-healthcare/coverage-gaps", {
      params,
    });
    return response.data;
  },

  /**
   * Get coverage statistics
   */
  async getCoverageStats(state?: string): Promise<{
    total_hospitals: number;
    coverage_radius_miles: number;
    hospitals_by_trauma_level: {
      I: number;
      II: number;
      III: number;
    };
    with_emergency: number;
    avg_beds: number;
  }> {
    const response = await api.get("/api/rural-healthcare/coverage-stats", {
      params: { state },
    });
    return response.data;
  },

  /**
   * Get hospital type distribution
   */
  async getHospitalTypeDistribution(state?: string): Promise<{
    state: string;
    distribution: Array<{
      type: string;
      count: number;
      total_beds: number;
      avg_beds: number;
    }>;
  }> {
    const response = await api.get("/api/rural-healthcare/type-distribution", {
      params: { state },
    });
    return response.data;
  },

  /**
   * Get hospital ownership distribution
   */
  async getHospitalOwnershipDistribution(state?: string): Promise<{
    state: string;
    distribution: Array<{
      ownership: string;
      count: number;
      total_beds: number;
      avg_beds: number;
    }>;
  }> {
    const response = await api.get(
      "/api/rural-healthcare/ownership-distribution",
      { params: { state } },
    );
    return response.data;
  },

  /**
   * Get state-by-state summary
   */
  async getStateSummary(): Promise<{
    states: Array<{
      state: string;
      total_hospitals: number;
      total_beds: number;
      cah_count: number;
      ihs_count: number;
      with_emergency: number;
      avg_beds: number;
    }>;
  }> {
    const response = await api.get("/api/rural-healthcare/state-summary");
    return response.data;
  },

  /**
   * Get nearby hospitals
   */
  async getNearbyHospitals(params: {
    lat: number;
    lon: number;
    radius_miles?: number;
    type?: string;
  }): Promise<{
    center: { latitude: number; longitude: number };
    radius_miles: number;
    total: number;
    hospitals: Array<{
      cms_id: string;
      name: string;
      city: string;
      state: string;
      type: string;
      has_emergency: boolean;
      total_beds: number;
      latitude: number;
      longitude: number;
      distance_miles: number;
    }>;
  }> {
    const response = await api.get("/api/rural-healthcare/nearby", { params });
    return response.data;
  },

  // ==========================================================================
  // Air Ambulance Integration APIs
  // ==========================================================================

  /**
   * Get air ambulance bases with derived locations from flight data
   */
  async getAirAmbulanceBases(params?: {
    state?: string;
    operator?: string;
  }): Promise<{
    total_aircraft: number;
    aircraft_with_coordinates: number;
    total_bases: number;
    avg_range_nm: number;
    avg_cruise_speed_kts: number;
    bases: Array<{
      latitude: number;
      longitude: number;
      city: string | null;
      state: string | null;
      aircraft: string[];
      operators: string[];
      total_aircraft: number;
    }>;
    aircraft: Array<{
      n_number: string;
      aircraft_type: string | null;
      make: string | null;
      model: string | null;
      cruise_speed_kts: number | null;
      range_nm: number | null;
      city: string | null;
      state: string | null;
      operator: string | null;
      hospitals_served: string | null;
      camts_accredited: boolean;
      base_lat: number | null;
      base_lon: number | null;
      flight_count: number;
    }>;
  }> {
    const response = await api.get("/api/rural-healthcare/air-ambulance-bases", {
      params,
    });
    return response.data;
  },

  /**
   * Analyze which coverage gaps can be reached by air ambulance
   */
  async getAirCoverageAnalysis(params: {
    state: string;
    max_response_minutes?: number;
  }): Promise<{
    state: string;
    max_response_minutes: number;
    total_coverage_gaps: number;
    gaps_reachable_by_air: number;
    gaps_unreachable: number;
    coverage_improvement_pct: number;
    air_bases_in_range: number;
    gaps: Array<{
      latitude: number;
      longitude: number;
      nearest_hospital_id: string;
      nearest_hospital_name: string;
      distance_to_nearest_miles: number;
      air_reachable: boolean;
      nearest_air_base: {
        n_number: string;
        operator: string;
        distance_nm: number;
        response_time_min: number;
      } | null;
      air_response_time_min: number | null;
    }>;
    air_bases: Array<{
      n_number: string;
      cruise_speed_kts: number;
      range_nm: number | null;
      operator: string;
      latitude: number;
      longitude: number;
    }>;
  }> {
    const response = await api.get(
      "/api/rural-healthcare/air-coverage-analysis",
      { params },
    );
    return response.data;
  },

  /**
   * Get air ambulance fleet summary statistics
   */
  async getAirAmbulanceFleetSummary(): Promise<{
    summary: {
      total_aircraft: number;
      with_flight_data?: number;
      with_fr24_data?: number;
      unique_operators?: number;
      unique_states?: number;
      coverage_pct?: number;
      total_flights?: number;
      total_discoveries?: number;
      total_positions?: number;
      pending_downloads?: number;
    };
    by_operator?: Array<{
      operator: string;
      aircraft_count: number;
      with_data: number;
      coverage_pct: number;
      flights: number;
    }>;
    by_state?: Array<{
      state: string;
      aircraft_count: number;
      with_data: number;
      coverage_pct: number;
      flights: number;
    }>;
  }> {
    const response = await api.get(
      "/api/rural-healthcare/air-ambulance-fleet-summary",
    );
    return response.data;
  },

  /**
   * Get actual coverage data based on real flight positions
   * Returns coverage polygons, origin/destination points, and flight routes
   */
  async getAirAmbulanceActualCoverage(params?: {
    operator?: string;
    state?: string;
  }): Promise<{
    coverage_polygons: Array<{
      operator: string;
      position_count: number;
      polygon: Polygon;
    }>;
    locations_by_operator: Record<
      string,
      Array<{
        latitude: number;
        longitude: number;
        flight_count: number;
        is_origin: boolean;
        is_destination: boolean;
        location_type: "origin" | "destination" | "both";
      }>
    >;
    operator_summaries: Array<{
      operator: string;
      total_flights: number;
      aircraft_count: number;
      has_polygon: boolean;
      location_count: number;
    }>;
    flight_routes: Array<{
      flight_id: number;
      n_number: string;
      departure_time: string | null;
      route: LineString;
    }>;
    total_operators_with_coverage: number;
    total_routes: number;
    data_source: string;
  }> {
    const response = await api.get(
      "/api/rural-healthcare/air-ambulance-actual-coverage",
      { params },
    );
    return response.data;
  },

  // ==========================================================================
  // Healthcare Disparity APIs
  // ==========================================================================

  /**
   * Get disparity statistics, optionally filtered by category
   */
  async getDisparityStats(category?: string): Promise<{
    total: number;
    stats: Array<DisparityStat>;
    by_category: Record<string, DisparityStat[]>;
  }> {
    const response = await api.get("/api/rural-healthcare/disparities/stats", {
      params: category ? { category } : undefined,
    });
    return response.data;
  },

  /**
   * Get all source citations for disparity data
   */
  async getDisparitySources(): Promise<{
    total: number;
    sources: Array<DisparitySource>;
  }> {
    const response = await api.get("/api/rural-healthcare/disparities/sources");
    return response.data;
  },

  /**
   * Get funding comparison data for bar chart
   */
  async getFundingComparison(): Promise<{
    data: Array<{
      label: string;
      value: number;
      population_group: string;
      source: string;
      notes: string;
      is_ihs: boolean;
    }>;
    ihs_per_capita: number;
    medicare_per_capita: number;
    funding_gap_multiplier: number;
    source_citation: string;
    data_year: number;
  }> {
    const response = await api.get(
      "/api/rural-healthcare/disparities/funding-comparison",
    );
    return response.data;
  },

  /**
   * Get life expectancy comparison data for lollipop chart
   */
  async getLifeExpectancyComparison(): Promise<{
    data: Array<{
      label: string;
      value: number;
      population_group: string;
      source: string;
      notes: string;
      is_aian: boolean;
    }>;
    aian_life_expectancy: number;
    us_average_life_expectancy: number;
    life_expectancy_gap_years: number;
    source_citation: string;
    data_year: number;
  }> {
    const response = await api.get(
      "/api/rural-healthcare/disparities/life-expectancy",
    );
    return response.data;
  },

  /**
   * Get hospital beds comparison data for pictogram
   */
  async getHospitalBedsComparison(): Promise<{
    data: Array<{
      label: string;
      value: number;
      population_group: string;
      source: string;
      notes: string;
      is_navajo: boolean;
    }>;
    navajo_beds_per_1000: number;
    arizona_beds_per_1000: number;
    us_average_beds_per_1000: number;
    bed_gap_multiplier_vs_az: number;
    bed_gap_multiplier_vs_us: number;
  }> {
    const response = await api.get(
      "/api/rural-healthcare/disparities/hospital-beds",
    );
    return response.data;
  },

  /**
   * Get insurance coverage comparison data for stacked bar chart
   */
  async getInsuranceCoverageComparison(): Promise<{
    raw_data: Array<{
      label: string;
      value: number;
      population_group: string;
      source: string;
      notes: string;
    }>;
    us_coverage: { private: number; public: number; uninsured: number };
    aian_coverage: { private: number; public: number; uninsured: number };
    uninsured_gap_multiplier: number;
    source_citation: string;
    data_year: number;
  }> {
    const response = await api.get(
      "/api/rural-healthcare/disparities/insurance-coverage",
    );
    return response.data;
  },

  /**
   * Get distance to care comparison data
   */
  async getDistanceToCareComparison(): Promise<{
    data: Array<{
      label: string;
      value: number;
      population_group: string;
      source: string;
      notes: string;
    }>;
    rural_distance_miles: number;
    urban_distance_miles: number;
    distance_gap_multiplier: number;
    source_citation: string;
    data_year: number;
  }> {
    const response = await api.get(
      "/api/rural-healthcare/disparities/distance-to-care",
    );
    return response.data;
  },

  /**
   * Get key disparity metrics for dashboard cards
   */
  async getKeyDisparityMetrics(): Promise<{
    metrics: Array<KeyDisparityMetric>;
  }> {
    const response = await api.get(
      "/api/rural-healthcare/disparities/key-metrics",
    );
    return response.data;
  },

  /**
   * Get IHS facility density by state from our database
   */
  async getIHSFacilityDensity(): Promise<{
    state_data: Array<{
      state: string;
      facility_count: number;
      hospital_count: number;
      clinic_count: number;
      total_beds: number;
      estimated_aian_population: number;
      beds_per_10k_population: number;
    }>;
    summary: {
      total_facilities: number;
      total_hospitals: number;
      total_beds: number;
      states_with_ihs: number;
    };
    data_source: string;
  }> {
    const response = await api.get(
      "/api/rural-healthcare/disparities/ihs-facility-density",
    );
    return response.data;
  },
};

// Type definitions for disparity data
export interface DisparityStat {
  id: number;
  category: string;
  metric_name: string;
  metric_label: string;
  value: number;
  unit: string;
  population_group: string;
  comparison_group: string | null;
  year: number;
  source_name: string;
  source_citation: string;
  source_url: string | null;
  notes: string | null;
  display_order: number;
}

export interface DisparitySource {
  citation_key: string;
  source_name: string;
  source_type: string;
  publication_date: string | null;
  url: string | null;
  description: string | null;
}

export interface KeyDisparityMetric {
  title: string;
  value: number;
  unit: string;
  description: string;
  source: string;
  comparison: string;
  severity: "high" | "medium" | "low";
}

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

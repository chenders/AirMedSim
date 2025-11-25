/**
 * API client for AirMedSim backend
 */

import axios from "axios";
import type {
  Hospital,
  SimulationResults,
  SimulationConfig,
  CostParameters,
  CostAnalysisResult,
  PolicyComparison,
  AnalyticsKPIs,
  AnalyticsSummaryRun,
} from "../types";

// Dynamically determine API base URL based on current location
const getApiBaseUrl = () => {
  const hostname = window.location.hostname;
  const protocol = window.location.protocol;
  const port = window.location.port;

  // Check if we're running on standard ports (production/staging)
  const isStandardPort = !port || port === "80" || port === "443";

  // For standard ports, always use same origin (reverse proxy handles routing)
  // This ensures production builds use the correct host regardless of build-time env vars
  if (isStandardPort) {
    return `${protocol}//${hostname}`;
  }

  // Only use VITE_API_URL for local development (non-standard ports)
  if (import.meta.env.VITE_API_URL) {
    return import.meta.env.VITE_API_URL;
  }

  // Fallback for local development: use port 9000 for API
  return `${protocol}//${hostname}:9000`;
};

const API_BASE_URL = getApiBaseUrl();

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
  },
  timeout: 90000, // 90 seconds - enough for 30s simulation + overhead, fails before test timeout
});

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
};

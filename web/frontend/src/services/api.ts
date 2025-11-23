/**
 * API client for AirMedSim backend
 */

import axios from "axios";
import type { Hospital, SimulationResults, SimulationConfig } from "../types";

// Dynamically determine API base URL based on current location
const getApiBaseUrl = () => {
  if (import.meta.env.VITE_API_URL) {
    return import.meta.env.VITE_API_URL;
  }

  const hostname = window.location.hostname;
  const protocol = window.location.protocol;
  const port = window.location.port;

  // If accessing via standard ports (80/443) or no port specified,
  // use same origin for API calls (assumes reverse proxy handles routing)
  if (!port || port === "80" || port === "443") {
    return `${protocol}//${hostname}`;
  }

  // For local development with non-standard ports, use port 9000 for API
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
};

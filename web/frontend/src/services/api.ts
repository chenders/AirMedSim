/**
 * API client for AirMedSim backend
 */

import axios from 'axios';
import type { Hospital, SimulationResults, SimulationConfig } from '../types';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const apiClient = {
  /**
   * Get list of Montana hospitals
   */
  async getHospitals(): Promise<Hospital[]> {
    const response = await api.get('/api/hospitals');
    return response.data.hospitals;
  },

  /**
   * Get simulation configuration
   */
  async getConfig(configName: string = 'montana_simulation'): Promise<SimulationConfig> {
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
    configName: string = 'montana_simulation',
    dispatchStrategy: string = 'closest_available'
  ): Promise<SimulationResults> {
    const response = await api.post('/api/simulation/run', null, {
      params: {
        config_name: configName,
        dispatch_strategy: dispatchStrategy,
      },
    });
    return response.data;
  },
};

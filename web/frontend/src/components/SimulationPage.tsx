/**
 * SimulationPage - Loads and displays a simulation by ID from the URL
 *
 * This component enables shareable simulation URLs like /simulation/123
 */

import { useState, useEffect } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { SimulationViewer } from "./SimulationViewer";
import { apiClient } from "../services/api";
import type { Hospital, SimulationResults, Ambulance } from "../types";

export function SimulationPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [simulationResults, setSimulationResults] =
    useState<SimulationResults | null>(null);
  const [hospitals, setHospitals] = useState<Hospital[]>([]);
  const [ambulances, setAmbulances] = useState<Ambulance[]>([]);

  useEffect(() => {
    if (id) {
      loadSimulation(parseInt(id, 10));
    }
  }, [id]);

  const loadSimulation = async (runId: number) => {
    try {
      setLoading(true);
      setError(null);

      // Load complete simulation data
      const simulation = await apiClient.getSimulation(runId);

      // Convert to SimulationResults format
      const results: SimulationResults = {
        run_id: simulation.run_id,
        config_name: simulation.config_name,
        dispatch_strategy: simulation.dispatch_strategy,
        summary: simulation.summary,
        events: simulation.events,
        transfers: simulation.transfers,
      };

      setSimulationResults(results);
      setAmbulances(simulation.config.ambulances);

      // Use hospitals from the simulation config (not the global database)
      // eslint-disable-next-line @typescript-eslint/no-explicit-any
      const configHospitals = (simulation.config.hospitals || []) as any[];
      const mappedHospitals: Hospital[] = configHospitals.map((h) => ({
        id: String(h.id),
        name: h.name,
        latitude: h.latitude,
        longitude: h.longitude,
        city: h.city,
        type: h.type,
        total_beds: h.total_beds,
        has_emergency: h.has_emergency ?? true,
        rating: h.rating,
      }));
      setHospitals(mappedHospitals);
    } catch (err) {
      const errorMsg = err instanceof Error ? err.message : "Unknown error";
      setError(`Failed to load simulation: ${errorMsg}`);
      console.error("Error loading simulation:", err);
    } finally {
      setLoading(false);
    }
  };

  const handleClose = () => {
    navigate("/");
  };

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center h-screen bg-gray-900">
        <div className="flex items-center gap-3 text-gray-300">
          <svg
            className="animate-spin h-6 w-6"
            xmlns="http://www.w3.org/2000/svg"
            fill="none"
            viewBox="0 0 24 24"
          >
            <circle
              className="opacity-25"
              cx="12"
              cy="12"
              r="10"
              stroke="currentColor"
              strokeWidth="4"
            ></circle>
            <path
              className="opacity-75"
              fill="currentColor"
              d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
            ></path>
          </svg>
          <span className="text-lg">Loading simulation #{id}...</span>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex flex-col items-center justify-center h-screen bg-gray-900">
        <div className="p-8 text-center bg-red-900/30 border border-red-700/50 rounded-lg m-8 max-w-md">
          <p className="text-red-300 mb-4">{error}</p>
          <button
            onClick={handleClose}
            className="px-6 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-500 transition-colors"
          >
            Go Home
          </button>
        </div>
      </div>
    );
  }

  if (!simulationResults) {
    return (
      <div className="flex flex-col items-center justify-center h-screen bg-gray-900">
        <div className="p-8 text-center bg-gray-800 border border-gray-700 rounded-lg m-8 max-w-md">
          <p className="text-gray-300 mb-4">Simulation not found</p>
          <button
            onClick={handleClose}
            className="px-6 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-500 transition-colors"
          >
            Go Home
          </button>
        </div>
      </div>
    );
  }

  return (
    <SimulationViewer
      results={simulationResults}
      hospitals={hospitals}
      ambulances={ambulances}
    />
  );
}

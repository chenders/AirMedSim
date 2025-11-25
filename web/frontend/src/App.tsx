/**
 * Main application component
 */

import { useState, useEffect } from "react";
import { LoadScript } from "@react-google-maps/api";
import { Map } from "./components/Map";
import { SimulationViewer } from "./components/SimulationViewer";
import { AnalyticsDashboard } from "./components/AnalyticsDashboard";
import { ScenariosPage } from "./components/ScenariosPage";
import { apiClient } from "./services/api";
import type { Hospital, SimulationResults, SimulationConfig } from "./types";

type TabView = "map" | "analytics" | "scenarios";

function App() {
  const [hospitals, setHospitals] = useState<Hospital[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [simulationResults, setSimulationResults] =
    useState<SimulationResults | null>(null);
  const [simulationConfig, setSimulationConfig] =
    useState<SimulationConfig | null>(null);
  const [loadingSimulation, setLoadingSimulation] = useState(false);
  const [simulationError, setSimulationError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<TabView>("map");

  const apiKey = import.meta.env.VITE_GOOGLE_MAPS_API_KEY || "";

  useEffect(() => {
    loadHospitals();
  }, []);

  const loadHospitals = async () => {
    try {
      setLoading(true);
      const data = await apiClient.getHospitals();
      setHospitals(data);
      setError(null);
    } catch (err) {
      const errorMsg = err instanceof Error ? err.message : "Unknown error";
      setError(`Failed to load hospital data: ${errorMsg}`);
      console.error("Error loading hospitals:", err);
    } finally {
      setLoading(false);
    }
  };

  const loadSimulation = async () => {
    try {
      setLoadingSimulation(true);
      setSimulationError(null);

      // Run a fresh simulation with coordinates
      const results = await apiClient.runSimulation(
        "montana_simulation",
        "closest_available",
      );
      setSimulationResults(results);

      // Load simulation config for ambulance data
      const config = await apiClient.getConfig("montana_simulation");
      setSimulationConfig(config);
    } catch (err) {
      const errorMsg = err instanceof Error ? err.message : "Unknown error";
      setSimulationError(`Failed to run simulation: ${errorMsg}`);
      console.error("Error loading simulation:", err);
    } finally {
      setLoadingSimulation(false);
    }
  };

  const closeSimulation = () => {
    setSimulationResults(null);
    setSimulationConfig(null);
    setSimulationError(null);
  };

  if (!apiKey) {
    return (
      <div className="flex items-center justify-center h-screen bg-gray-900">
        <div className="p-8 text-center bg-yellow-50 border border-yellow-400 rounded-lg m-8 max-w-md">
          <p className="my-2 text-yellow-800">
            Error: Google Maps API key not configured.
          </p>
          <p className="my-2 text-yellow-800">
            Please add VITE_GOOGLE_MAPS_API_KEY to your .env file.
          </p>
        </div>
      </div>
    );
  }

  // Show simulation viewer if we have both results and config
  if (simulationResults && simulationConfig) {
    return (
      <LoadScript googleMapsApiKey={apiKey}>
        <SimulationViewer
          results={simulationResults}
          hospitals={hospitals}
          ambulances={simulationConfig.ambulances}
          onClose={closeSimulation}
        />
      </LoadScript>
    );
  }

  return (
    <LoadScript googleMapsApiKey={apiKey}>
      <div className="flex flex-col h-screen bg-gray-900">
        <header className="bg-gradient-to-r from-gray-800 to-gray-900 text-white px-8 py-4 shadow-lg border-b border-gray-700">
          <div className="flex items-center justify-between mb-3">
            <div>
              <h1 className="text-2xl font-bold">
                🚑 AirMedSim: Montana Hospital Transfer Network
              </h1>
            </div>
            {/* Navigation Tabs */}
            <div className="flex items-center gap-2 bg-gray-700/50 rounded-lg p-1">
              <button
                onClick={() => setActiveTab("map")}
                className={`px-4 py-2 rounded-md text-sm font-medium transition-colors ${
                  activeTab === "map"
                    ? "bg-primary-600 text-white"
                    : "text-gray-300 hover:text-white hover:bg-gray-600"
                }`}
              >
                🗺️ Map View
              </button>
              <button
                onClick={() => setActiveTab("analytics")}
                className={`px-4 py-2 rounded-md text-sm font-medium transition-colors ${
                  activeTab === "analytics"
                    ? "bg-primary-600 text-white"
                    : "text-gray-300 hover:text-white hover:bg-gray-600"
                }`}
              >
                📊 Analytics
              </button>
              <button
                onClick={() => setActiveTab("scenarios")}
                className={`px-4 py-2 rounded-md text-sm font-medium transition-colors ${
                  activeTab === "scenarios"
                    ? "bg-primary-600 text-white"
                    : "text-gray-300 hover:text-white hover:bg-gray-600"
                }`}
              >
                🔬 What-If
              </button>
            </div>
          </div>

          {/* Load Simulation button - only show on map tab */}
          {activeTab === "map" &&
            !loading &&
            !error &&
            hospitals.length > 0 && (
              <div className="flex items-center gap-4">
                {simulationError && (
                  <div
                    className="px-3 py-2 bg-red-900/30 border border-red-700/50 rounded-md max-w-xs"
                    data-testid="simulation-error"
                  >
                    <p className="text-sm text-red-300">{simulationError}</p>
                  </div>
                )}
                <button
                  onClick={loadSimulation}
                  disabled={loadingSimulation}
                  data-testid="load-simulation-button"
                  className="px-5 py-2 bg-primary-600 text-white rounded-lg font-semibold text-sm
                           transition-all duration-200 shadow-lg
                           hover:shadow-xl hover:-translate-y-0.5 hover:bg-primary-500
                           active:translate-y-0
                           disabled:opacity-60 disabled:cursor-not-allowed disabled:transform-none
                           flex items-center justify-center gap-2 whitespace-nowrap"
                >
                  {loadingSimulation ? (
                    <>
                      <svg
                        className="animate-spin h-4 w-4"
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
                      <span>Loading...</span>
                    </>
                  ) : (
                    <span>▶ Run Simulation</span>
                  )}
                </button>
              </div>
            )}
        </header>

        <div className="flex-1 flex overflow-hidden">
          {loading && (
            <div
              className="flex flex-col items-center justify-center h-full w-full"
              data-testid="loading-state"
            >
              <p className="text-lg text-gray-300">
                Loading Montana hospital network...
              </p>
            </div>
          )}

          {error && (
            <div
              className="flex flex-col items-center justify-center h-full w-full"
              data-testid="error-state"
            >
              <p className="text-red-400 mb-4" data-testid="error-message">
                {error}
              </p>
              <button
                onClick={loadHospitals}
                data-testid="retry-button"
                className="px-6 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-500 transition-colors"
              >
                Retry
              </button>
            </div>
          )}

          {!loading &&
            !error &&
            hospitals.length > 0 &&
            activeTab === "map" && (
              <>
                <div className="flex-1 relative">
                  <Map hospitals={hospitals} />
                </div>

                <div
                  className="w-80 bg-gray-800 border-l border-gray-700 p-6 overflow-y-auto"
                  data-testid="info-panel"
                >
                  <h2 className="text-xl font-bold text-gray-100 mb-4">
                    Montana Hospital Network
                  </h2>

                  <div
                    className="grid grid-cols-2 gap-4 mb-8"
                    data-testid="hospital-stats"
                  >
                    <div
                      className="flex flex-col items-center p-4 bg-gray-700/50 rounded-lg border border-gray-600"
                      data-testid="stat-total-hospitals"
                    >
                      <span
                        className="text-3xl font-bold text-primary-400"
                        data-testid="stat-value"
                      >
                        {hospitals.length}
                      </span>
                      <span
                        className="text-xs text-gray-400"
                        data-testid="stat-label"
                      >
                        Total Hospitals
                      </span>
                    </div>
                    <div
                      className="flex flex-col items-center p-4 bg-gray-700/50 rounded-lg border border-gray-600"
                      data-testid="stat-acute-care"
                    >
                      <span
                        className="text-3xl font-bold text-primary-400"
                        data-testid="stat-value"
                      >
                        {
                          hospitals.filter(
                            (h) => h.type === "Acute Care Hospitals",
                          ).length
                        }
                      </span>
                      <span
                        className="text-xs text-gray-400"
                        data-testid="stat-label"
                      >
                        Acute Care
                      </span>
                    </div>
                    <div
                      className="flex flex-col items-center p-4 bg-gray-700/50 rounded-lg border border-gray-600"
                      data-testid="stat-critical-access"
                    >
                      <span
                        className="text-3xl font-bold text-primary-400"
                        data-testid="stat-value"
                      >
                        {
                          hospitals.filter(
                            (h) => h.type === "Critical Access Hospitals",
                          ).length
                        }
                      </span>
                      <span
                        className="text-xs text-gray-400"
                        data-testid="stat-label"
                      >
                        Critical Access
                      </span>
                    </div>
                    <div
                      className="flex flex-col items-center p-4 bg-gray-700/50 rounded-lg border border-gray-600"
                      data-testid="stat-total-beds"
                    >
                      <span
                        className="text-3xl font-bold text-primary-400"
                        data-testid="stat-value"
                      >
                        {hospitals.reduce((sum, h) => sum + h.total_beds, 0)}
                      </span>
                      <span
                        className="text-xs text-gray-400"
                        data-testid="stat-label"
                      >
                        Total Beds
                      </span>
                    </div>
                  </div>

                  <div className="mb-6">
                    <h3 className="text-lg font-semibold text-gray-100 mb-3">
                      Hospital Types
                    </h3>
                    <div className="flex items-center mb-3">
                      <span
                        className="w-4 h-4 rounded-full mr-3 border-2 border-gray-600"
                        style={{ backgroundColor: "#ef4444" }}
                      ></span>
                      <span className="text-sm text-gray-300">
                        Acute Care (Regional Centers)
                      </span>
                    </div>
                    <div className="flex items-center mb-3">
                      <span
                        className="w-4 h-4 rounded-full mr-3 border-2 border-gray-600"
                        style={{ backgroundColor: "#3b82f6" }}
                      ></span>
                      <span className="text-sm text-gray-300">
                        Critical Access (Rural)
                      </span>
                    </div>
                    <div className="flex items-center mb-3">
                      <span
                        className="w-4 h-4 rounded-full mr-3 border-2 border-gray-600"
                        style={{ backgroundColor: "#10b981" }}
                      ></span>
                      <span className="text-sm text-gray-300">
                        Veterans Administration
                      </span>
                    </div>
                  </div>

                  <div className="mb-6">
                    <p className="text-sm text-gray-400">
                      <strong className="text-gray-200">
                        Click any hospital marker
                      </strong>{" "}
                      to view details
                    </p>
                    <p className="text-sm text-gray-500 mt-2">
                      Use the{" "}
                      <strong className="text-gray-300">Run Simulation</strong>{" "}
                      button in the header to view animated transfer scenarios.
                    </p>
                  </div>
                </div>
              </>
            )}

          {/* Analytics Tab Content */}
          {activeTab === "analytics" && (
            <div className="flex-1 p-6 overflow-y-auto">
              <AnalyticsDashboard />
            </div>
          )}

          {/* Scenarios Tab Content */}
          {activeTab === "scenarios" && (
            <div className="flex-1 p-6 overflow-y-auto">
              <ScenariosPage />
            </div>
          )}
        </div>
      </div>
    </LoadScript>
  );
}

export default App;

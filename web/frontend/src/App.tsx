/**
 * Main application component
 */

import { useState, useEffect } from "react";
import { useNavigate, useLocation, useParams } from "react-router-dom";
import { Map } from "./components/Map";
import { AnalyticsDashboard } from "./components/AnalyticsDashboard";
import { ScenariosPage } from "./components/ScenariosPage";
import { MobileNav } from "./components/MobileNav";
import { useIsMobile } from "./hooks/useIsMobile";
import { apiClient } from "./services/api";
import type { Hospital, AnalyticsSummaryRun } from "./types";

type TabView = "map" | "analytics" | "scenarios" | "flight-data";

/**
 * Formats a config_name into a readable place name
 * e.g., "montana_simulation" → "Montana", "tuba_city_simulation" → "Tuba City"
 */
function formatPlaceName(configName: string): string {
  // Remove common suffixes
  const baseName = configName
    .replace(/_simulation$/, "")
    .replace(/_config$/, "");

  // Convert underscores to spaces and capitalize each word
  return baseName
    .split("_")
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1).toLowerCase())
    .join(" ");
}

function App() {
  const navigate = useNavigate();
  const location = useLocation();
  const { runId } = useParams<{ runId?: string }>();
  const isMobile = useIsMobile();
  const [hospitals, setHospitals] = useState<Hospital[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [loadingSimulation, setLoadingSimulation] = useState(false);
  const [simulationError, setSimulationError] = useState<string | null>(null);
  const [availableRuns, setAvailableRuns] = useState<AnalyticsSummaryRun[]>([]);
  const [selectedExistingRun, setSelectedExistingRun] = useState<string>("");
  const [showMobileSidebar, setShowMobileSidebar] = useState(false);

  // Derive active tab from URL path
  const getActiveTab = (): TabView => {
    const path = location.pathname;
    if (path.startsWith("/analytics")) return "analytics";
    if (path === "/scenarios") return "scenarios";
    if (path.startsWith("/flight-data")) return "flight-data";
    return "map";
  };
  const activeTab = getActiveTab();

  // Handle run selection in analytics - update URL
  const handleRunSelect = (selectedRunId: number | null) => {
    if (selectedRunId) {
      navigate(`/analytics/${selectedRunId}`);
    } else {
      navigate("/analytics");
    }
  };

  useEffect(() => {
    loadHospitals();
    loadAvailableRuns();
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

  const loadAvailableRuns = async () => {
    try {
      const data = await apiClient.getAnalyticsSummary(20);
      setAvailableRuns(data.runs);
    } catch (err) {
      console.error("Failed to load available runs:", err);
    }
  };

  const loadExistingSimulation = () => {
    if (selectedExistingRun) {
      navigate(`/simulation/${selectedExistingRun}`);
    }
  };

  const loadSimulation = async () => {
    try {
      setLoadingSimulation(true);
      setSimulationError(null);

      // Run a fresh simulation
      const results = await apiClient.runSimulation(
        "montana_simulation",
        "closest_available",
      );

      // Navigate to the simulation page with the run_id
      if (results.run_id) {
        navigate(`/simulation/${results.run_id}`);
      } else {
        setSimulationError("Simulation completed but no run_id returned");
      }
    } catch (err) {
      const errorMsg = err instanceof Error ? err.message : "Unknown error";
      setSimulationError(`Failed to run simulation: ${errorMsg}`);
      console.error("Error loading simulation:", err);
    } finally {
      setLoadingSimulation(false);
    }
  };

  return (
    <div
      className="flex flex-col h-screen bg-gray-900"
      data-testid="app-container"
    >
      <header className="bg-gradient-to-r from-gray-800 to-gray-900 text-white px-4 md:px-6 py-2 shadow-lg border-b border-gray-700">
        <div className="flex items-center justify-between">
          <h1 className="text-base md:text-lg font-bold truncate">
            <span className="hidden sm:inline">
              🚑 AirMedSim: Montana Hospital Transfer Network
            </span>
            <span className="sm:hidden">🚑 AirMedSim</span>
          </h1>

          {/* Desktop Navigation Tabs */}
          <div className="hidden md:flex items-center gap-1 bg-gray-700/50 rounded-lg p-1">
            <button
              onClick={() => navigate("/map")}
              data-testid="nav-map"
              className={`px-3 py-1.5 rounded-md text-sm font-medium transition-colors ${
                activeTab === "map"
                  ? "bg-primary-600 text-white"
                  : "text-gray-300 hover:text-white hover:bg-gray-600"
              }`}
            >
              🗺️ Map
            </button>
            <button
              onClick={() => navigate("/analytics")}
              data-testid="nav-analytics"
              className={`px-3 py-1.5 rounded-md text-sm font-medium transition-colors ${
                activeTab === "analytics"
                  ? "bg-primary-600 text-white"
                  : "text-gray-300 hover:text-white hover:bg-gray-600"
              }`}
            >
              📊 Analytics
            </button>
            <button
              onClick={() => navigate("/scenarios")}
              data-testid="nav-scenarios"
              className={`px-3 py-1.5 rounded-md text-sm font-medium transition-colors ${
                activeTab === "scenarios"
                  ? "bg-primary-600 text-white"
                  : "text-gray-300 hover:text-white hover:bg-gray-600"
              }`}
            >
              🔬 What-If
            </button>
            <button
              onClick={() => navigate("/flight-data")}
              data-testid="nav-flight-data"
              className={`px-3 py-1.5 rounded-md text-sm font-medium transition-colors ${
                activeTab === "flight-data"
                  ? "bg-primary-600 text-white"
                  : "text-gray-300 hover:text-white hover:bg-gray-600"
              }`}
            >
              ✈️ Flight Data
            </button>
          </div>

          {/* Mobile Navigation */}
          <div className="md:hidden">
            <MobileNav
              activeTab={activeTab}
              onNavigate={(tab) => {
                navigate(`/${tab === "map" ? "map" : tab}`);
              }}
            />
          </div>
        </div>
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

        {!loading && !error && hospitals.length > 0 && activeTab === "map" && (
          <div className="flex-1 flex flex-col md:flex-row overflow-hidden">
            <div
              className="flex-1 min-w-0 relative"
              data-testid="map-container"
            >
              <Map hospitals={hospitals} />

              {/* Mobile toggle button for sidebar */}
              {isMobile && (
                <button
                  onClick={() => setShowMobileSidebar(!showMobileSidebar)}
                  aria-label={
                    showMobileSidebar
                      ? "Hide information panel"
                      : "Show information panel"
                  }
                  aria-expanded={showMobileSidebar}
                  className="absolute bottom-4 right-4 z-10 px-4 py-3 bg-gray-800 text-white rounded-lg shadow-lg border border-gray-600 flex items-center gap-2 min-h-[48px]"
                  data-testid="mobile-sidebar-toggle"
                >
                  <span>{showMobileSidebar ? "Hide Info" : "Show Info"}</span>
                  <svg
                    className={`w-5 h-5 transition-transform ${showMobileSidebar ? "rotate-180" : ""}`}
                    fill="none"
                    stroke="currentColor"
                    viewBox="0 0 24 24"
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M5 15l7-7 7 7"
                    />
                  </svg>
                </button>
              )}
            </div>

            {/* Mobile bottom sheet / Desktop sidebar */}
            <div
              className={`
                ${
                  isMobile
                    ? `absolute bottom-0 left-0 right-0 z-20 transform transition-transform duration-300 ease-in-out max-h-[70vh] rounded-t-2xl
                     ${showMobileSidebar ? "translate-y-0" : "translate-y-full"}`
                    : "w-80 flex-shrink-0"
                }
                bg-gray-800 border-l border-gray-700 p-4 overflow-y-auto overflow-x-hidden
              `}
              data-testid="info-panel"
            >
              {/* Mobile drag handle indicator */}
              {isMobile && (
                <div className="flex justify-center mb-3">
                  <div className="w-12 h-1.5 bg-gray-600 rounded-full" />
                </div>
              )}
              {/* Simulation Controls */}
              <div className="mb-4 space-y-3">
                {simulationError && (
                  <div
                    className="px-3 py-2 bg-red-900/30 border border-red-700/50 rounded-md"
                    data-testid="simulation-error"
                  >
                    <p className="text-xs text-red-300">{simulationError}</p>
                  </div>
                )}

                {/* Load Existing Simulation */}
                {availableRuns.length > 0 && (
                  <div className="space-y-2 min-w-0">
                    <label className="block text-xs font-medium text-gray-400">
                      Load Existing Simulation
                    </label>
                    <div className="flex gap-2 min-w-0">
                      <select
                        value={selectedExistingRun}
                        onChange={(e) => setSelectedExistingRun(e.target.value)}
                        data-testid="existing-run-select"
                        className="flex-1 min-w-0 px-3 py-2 bg-gray-700 text-gray-100 rounded-lg border border-gray-600
                                   text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
                      >
                        <option value="">Select a run...</option>
                        {availableRuns.map((run) => {
                          const placeName = formatPlaceName(run.config_name);
                          // Truncate long names to prevent overflow
                          const displayName =
                            placeName.length > 12
                              ? placeName.substring(0, 12) + "..."
                              : placeName;
                          return (
                            <option key={run.run_id} value={run.run_id}>
                              {displayName} #{run.run_id} -{" "}
                              {run.dispatch_strategy} ({run.completed}/
                              {run.total_requests})
                            </option>
                          );
                        })}
                      </select>
                      <button
                        onClick={loadExistingSimulation}
                        disabled={!selectedExistingRun}
                        data-testid="load-existing-button"
                        className="px-3 py-2 bg-gray-600 text-white rounded-lg text-sm font-medium
                                   hover:bg-gray-500 disabled:opacity-50 disabled:cursor-not-allowed
                                   transition-colors flex-shrink-0"
                      >
                        Load
                      </button>
                    </div>
                  </div>
                )}

                {/* Divider */}
                {availableRuns.length > 0 && (
                  <div className="flex items-center gap-2 text-xs text-gray-500">
                    <div className="flex-1 border-t border-gray-600"></div>
                    <span>or</span>
                    <div className="flex-1 border-t border-gray-600"></div>
                  </div>
                )}

                {/* Run New Simulation */}
                <button
                  onClick={loadSimulation}
                  disabled={loadingSimulation}
                  data-testid="load-simulation-button"
                  className="w-full px-4 py-2.5 bg-primary-600 text-white rounded-lg font-semibold text-sm
                               transition-all duration-200 shadow-lg
                               hover:shadow-xl hover:bg-primary-500
                               active:translate-y-0
                               disabled:opacity-60 disabled:cursor-not-allowed
                               flex items-center justify-center gap-2"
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
                      <span>Running...</span>
                    </>
                  ) : (
                    <span>▶ Run New Simulation</span>
                  )}
                </button>
              </div>

              <h2 className="text-lg font-bold text-gray-100 mb-3">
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
                      hospitals.filter((h) => h.type === "Acute Care Hospitals")
                        .length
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

              <div className="mb-4">
                <p className="text-sm text-gray-400">
                  <strong className="text-gray-200">
                    Click any hospital marker
                  </strong>{" "}
                  to view details
                </p>
              </div>
            </div>
          </div>
        )}

        {/* Analytics Tab Content */}
        {activeTab === "analytics" && (
          <div className="flex-1 p-3 md:p-6 overflow-y-auto">
            <AnalyticsDashboard
              runId={runId ? Number(runId) : undefined}
              onRunSelect={handleRunSelect}
            />
          </div>
        )}

        {/* Scenarios Tab Content */}
        {activeTab === "scenarios" && (
          <div className="flex-1 p-3 md:p-6 overflow-y-auto">
            <ScenariosPage />
          </div>
        )}
      </div>
    </div>
  );
}

export default App;

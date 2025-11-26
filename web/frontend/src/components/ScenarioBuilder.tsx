/**
 * ScenarioBuilder component for creating and editing what-if scenarios
 */

import { useState, useEffect } from "react";
import { apiClient } from "../services/api";
import type {
  ScenarioConfig,
  ScenarioListItem,
  DispatchStrategy,
} from "../types";

interface ScenarioBuilderProps {
  onScenarioCreated?: (scenarioName: string) => void;
  onScenarioSelected?: (scenarioName: string) => void;
}

const DEFAULT_SCENARIO: ScenarioConfig = {
  name: "",
  description: "",
  simulation: {
    duration_hours: 168,
    warm_up_hours: 24,
    replications: 1,
    random_seed: 42,
  },
  demand: {
    arrival_rate_per_hour: 0.5,
    priority_distribution: {
      critical: 0.15,
      urgent: 0.35,
      stable: 0.5,
    },
  },
  infrastructure: {
    hospitals: [],
    ambulances: [],
    transfer_origins: [],
  },
};

const DISPATCH_STRATEGIES: {
  value: DispatchStrategy;
  label: string;
  description: string;
}[] = [
  {
    value: "closest_available",
    label: "Closest Available",
    description: "Dispatch the nearest available ambulance to each request",
  },
  {
    value: "priority_weighted",
    label: "Priority Weighted",
    description: "Prioritize critical cases with dedicated resources",
  },
  {
    value: "load_balancing",
    label: "Load Balancing",
    description: "Distribute load evenly across available resources",
  },
];

export function ScenarioBuilder({
  onScenarioCreated,
  onScenarioSelected,
}: ScenarioBuilderProps) {
  const [scenarios, setScenarios] = useState<ScenarioListItem[]>([]);
  const [selectedScenario, setSelectedScenario] = useState<string | null>(null);
  const [config, setConfig] = useState<ScenarioConfig>(DEFAULT_SCENARIO);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);
  const [isCreatingNew, setIsCreatingNew] = useState(false);

  // Load existing scenarios on mount
  useEffect(() => {
    loadScenarios();
  }, []);

  const loadScenarios = async () => {
    try {
      setLoading(true);
      const data = await apiClient.listScenarios(true);
      setScenarios(data.configs || []);
    } catch (err) {
      console.error("Failed to load scenarios:", err);
      const errorMessage =
        err instanceof Error
          ? `Failed to load scenarios: ${err.message}`
          : "Failed to load scenarios";
      setError(errorMessage);
    } finally {
      setLoading(false);
    }
  };

  const loadScenarioConfig = async (name: string) => {
    try {
      setLoading(true);
      setError(null);
      const scenarioConfig = await apiClient.getScenario(name);
      setConfig({
        ...DEFAULT_SCENARIO,
        ...scenarioConfig,
        name: scenarioConfig.name || name,
        simulation: {
          ...DEFAULT_SCENARIO.simulation,
          ...scenarioConfig.simulation,
        },
        demand: {
          ...DEFAULT_SCENARIO.demand,
          ...scenarioConfig.demand,
          priority_distribution: {
            ...DEFAULT_SCENARIO.demand.priority_distribution,
            ...scenarioConfig.demand?.priority_distribution,
          },
        },
        infrastructure: {
          ...DEFAULT_SCENARIO.infrastructure,
          ...scenarioConfig.infrastructure,
        },
      });
      setSelectedScenario(name);
      setIsCreatingNew(false);
      onScenarioSelected?.(name);
    } catch (err) {
      console.error("Failed to load scenario:", err);
      const errorMessage =
        err instanceof Error
          ? `Failed to load scenario: ${err.message}`
          : "Failed to load scenario configuration";
      setError(errorMessage);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateNew = () => {
    setIsCreatingNew(true);
    setSelectedScenario(null);
    setConfig({
      ...DEFAULT_SCENARIO,
      name: `scenario_${Date.now()}`,
    });
    setError(null);
    setSuccessMessage(null);
  };

  const handleSave = async () => {
    if (!config.name.trim()) {
      setError("Scenario name is required");
      return;
    }

    try {
      setSaving(true);
      setError(null);
      setSuccessMessage(null);

      if (isCreatingNew) {
        await apiClient.createScenario(config);
        setSuccessMessage(`Scenario "${config.name}" created successfully`);
        onScenarioCreated?.(config.name);
      } else if (selectedScenario) {
        await apiClient.updateScenario(selectedScenario, config);
        setSuccessMessage(`Scenario "${config.name}" updated successfully`);
      }

      await loadScenarios();
      setIsCreatingNew(false);
      setSelectedScenario(config.name);
    } catch (err) {
      console.error("Failed to save scenario:", err);
      const errorMessage =
        err instanceof Error
          ? `Failed to save scenario: ${err.message}`
          : "Failed to save scenario";
      setError(errorMessage);
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async () => {
    if (!selectedScenario) return;

    if (!confirm(`Are you sure you want to delete "${selectedScenario}"?`)) {
      return;
    }

    try {
      setSaving(true);
      await apiClient.deleteScenario(selectedScenario);
      setSuccessMessage(`Scenario "${selectedScenario}" deleted`);
      setSelectedScenario(null);
      setConfig(DEFAULT_SCENARIO);
      await loadScenarios();
    } catch (err) {
      console.error("Failed to delete scenario:", err);
      const errorMessage =
        err instanceof Error
          ? `Failed to delete scenario: ${err.message}`
          : "Failed to delete scenario";
      setError(errorMessage);
    } finally {
      setSaving(false);
    }
  };

  const updateSimulation = (field: string, value: number) => {
    setConfig((prev) => ({
      ...prev,
      simulation: {
        ...prev.simulation,
        [field]: value,
      },
    }));
  };

  const updateDemand = (field: string, value: number) => {
    setConfig((prev) => ({
      ...prev,
      demand: {
        ...prev.demand,
        [field]: value,
      },
    }));
  };

  const updatePriorityDistribution = (
    priority: "critical" | "urgent" | "stable",
    value: number,
  ) => {
    setConfig((prev) => ({
      ...prev,
      demand: {
        ...prev.demand,
        priority_distribution: {
          ...prev.demand.priority_distribution,
          [priority]: value,
        },
      },
    }));
  };

  // Normalize priority distribution to sum to 1
  const normalizePriorities = () => {
    const { critical, urgent, stable } = config.demand.priority_distribution;
    const sum = critical + urgent + stable;

    // If all values are zero, reset to default distribution
    if (sum === 0) {
      setConfig((prev) => ({
        ...prev,
        demand: {
          ...prev.demand,
          priority_distribution: {
            critical: 0.15,
            urgent: 0.35,
            stable: 0.5,
          },
        },
      }));
      return;
    }

    setConfig((prev) => ({
      ...prev,
      demand: {
        ...prev.demand,
        priority_distribution: {
          critical: critical / sum,
          urgent: urgent / sum,
          stable: stable / sum,
        },
      },
    }));
  };

  if (loading && scenarios.length === 0) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-500"></div>
      </div>
    );
  }

  return (
    <div className="bg-gray-800 rounded-xl p-6 shadow-lg border border-gray-700">
      {/* Header */}
      <div className="flex justify-between items-center mb-6">
        <h2 className="text-2xl font-bold text-gray-100">Scenario Builder</h2>
        <button
          onClick={handleCreateNew}
          className="px-4 py-2 bg-green-600 hover:bg-green-500 text-white rounded-lg text-sm font-medium transition-colors"
        >
          + New Scenario
        </button>
      </div>

      {/* Error/Success Messages */}
      {error && (
        <div className="mb-4 p-3 bg-red-900/30 border border-red-700 rounded-lg text-red-400">
          {error}
        </div>
      )}
      {successMessage && (
        <div className="mb-4 p-3 bg-green-900/30 border border-green-700 rounded-lg text-green-400">
          {successMessage}
        </div>
      )}

      {/* Scenario Selector */}
      <div className="mb-6">
        <label className="block text-sm font-medium text-gray-300 mb-2">
          Select Existing Scenario
        </label>
        <select
          value={selectedScenario || ""}
          onChange={(e) => {
            if (e.target.value) {
              loadScenarioConfig(e.target.value);
            }
          }}
          className="w-full bg-gray-700 text-gray-100 rounded-lg px-4 py-2 border border-gray-600 focus:outline-none focus:ring-2 focus:ring-primary-500"
        >
          <option value="">-- Select a scenario --</option>
          {scenarios.map((s) => (
            <option key={s.id} value={s.name}>
              {s.name} {s.description ? `- ${s.description}` : ""}
            </option>
          ))}
        </select>
      </div>

      {/* Scenario Configuration Form */}
      {(selectedScenario || isCreatingNew) && (
        <div className="space-y-6">
          {/* Basic Info */}
          <div className="bg-gray-700/50 rounded-lg p-4 border border-gray-600">
            <h3 className="text-lg font-semibold text-gray-200 mb-4">
              Basic Information
            </h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-300 mb-1">
                  Scenario Name
                </label>
                <input
                  type="text"
                  value={config.name}
                  onChange={(e) =>
                    setConfig((prev) => ({ ...prev, name: e.target.value }))
                  }
                  disabled={!isCreatingNew}
                  className="w-full bg-gray-700 text-gray-100 rounded-lg px-4 py-2 border border-gray-600 focus:outline-none focus:ring-2 focus:ring-primary-500 disabled:opacity-50"
                  placeholder="Enter scenario name"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-300 mb-1">
                  Description
                </label>
                <input
                  type="text"
                  value={config.description || ""}
                  onChange={(e) =>
                    setConfig((prev) => ({
                      ...prev,
                      description: e.target.value,
                    }))
                  }
                  className="w-full bg-gray-700 text-gray-100 rounded-lg px-4 py-2 border border-gray-600 focus:outline-none focus:ring-2 focus:ring-primary-500"
                  placeholder="Brief description of this scenario"
                />
              </div>
            </div>
          </div>

          {/* Simulation Parameters */}
          <div className="bg-gray-700/50 rounded-lg p-4 border border-gray-600">
            <h3 className="text-lg font-semibold text-gray-200 mb-4">
              Simulation Parameters
            </h3>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-300 mb-1">
                  Duration (hours)
                </label>
                <input
                  type="number"
                  value={config.simulation.duration_hours}
                  onChange={(e) =>
                    updateSimulation("duration_hours", Number(e.target.value))
                  }
                  min={1}
                  max={720}
                  className="w-full bg-gray-700 text-gray-100 rounded-lg px-4 py-2 border border-gray-600 focus:outline-none focus:ring-2 focus:ring-primary-500"
                />
                <span className="text-xs text-gray-400">
                  {Math.round(config.simulation.duration_hours / 24)} days
                </span>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-300 mb-1">
                  Warm-up (hours)
                </label>
                <input
                  type="number"
                  value={config.simulation.warm_up_hours}
                  onChange={(e) =>
                    updateSimulation("warm_up_hours", Number(e.target.value))
                  }
                  min={0}
                  max={168}
                  className="w-full bg-gray-700 text-gray-100 rounded-lg px-4 py-2 border border-gray-600 focus:outline-none focus:ring-2 focus:ring-primary-500"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-300 mb-1">
                  Replications
                </label>
                <input
                  type="number"
                  value={config.simulation.replications}
                  onChange={(e) =>
                    updateSimulation("replications", Number(e.target.value))
                  }
                  min={1}
                  max={30}
                  className="w-full bg-gray-700 text-gray-100 rounded-lg px-4 py-2 border border-gray-600 focus:outline-none focus:ring-2 focus:ring-primary-500"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-300 mb-1">
                  Random Seed
                </label>
                <input
                  type="number"
                  value={config.simulation.random_seed}
                  onChange={(e) =>
                    updateSimulation("random_seed", Number(e.target.value))
                  }
                  min={0}
                  className="w-full bg-gray-700 text-gray-100 rounded-lg px-4 py-2 border border-gray-600 focus:outline-none focus:ring-2 focus:ring-primary-500"
                />
              </div>
            </div>
          </div>

          {/* Demand Parameters */}
          <div className="bg-gray-700/50 rounded-lg p-4 border border-gray-600">
            <h3 className="text-lg font-semibold text-gray-200 mb-4">
              Demand Parameters
            </h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div>
                <label className="block text-sm font-medium text-gray-300 mb-1">
                  Arrival Rate (per hour)
                </label>
                <input
                  type="number"
                  value={config.demand.arrival_rate_per_hour}
                  onChange={(e) =>
                    updateDemand(
                      "arrival_rate_per_hour",
                      Number(e.target.value),
                    )
                  }
                  min={0.1}
                  max={10}
                  step={0.1}
                  className="w-full bg-gray-700 text-gray-100 rounded-lg px-4 py-2 border border-gray-600 focus:outline-none focus:ring-2 focus:ring-primary-500"
                />
                <span className="text-xs text-gray-400">
                  ~{Math.round(config.demand.arrival_rate_per_hour * 24)}{" "}
                  transfers/day
                </span>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-300 mb-2">
                  Priority Distribution
                </label>
                <div className="space-y-3">
                  <div className="flex items-center gap-3">
                    <span className="w-20 text-sm text-red-400">Critical</span>
                    <input
                      type="range"
                      value={config.demand.priority_distribution.critical * 100}
                      onChange={(e) =>
                        updatePriorityDistribution(
                          "critical",
                          Number(e.target.value) / 100,
                        )
                      }
                      min={0}
                      max={100}
                      className="flex-1"
                    />
                    <span className="w-12 text-right text-sm text-gray-300">
                      {Math.round(
                        config.demand.priority_distribution.critical * 100,
                      )}
                      %
                    </span>
                  </div>
                  <div className="flex items-center gap-3">
                    <span className="w-20 text-sm text-yellow-400">Urgent</span>
                    <input
                      type="range"
                      value={config.demand.priority_distribution.urgent * 100}
                      onChange={(e) =>
                        updatePriorityDistribution(
                          "urgent",
                          Number(e.target.value) / 100,
                        )
                      }
                      min={0}
                      max={100}
                      className="flex-1"
                    />
                    <span className="w-12 text-right text-sm text-gray-300">
                      {Math.round(
                        config.demand.priority_distribution.urgent * 100,
                      )}
                      %
                    </span>
                  </div>
                  <div className="flex items-center gap-3">
                    <span className="w-20 text-sm text-green-400">Stable</span>
                    <input
                      type="range"
                      value={config.demand.priority_distribution.stable * 100}
                      onChange={(e) =>
                        updatePriorityDistribution(
                          "stable",
                          Number(e.target.value) / 100,
                        )
                      }
                      min={0}
                      max={100}
                      className="flex-1"
                    />
                    <span className="w-12 text-right text-sm text-gray-300">
                      {Math.round(
                        config.demand.priority_distribution.stable * 100,
                      )}
                      %
                    </span>
                  </div>
                  <button
                    onClick={normalizePriorities}
                    className="text-xs text-primary-400 hover:text-primary-300"
                  >
                    Normalize to 100%
                  </button>
                </div>
              </div>
            </div>
          </div>

          {/* Infrastructure Summary */}
          <div className="bg-gray-700/50 rounded-lg p-4 border border-gray-600">
            <h3 className="text-lg font-semibold text-gray-200 mb-4">
              Infrastructure Summary
            </h3>
            <div className="grid grid-cols-3 gap-4 text-center">
              <div className="bg-gray-600/50 rounded-lg p-3">
                <div className="text-2xl font-bold text-primary-400">
                  {config.infrastructure.hospitals.length}
                </div>
                <div className="text-sm text-gray-400">Hospitals</div>
              </div>
              <div className="bg-gray-600/50 rounded-lg p-3">
                <div className="text-2xl font-bold text-primary-400">
                  {config.infrastructure.ambulances.length}
                </div>
                <div className="text-sm text-gray-400">Ambulances</div>
              </div>
              <div className="bg-gray-600/50 rounded-lg p-3">
                <div className="text-2xl font-bold text-primary-400">
                  {config.infrastructure.transfer_origins.length}
                </div>
                <div className="text-sm text-gray-400">Transfer Origins</div>
              </div>
            </div>
            <p className="mt-3 text-sm text-gray-400">
              Infrastructure is inherited from the base configuration. Use the
              original config files to modify hospital and ambulance settings.
            </p>
          </div>

          {/* Dispatch Strategy Info */}
          <div className="bg-gray-700/50 rounded-lg p-4 border border-gray-600">
            <h3 className="text-lg font-semibold text-gray-200 mb-4">
              Available Dispatch Strategies
            </h3>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              {DISPATCH_STRATEGIES.map((strategy) => (
                <div
                  key={strategy.value}
                  className="bg-gray-600/50 rounded-lg p-3 border border-gray-500"
                >
                  <div className="font-medium text-gray-200">
                    {strategy.label}
                  </div>
                  <div className="text-xs text-gray-400 mt-1">
                    {strategy.description}
                  </div>
                </div>
              ))}
            </div>
            <p className="mt-3 text-sm text-gray-400">
              Select dispatch strategy when running the scenario in the
              comparison view.
            </p>
          </div>

          {/* Action Buttons */}
          <div className="flex justify-between gap-4 pt-4 border-t border-gray-600">
            <div>
              {!isCreatingNew && selectedScenario && (
                <button
                  onClick={handleDelete}
                  disabled={saving}
                  className="px-4 py-2 bg-red-600 hover:bg-red-500 text-white rounded-lg text-sm font-medium transition-colors disabled:opacity-50"
                >
                  Delete Scenario
                </button>
              )}
            </div>
            <div className="flex gap-3">
              <button
                onClick={() => {
                  setIsCreatingNew(false);
                  setSelectedScenario(null);
                  setConfig(DEFAULT_SCENARIO);
                  setError(null);
                  setSuccessMessage(null);
                }}
                className="px-4 py-2 bg-gray-600 hover:bg-gray-500 text-white rounded-lg text-sm font-medium transition-colors"
              >
                Cancel
              </button>
              <button
                onClick={handleSave}
                disabled={saving || !config.name.trim()}
                className="px-6 py-2 bg-primary-600 hover:bg-primary-500 text-white rounded-lg text-sm font-medium transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {saving
                  ? "Saving..."
                  : isCreatingNew
                    ? "Create Scenario"
                    : "Save Changes"}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Empty State */}
      {!selectedScenario && !isCreatingNew && (
        <div className="text-center py-12 text-gray-400">
          <p className="mb-4">
            Select an existing scenario to edit or create a new one.
          </p>
          <p className="text-sm">
            Scenarios define the parameters for what-if analysis simulations.
          </p>
        </div>
      )}
    </div>
  );
}

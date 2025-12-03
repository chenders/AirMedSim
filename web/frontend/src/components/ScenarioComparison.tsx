/**
 * ScenarioComparison component for running and comparing what-if scenarios
 */

import { useState, useEffect, useMemo } from "react";
import { apiClient } from "../services/api";
import type { ScenarioListItem, AnalyticsKPIs } from "../types";
import { getChartColor } from "../constants/colors";
import {
  ScenarioRunRow,
  ComparisonResultsTable,
  CompletionRateChart,
  RadarComparisonChart,
  ROIComparisonChart,
  TimingComparisonChart,
} from "./scenario";
import type { ScenarioRun, RadarDataPoint } from "./scenario";

export function ScenarioComparison() {
  const [scenarios, setScenarios] = useState<ScenarioListItem[]>([]);
  const [selectedScenarios, setSelectedScenarios] = useState<ScenarioRun[]>([]);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Load available scenarios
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

  const addScenarioRun = () => {
    if (scenarios.length === 0) return;

    const newRun: ScenarioRun = {
      id: `run_${Date.now()}`,
      config_name: scenarios[0].name,
      dispatch_strategy: "closest_available",
      status: "pending",
    };
    setSelectedScenarios((prev) => [...prev, newRun]);
  };

  const updateScenarioRun = (
    id: string,
    field: "config_name" | "dispatch_strategy",
    value: string,
  ) => {
    setSelectedScenarios((prev) =>
      prev.map((run) => (run.id === id ? { ...run, [field]: value } : run)),
    );
  };

  const removeScenarioRun = (id: string) => {
    setSelectedScenarios((prev) => prev.filter((run) => run.id !== id));
  };

  const runAllScenarios = async () => {
    if (selectedScenarios.length === 0) return;

    setRunning(true);
    setError(null);

    // Mark all as running
    setSelectedScenarios((prev) =>
      prev.map((run) => ({ ...run, status: "running" as const })),
    );

    // Run all scenarios in parallel using Promise.allSettled
    const results = await Promise.allSettled(
      selectedScenarios.map(async (scenario) => {
        const result = await apiClient.runScenario(
          scenario.config_name,
          scenario.dispatch_strategy,
          true,
        );
        const kpis = await apiClient.getAnalyticsKPIs(result.run_id);
        return { scenario, result, kpis };
      }),
    );

    // Update scenarios with results
    results.forEach((result) => {
      if (result.status === "fulfilled") {
        const { scenario, result: simResult, kpis } = result.value;
        setSelectedScenarios((prev) =>
          prev.map((run) =>
            run.id === scenario.id
              ? { ...run, status: "completed", run_id: simResult.run_id, kpis }
              : run,
          ),
        );
      } else {
        // For rejected promises, we need to find which scenario failed
        // by checking which ones aren't completed yet
        const errorMessage =
          result.reason instanceof Error
            ? result.reason.message
            : "Unknown error";
        console.error("Scenario failed:", errorMessage);
      }
    });

    // Mark any remaining "running" scenarios as errors (failed without throwing)
    setSelectedScenarios((prev) =>
      prev.map((run) =>
        run.status === "running"
          ? { ...run, status: "error", error: "Execution failed" }
          : run,
      ),
    );

    setRunning(false);
  };

  const completedRuns = selectedScenarios.filter(
    (run): run is ScenarioRun & { kpis: AnalyticsKPIs } =>
      run.status === "completed" && run.kpis !== undefined,
  );

  // Memoized comparison chart data
  const comparisonData = useMemo(() => {
    return completedRuns.map((run, index) => ({
      name: `${run.config_name}\n(${run.dispatch_strategy})`,
      shortName: `Run ${index + 1}`,
      completionRate: run.kpis.counts.completion_rate,
      avgWaitTime: run.kpis.timing.avg_wait_time_hours,
      avgTransportTime: run.kpis.timing.avg_transport_time_hours,
      netBenefit: run.kpis.costs.net_benefit,
      roi: run.kpis.costs.roi_percent,
      color: getChartColor(index),
    }));
  }, [completedRuns]);

  // Memoized radar chart data for normalized comparison
  const radarData = useMemo((): RadarDataPoint[] => {
    if (completedRuns.length === 0) return [];

    // Find max values for normalization
    const maxCompletion = Math.max(
      ...completedRuns.map((r) => r.kpis.counts.completion_rate),
    );
    const maxWait = Math.max(
      ...completedRuns.map((r) => r.kpis.timing.avg_wait_time_hours || 1),
    );
    const maxTransport = Math.max(
      ...completedRuns.map((r) => r.kpis.timing.avg_transport_time_hours || 1),
    );
    const maxROI = Math.max(
      ...completedRuns.map((r) => Math.abs(r.kpis.costs.roi_percent)),
    );

    const metrics = [
      "Completion Rate",
      "Wait Time (inv)",
      "Transport (inv)",
      "ROI",
    ];

    return metrics.map((metric) => {
      const dataPoint: RadarDataPoint = { metric };
      completedRuns.forEach((run, index) => {
        const kpis = run.kpis;
        let value = 0;
        switch (metric) {
          case "Completion Rate":
            value =
              maxCompletion > 0
                ? (kpis.counts.completion_rate / maxCompletion) * 100
                : 0;
            break;
          case "Wait Time (inv)":
            // Inverse - lower is better
            value =
              maxWait > 0
                ? ((maxWait - kpis.timing.avg_wait_time_hours) / maxWait) * 100
                : 0;
            break;
          case "Transport (inv)":
            // Inverse - lower is better
            value =
              maxTransport > 0
                ? ((maxTransport - kpis.timing.avg_transport_time_hours) /
                    maxTransport) *
                  100
                : 0;
            break;
          case "ROI":
            value =
              maxROI > 0
                ? (Math.max(0, kpis.costs.roi_percent) / maxROI) * 100
                : 0;
            break;
        }
        dataPoint[`Run ${index + 1}`] = Math.max(0, value);
      });
      return dataPoint;
    });
  }, [completedRuns]);

  if (loading) {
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
        <div>
          <h2 className="text-2xl font-bold text-gray-100">
            Scenario Comparison
          </h2>
          <p className="text-sm text-gray-400 mt-1">
            Run multiple scenarios with different parameters and compare results
          </p>
        </div>
        <div className="flex gap-3">
          <button
            onClick={addScenarioRun}
            disabled={scenarios.length === 0 || running}
            className="px-4 py-2 bg-green-600 hover:bg-green-500 text-white rounded-lg text-sm font-medium transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
          >
            + Add Scenario
          </button>
          <button
            onClick={runAllScenarios}
            disabled={selectedScenarios.length === 0 || running}
            className="px-4 py-2 bg-primary-600 hover:bg-primary-500 text-white rounded-lg text-sm font-medium transition-colors disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2"
          >
            {running ? (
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
                Running...
              </>
            ) : (
              "Run All Scenarios"
            )}
          </button>
        </div>
      </div>

      {/* Error Message */}
      {error && (
        <div className="mb-4 p-3 bg-red-900/30 border border-red-700 rounded-lg text-red-400">
          {error}
        </div>
      )}

      {/* Scenario Selection */}
      {selectedScenarios.length > 0 && (
        <div className="mb-6 space-y-3">
          <h3 className="text-lg font-semibold text-gray-200">
            Selected Scenarios
          </h3>
          {selectedScenarios.map((run, index) => (
            <ScenarioRunRow
              key={run.id}
              run={run}
              index={index}
              scenarios={scenarios}
              onUpdate={updateScenarioRun}
              onRemove={removeScenarioRun}
            />
          ))}
        </div>
      )}

      {/* Results Comparison */}
      {completedRuns.length > 0 && (
        <>
          {/* Summary Table */}
          <ComparisonResultsTable completedRuns={completedRuns} />

          {/* Charts */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <CompletionRateChart data={comparisonData} />
            <RadarComparisonChart
              data={radarData}
              runCount={completedRuns.length}
            />
            <ROIComparisonChart data={comparisonData} />
            <TimingComparisonChart data={comparisonData} />
          </div>

          {/* Export Options */}
          <div className="mt-6 flex justify-end gap-3">
            <button
              onClick={async () => {
                const runIds = completedRuns
                  .filter((r) => r.run_id)
                  .map((r) => r.run_id!);
                if (runIds.length >= 2) {
                  try {
                    await apiClient.downloadComparisonReport(runIds);
                  } catch (err) {
                    console.error("Failed to download comparison report:", err);
                  }
                }
              }}
              disabled={completedRuns.length < 2}
              className="px-4 py-2 bg-purple-600 hover:bg-purple-500 text-white rounded-lg text-sm font-medium transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
            >
              Download Comparison PDF
            </button>
          </div>
        </>
      )}

      {/* Empty State */}
      {selectedScenarios.length === 0 && (
        <div className="text-center py-12 text-gray-400">
          <p className="mb-4">No scenarios selected for comparison.</p>
          <p className="text-sm">
            Click "Add Scenario" to select scenarios and dispatch strategies to
            compare.
          </p>
        </div>
      )}
    </div>
  );
}

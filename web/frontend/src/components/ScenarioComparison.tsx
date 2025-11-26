/**
 * ScenarioComparison component for running and comparing what-if scenarios
 */

import { useState, useEffect, useMemo } from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
  RadarChart,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  Radar,
  Cell,
} from "recharts";
import { apiClient } from "../services/api";
import type {
  ScenarioListItem,
  DispatchStrategy,
  AnalyticsKPIs,
} from "../types";

interface ScenarioRun {
  id: string;
  config_name: string;
  dispatch_strategy: DispatchStrategy;
  run_id?: number;
  status: "pending" | "running" | "completed" | "error";
  kpis?: AnalyticsKPIs;
  error?: string;
}

const DISPATCH_STRATEGIES: { value: DispatchStrategy; label: string }[] = [
  { value: "closest_available", label: "Closest Available" },
  { value: "priority_weighted", label: "Priority Weighted" },
  { value: "load_balancing", label: "Load Balancing" },
];

const COLORS = [
  "#3b82f6", // blue
  "#22c55e", // green
  "#eab308", // yellow
  "#ef4444", // red
  "#8b5cf6", // purple
  "#06b6d4", // cyan
];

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
    (run) => run.status === "completed" && run.kpis,
  );

  const formatCurrency = (value: number): string => {
    return new Intl.NumberFormat("en-US", {
      style: "currency",
      currency: "USD",
      minimumFractionDigits: 0,
      maximumFractionDigits: 0,
    }).format(value);
  };

  const formatDuration = (hours: number): string => {
    if (hours < 1) {
      return `${Math.round(hours * 60)}m`;
    }
    const h = Math.floor(hours);
    const m = Math.round((hours - h) * 60);
    return m > 0 ? `${h}h ${m}m` : `${h}h`;
  };

  // Memoized comparison chart data
  const comparisonData = useMemo(() => {
    return completedRuns.map((run, index) => ({
      name: `${run.config_name}\n(${run.dispatch_strategy})`,
      shortName: `Run ${index + 1}`,
      completionRate: run.kpis?.counts.completion_rate || 0,
      avgWaitTime: run.kpis?.timing.avg_wait_time_hours || 0,
      avgTransportTime: run.kpis?.timing.avg_transport_time_hours || 0,
      netBenefit: run.kpis?.costs.net_benefit || 0,
      roi: run.kpis?.costs.roi_percent || 0,
      color: COLORS[index % COLORS.length],
    }));
  }, [completedRuns]);

  // Memoized radar chart data for normalized comparison
  const radarData = useMemo(() => {
    if (completedRuns.length === 0) return [];

    // Find max values for normalization
    const maxCompletion = Math.max(
      ...completedRuns.map((r) => r.kpis?.counts.completion_rate || 0),
    );
    const maxWait = Math.max(
      ...completedRuns.map((r) => r.kpis?.timing.avg_wait_time_hours || 1),
    );
    const maxTransport = Math.max(
      ...completedRuns.map((r) => r.kpis?.timing.avg_transport_time_hours || 1),
    );
    const maxROI = Math.max(
      ...completedRuns.map((r) => Math.abs(r.kpis?.costs.roi_percent || 0)),
    );

    const metrics = [
      "Completion Rate",
      "Wait Time (inv)",
      "Transport (inv)",
      "ROI",
    ];

    return metrics.map((metric) => {
      const dataPoint: Record<string, string | number> = { metric };
      completedRuns.forEach((run, index) => {
        const kpis = run.kpis!;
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
            <div
              key={run.id}
              className="flex items-center gap-4 bg-gray-700/50 rounded-lg p-3 border border-gray-600"
            >
              <div
                className="w-3 h-3 rounded-full"
                style={{ backgroundColor: COLORS[index % COLORS.length] }}
                role="img"
                aria-label={`Run ${index + 1} color indicator`}
              />
              <span className="text-sm text-gray-400 w-16">
                Run {index + 1}
              </span>
              <select
                value={run.config_name}
                onChange={(e) =>
                  updateScenarioRun(run.id, "config_name", e.target.value)
                }
                disabled={run.status !== "pending"}
                className="flex-1 bg-gray-700 text-gray-100 rounded-lg px-3 py-2 border border-gray-600 focus:outline-none focus:ring-2 focus:ring-primary-500 disabled:opacity-50"
              >
                {scenarios.map((s) => (
                  <option key={s.id} value={s.name}>
                    {s.name}
                  </option>
                ))}
              </select>
              <select
                value={run.dispatch_strategy}
                onChange={(e) =>
                  updateScenarioRun(
                    run.id,
                    "dispatch_strategy",
                    e.target.value as DispatchStrategy,
                  )
                }
                disabled={run.status !== "pending"}
                className="w-48 bg-gray-700 text-gray-100 rounded-lg px-3 py-2 border border-gray-600 focus:outline-none focus:ring-2 focus:ring-primary-500 disabled:opacity-50"
              >
                {DISPATCH_STRATEGIES.map((s) => (
                  <option key={s.value} value={s.value}>
                    {s.label}
                  </option>
                ))}
              </select>
              <div className="w-24 text-center">
                {run.status === "pending" && (
                  <span className="text-gray-400 text-sm">Pending</span>
                )}
                {run.status === "running" && (
                  <span className="text-yellow-400 text-sm flex items-center justify-center gap-1">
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
                        d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"
                      ></path>
                    </svg>
                    Running
                  </span>
                )}
                {run.status === "completed" && (
                  <span className="text-green-400 text-sm">Completed</span>
                )}
                {run.status === "error" && (
                  <span className="text-red-400 text-sm" title={run.error}>
                    Error
                  </span>
                )}
              </div>
              <button
                onClick={() => removeScenarioRun(run.id)}
                disabled={run.status === "running"}
                className="p-2 text-gray-400 hover:text-red-400 transition-colors disabled:opacity-50"
              >
                <svg
                  xmlns="http://www.w3.org/2000/svg"
                  className="h-5 w-5"
                  viewBox="0 0 20 20"
                  fill="currentColor"
                >
                  <path
                    fillRule="evenodd"
                    d="M4.293 4.293a1 1 0 011.414 0L10 8.586l4.293-4.293a1 1 0 111.414 1.414L11.414 10l4.293 4.293a1 1 0 01-1.414 1.414L10 11.414l-4.293 4.293a1 1 0 01-1.414-1.414L8.586 10 4.293 5.707a1 1 0 010-1.414z"
                    clipRule="evenodd"
                  />
                </svg>
              </button>
            </div>
          ))}
        </div>
      )}

      {/* Results Comparison */}
      {completedRuns.length > 0 && (
        <>
          {/* Summary Cards */}
          <div className="mb-6">
            <h3 className="text-lg font-semibold text-gray-200 mb-4">
              Results Summary
            </h3>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-gray-400 border-b border-gray-600">
                    <th className="text-left py-2 px-3">Scenario</th>
                    <th className="text-left py-2 px-3">Strategy</th>
                    <th className="text-right py-2 px-3">Completion</th>
                    <th className="text-right py-2 px-3">Avg Wait</th>
                    <th className="text-right py-2 px-3">Avg Transport</th>
                    <th className="text-right py-2 px-3">Net Benefit</th>
                    <th className="text-right py-2 px-3">ROI</th>
                  </tr>
                </thead>
                <tbody className="text-gray-200">
                  {completedRuns.map((run, index) => {
                    const kpis = run.kpis!;
                    // Find best values for highlighting
                    const bestCompletion = Math.max(
                      ...completedRuns.map(
                        (r) => r.kpis?.counts.completion_rate || 0,
                      ),
                    );
                    const bestWait = Math.min(
                      ...completedRuns.map(
                        (r) => r.kpis?.timing.avg_wait_time_hours || Infinity,
                      ),
                    );
                    const bestTransport = Math.min(
                      ...completedRuns.map(
                        (r) =>
                          r.kpis?.timing.avg_transport_time_hours || Infinity,
                      ),
                    );
                    const bestNetBenefit = Math.max(
                      ...completedRuns.map(
                        (r) => r.kpis?.costs.net_benefit || -Infinity,
                      ),
                    );
                    const bestROI = Math.max(
                      ...completedRuns.map(
                        (r) => r.kpis?.costs.roi_percent || -Infinity,
                      ),
                    );

                    return (
                      <tr key={run.id} className="border-b border-gray-600">
                        <td className="py-2 px-3 flex items-center gap-2">
                          <div
                            className="w-3 h-3 rounded-full"
                            style={{
                              backgroundColor: COLORS[index % COLORS.length],
                            }}
                            role="img"
                            aria-label={`${run.config_name} color indicator`}
                          />
                          {run.config_name}
                        </td>
                        <td className="py-2 px-3">{run.dispatch_strategy}</td>
                        <td
                          className={`text-right py-2 px-3 ${
                            kpis.counts.completion_rate === bestCompletion
                              ? "text-green-400 font-bold"
                              : ""
                          }`}
                        >
                          {kpis.counts.completion_rate}%
                        </td>
                        <td
                          className={`text-right py-2 px-3 ${
                            kpis.timing.avg_wait_time_hours === bestWait
                              ? "text-green-400 font-bold"
                              : ""
                          }`}
                        >
                          {formatDuration(kpis.timing.avg_wait_time_hours)}
                        </td>
                        <td
                          className={`text-right py-2 px-3 ${
                            kpis.timing.avg_transport_time_hours ===
                            bestTransport
                              ? "text-green-400 font-bold"
                              : ""
                          }`}
                        >
                          {formatDuration(kpis.timing.avg_transport_time_hours)}
                        </td>
                        <td
                          className={`text-right py-2 px-3 ${
                            kpis.costs.net_benefit === bestNetBenefit
                              ? "text-green-400 font-bold"
                              : ""
                          }`}
                        >
                          {formatCurrency(kpis.costs.net_benefit)}
                        </td>
                        <td
                          className={`text-right py-2 px-3 ${
                            kpis.costs.roi_percent === bestROI
                              ? "text-green-400 font-bold"
                              : ""
                          }`}
                        >
                          {kpis.costs.roi_percent.toFixed(1)}%
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>

          {/* Charts */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Bar Chart - Key Metrics */}
            <div className="bg-gray-700 rounded-lg p-4 border border-gray-600">
              <h3 className="text-lg font-semibold text-gray-200 mb-4">
                Completion Rate Comparison
              </h3>
              <ResponsiveContainer width="100%" height={250}>
                <BarChart data={comparisonData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#4b5563" />
                  <XAxis dataKey="shortName" stroke="#9ca3af" />
                  <YAxis stroke="#9ca3af" domain={[0, 100]} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#1f2937",
                      border: "1px solid #4b5563",
                      borderRadius: "6px",
                    }}
                    formatter={(value: number) => [
                      `${value}%`,
                      "Completion Rate",
                    ]}
                  />
                  <Bar
                    dataKey="completionRate"
                    name="Completion Rate"
                    radius={[4, 4, 0, 0]}
                  >
                    {comparisonData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.color} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>

            {/* Radar Chart - Normalized Comparison */}
            <div className="bg-gray-700 rounded-lg p-4 border border-gray-600">
              <h3 className="text-lg font-semibold text-gray-200 mb-4">
                Multi-Dimensional Comparison
              </h3>
              <ResponsiveContainer width="100%" height={250}>
                <RadarChart data={radarData}>
                  <PolarGrid stroke="#4b5563" />
                  <PolarAngleAxis
                    dataKey="metric"
                    stroke="#9ca3af"
                    tick={{ fill: "#9ca3af", fontSize: 11 }}
                  />
                  <PolarRadiusAxis
                    angle={30}
                    domain={[0, 100]}
                    stroke="#4b5563"
                    tick={{ fill: "#6b7280", fontSize: 10 }}
                  />
                  {completedRuns.map((run, index) => (
                    <Radar
                      key={run.id}
                      name={`Run ${index + 1}`}
                      dataKey={`Run ${index + 1}`}
                      stroke={COLORS[index % COLORS.length]}
                      fill={COLORS[index % COLORS.length]}
                      fillOpacity={0.2}
                    />
                  ))}
                  <Legend />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#1f2937",
                      border: "1px solid #4b5563",
                      borderRadius: "6px",
                    }}
                  />
                </RadarChart>
              </ResponsiveContainer>
            </div>

            {/* ROI Comparison */}
            <div className="bg-gray-700 rounded-lg p-4 border border-gray-600">
              <h3 className="text-lg font-semibold text-gray-200 mb-4">
                ROI Comparison
              </h3>
              <ResponsiveContainer width="100%" height={250}>
                <BarChart data={comparisonData} layout="vertical">
                  <CartesianGrid strokeDasharray="3 3" stroke="#4b5563" />
                  <XAxis
                    type="number"
                    stroke="#9ca3af"
                    tickFormatter={(v) => `${v}%`}
                  />
                  <YAxis
                    type="category"
                    dataKey="shortName"
                    stroke="#9ca3af"
                    width={60}
                  />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#1f2937",
                      border: "1px solid #4b5563",
                      borderRadius: "6px",
                    }}
                    formatter={(value: number) => [
                      `${value.toFixed(1)}%`,
                      "ROI",
                    ]}
                  />
                  <Bar dataKey="roi" name="ROI" radius={[0, 4, 4, 0]}>
                    {comparisonData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.color} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>

            {/* Timing Comparison */}
            <div className="bg-gray-700 rounded-lg p-4 border border-gray-600">
              <h3 className="text-lg font-semibold text-gray-200 mb-4">
                Timing Metrics
              </h3>
              <ResponsiveContainer width="100%" height={250}>
                <BarChart data={comparisonData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#4b5563" />
                  <XAxis dataKey="shortName" stroke="#9ca3af" />
                  <YAxis stroke="#9ca3af" tickFormatter={(v) => `${v}h`} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#1f2937",
                      border: "1px solid #4b5563",
                      borderRadius: "6px",
                    }}
                    formatter={(value: number) => [formatDuration(value), ""]}
                  />
                  <Legend />
                  <Bar
                    dataKey="avgWaitTime"
                    name="Avg Wait"
                    fill="#eab308"
                    radius={[4, 4, 0, 0]}
                  />
                  <Bar
                    dataKey="avgTransportTime"
                    name="Avg Transport"
                    fill="#06b6d4"
                    radius={[4, 4, 0, 0]}
                  />
                </BarChart>
              </ResponsiveContainer>
            </div>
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

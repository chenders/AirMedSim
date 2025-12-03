import { useState, useEffect } from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
} from "recharts";
import { apiClient } from "../services/api";
import type { AnalyticsKPIs, AnalyticsSummaryRun } from "../types";
import { COLORS, PRIORITY_COLORS } from "../constants/colors";
import { formatCurrency, formatDuration } from "../utils/formatters";

interface AnalyticsDashboardProps {
  runId?: number;
  onRunSelect?: (runId: number | null) => void;
}

/**
 * Comprehensive analytics dashboard with KPIs, cost analysis, and comparisons
 */
export function AnalyticsDashboard({
  runId,
  onRunSelect,
}: AnalyticsDashboardProps) {
  const [kpis, setKpis] = useState<AnalyticsKPIs | null>(null);
  const [summaryRuns, setSummaryRuns] = useState<AnalyticsSummaryRun[]>([]);
  const [selectedRunId, setSelectedRunId] = useState<number | null>(
    runId || null,
  );
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Sync selectedRunId with prop when it changes
  useEffect(() => {
    if (runId !== undefined) {
      setSelectedRunId(runId);
    }
  }, [runId]);

  // Handle run selection - update local state and notify parent
  const handleRunSelect = (newRunId: number | null) => {
    setSelectedRunId(newRunId);
    if (onRunSelect) {
      onRunSelect(newRunId);
    }
  };

  // Load summary runs on mount
  useEffect(() => {
    const loadSummary = async () => {
      try {
        const data = await apiClient.getAnalyticsSummary(20);
        setSummaryRuns(data.runs);
        // Only auto-select first run if no runId was provided via URL
        if (runId === undefined && !selectedRunId && data.runs.length > 0) {
          handleRunSelect(data.runs[0].run_id);
        }
      } catch (err) {
        console.error("Failed to load summary:", err);
      }
    };
    loadSummary();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Load KPIs when run ID changes
  useEffect(() => {
    if (!selectedRunId) {
      setLoading(false);
      return;
    }

    const loadKPIs = async () => {
      setLoading(true);
      setError(null);
      try {
        const data = await apiClient.getAnalyticsKPIs(selectedRunId);
        setKpis(data);
      } catch (err) {
        setError("Failed to load analytics");
        console.error(err);
      } finally {
        setLoading(false);
      }
    };
    loadKPIs();
  }, [selectedRunId]);

  const [exportingPdf, setExportingPdf] = useState<string | null>(null);

  const handleExport = async (format: "json" | "csv") => {
    if (!selectedRunId) return;
    try {
      const response = await apiClient.exportAnalytics(selectedRunId, format);
      const blob = new Blob(
        [
          typeof response.data === "string"
            ? response.data
            : JSON.stringify(response.data, null, 2),
        ],
        {
          type: format === "csv" ? "text/csv" : "application/json",
        },
      );
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = response.filename;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      console.error("Export failed:", err);
    }
  };

  const handlePdfExport = async (type: "executive" | "detailed") => {
    if (!selectedRunId) return;
    setExportingPdf(type);
    try {
      if (type === "executive") {
        await apiClient.downloadExecutiveReport(selectedRunId);
      } else {
        await apiClient.downloadDetailedReport(selectedRunId);
      }
    } catch (err) {
      console.error("PDF export failed:", err);
      alert("Failed to generate PDF report. Please try again.");
    } finally {
      setExportingPdf(null);
    }
  };

  const handleComparisonExport = async () => {
    const selectedIds = summaryRuns.slice(0, 5).map((r) => r.run_id);
    if (selectedIds.length < 2) {
      alert("Need at least 2 runs for comparison report");
      return;
    }
    setExportingPdf("comparison");
    try {
      await apiClient.downloadComparisonReport(selectedIds);
    } catch (err) {
      console.error("Comparison PDF export failed:", err);
      alert("Failed to generate comparison report. Please try again.");
    } finally {
      setExportingPdf(null);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-500"></div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-red-900/20 border border-red-500 rounded-lg p-4 text-red-400">
        {error}
      </div>
    );
  }

  // Prepare chart data
  const priorityData = kpis
    ? [
        {
          name: "Critical",
          value: kpis.priority_breakdown.critical,
          color: PRIORITY_COLORS.critical,
        },
        {
          name: "Urgent",
          value: kpis.priority_breakdown.urgent,
          color: PRIORITY_COLORS.urgent,
        },
        {
          name: "Stable",
          value: kpis.priority_breakdown.stable,
          color: PRIORITY_COLORS.stable,
        },
      ]
    : [];

  const costData = kpis
    ? [
        {
          name: "Total Costs",
          value: kpis.costs.total_costs,
          fill: COLORS.danger,
        },
        {
          name: "Total Benefits",
          value: kpis.costs.total_benefits,
          fill: COLORS.success,
        },
        {
          name: "Net Benefit",
          value: kpis.costs.net_benefit,
          fill: COLORS.primary,
        },
      ]
    : [];

  return (
    <div className="bg-gray-800 rounded-xl p-6 shadow-lg border border-gray-700">
      {/* Header */}
      <div className="flex justify-between items-center mb-6 flex-wrap gap-4">
        <h2 className="text-2xl font-bold text-gray-100">
          Analytics Dashboard
        </h2>
        <div className="flex items-center gap-4">
          <select
            value={selectedRunId || ""}
            onChange={(e) => handleRunSelect(Number(e.target.value) || null)}
            className="bg-gray-700 text-gray-100 rounded-lg px-4 py-2 border border-gray-600 focus:outline-none focus:ring-2 focus:ring-primary-500"
          >
            <option value="">Select a run...</option>
            {summaryRuns.map((run) => (
              <option key={run.run_id} value={run.run_id}>
                Run #{run.run_id} - {run.dispatch_strategy} (
                {new Date(run.created_at).toLocaleDateString()})
              </option>
            ))}
          </select>
          <div className="flex gap-2 flex-wrap">
            <button
              onClick={() => handleExport("json")}
              disabled={!selectedRunId}
              className="px-3 py-2 bg-gray-700 hover:bg-gray-600 text-gray-200 rounded-lg text-sm disabled:opacity-50 disabled:cursor-not-allowed"
            >
              Export JSON
            </button>
            <button
              onClick={() => handleExport("csv")}
              disabled={!selectedRunId}
              className="px-3 py-2 bg-gray-700 hover:bg-gray-600 text-gray-200 rounded-lg text-sm disabled:opacity-50 disabled:cursor-not-allowed"
            >
              Export CSV
            </button>
            <button
              onClick={() => handlePdfExport("executive")}
              disabled={!selectedRunId || exportingPdf !== null}
              className="px-3 py-2 bg-blue-600 hover:bg-blue-500 text-white rounded-lg text-sm disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {exportingPdf === "executive" ? "Generating..." : "PDF Summary"}
            </button>
            <button
              onClick={() => handlePdfExport("detailed")}
              disabled={!selectedRunId || exportingPdf !== null}
              className="px-3 py-2 bg-blue-600 hover:bg-blue-500 text-white rounded-lg text-sm disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {exportingPdf === "detailed" ? "Generating..." : "PDF Detailed"}
            </button>
            <button
              onClick={handleComparisonExport}
              disabled={summaryRuns.length < 2 || exportingPdf !== null}
              className="px-3 py-2 bg-purple-600 hover:bg-purple-500 text-white rounded-lg text-sm disabled:opacity-50 disabled:cursor-not-allowed"
              title="Compare up to 5 most recent runs"
            >
              {exportingPdf === "comparison"
                ? "Generating..."
                : "PDF Comparison"}
            </button>
          </div>
        </div>
      </div>

      {!kpis ? (
        <div className="text-center text-gray-400 py-12">
          Select a simulation run to view analytics
        </div>
      ) : (
        <>
          {/* KPI Cards Grid - responsive from single column to 6 */}
          <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3 md:gap-4 mb-6 md:mb-8">
            {/* Completion Rate */}
            <div className="bg-gradient-to-br from-green-600 to-green-700 rounded-lg p-4 text-white">
              <div className="text-3xl font-bold">
                {kpis.counts.completion_rate}%
              </div>
              <div className="text-sm opacity-90">Completion Rate</div>
              <div className="text-xs opacity-75 mt-1">
                {kpis.counts.completed} / {kpis.counts.total_requests}
              </div>
            </div>

            {/* P95 Wait Time */}
            <div className="bg-gradient-to-br from-yellow-600 to-yellow-700 rounded-lg p-4 text-white">
              <div className="text-3xl font-bold">
                {formatDuration(kpis.timing.p95_wait_time_hours)}
              </div>
              <div className="text-sm opacity-90">P95 Wait Time</div>
              <div className="text-xs opacity-75 mt-1">
                Avg: {formatDuration(kpis.timing.avg_wait_time_hours)}
              </div>
            </div>

            {/* P95 Transport Time */}
            <div className="bg-gradient-to-br from-cyan-600 to-cyan-700 rounded-lg p-4 text-white">
              <div className="text-3xl font-bold">
                {formatDuration(kpis.timing.p95_transport_time_hours)}
              </div>
              <div className="text-sm opacity-90">P95 Transport</div>
              <div className="text-xs opacity-75 mt-1">
                Avg: {formatDuration(kpis.timing.avg_transport_time_hours)}
              </div>
            </div>

            {/* Cost per Transfer */}
            <div className="bg-gradient-to-br from-purple-600 to-purple-700 rounded-lg p-4 text-white">
              <div className="text-3xl font-bold">
                {formatCurrency(kpis.costs.cost_per_transfer)}
              </div>
              <div className="text-sm opacity-90">Cost/Transfer</div>
              <div className="text-xs opacity-75 mt-1">
                Total: {formatCurrency(kpis.costs.total_costs)}
              </div>
            </div>

            {/* Net Benefit */}
            <div
              className={`bg-gradient-to-br ${kpis.costs.net_benefit >= 0 ? "from-green-600 to-green-700" : "from-red-600 to-red-700"} rounded-lg p-4 text-white`}
            >
              <div className="text-3xl font-bold">
                {formatCurrency(kpis.costs.net_benefit)}
              </div>
              <div className="text-sm opacity-90">Net Benefit</div>
              <div className="text-xs opacity-75 mt-1">
                ROI: {kpis.costs.roi_percent.toFixed(1)}%
              </div>
            </div>

            {/* Refused */}
            <div className="bg-gradient-to-br from-red-600 to-red-700 rounded-lg p-4 text-white">
              <div className="text-3xl font-bold">{kpis.counts.refused}</div>
              <div className="text-sm opacity-90">Refused</div>
              <div className="text-xs opacity-75 mt-1">
                {kpis.counts.total_requests > 0
                  ? (
                      (kpis.counts.refused / kpis.counts.total_requests) *
                      100
                    ).toFixed(1)
                  : "0.0"}
                % of requests
              </div>
            </div>
          </div>

          {/* Charts Row */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
            {/* Priority Breakdown Pie Chart */}
            <div className="bg-gray-700 rounded-lg p-4 border border-gray-600">
              <h3 className="text-lg font-semibold text-gray-200 mb-4">
                Priority Breakdown
              </h3>
              <ResponsiveContainer width="100%" height={250}>
                <PieChart>
                  <Pie
                    data={priorityData}
                    cx="50%"
                    cy="50%"
                    innerRadius={60}
                    outerRadius={100}
                    paddingAngle={2}
                    dataKey="value"
                    label={({ name, percent }) =>
                      `${name} ${(percent * 100).toFixed(0)}%`
                    }
                  >
                    {priorityData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#1f2937",
                      border: "1px solid #4b5563",
                      borderRadius: "6px",
                    }}
                  />
                </PieChart>
              </ResponsiveContainer>
            </div>

            {/* Cost/Benefit Bar Chart */}
            <div className="bg-gray-700 rounded-lg p-4 border border-gray-600">
              <h3 className="text-lg font-semibold text-gray-200 mb-4">
                Cost Analysis
              </h3>
              <ResponsiveContainer width="100%" height={250}>
                <BarChart data={costData} layout="vertical">
                  <CartesianGrid strokeDasharray="3 3" stroke="#4b5563" />
                  <XAxis
                    type="number"
                    tickFormatter={(v) => formatCurrency(v)}
                    stroke="#9ca3af"
                  />
                  <YAxis
                    type="category"
                    dataKey="name"
                    stroke="#9ca3af"
                    width={100}
                  />
                  <Tooltip
                    formatter={(value: number) => formatCurrency(value)}
                    contentStyle={{
                      backgroundColor: "#1f2937",
                      border: "1px solid #4b5563",
                      borderRadius: "6px",
                    }}
                  />
                  <Bar dataKey="value" radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Timing Details Table */}
          <div className="bg-gray-700 rounded-lg p-4 border border-gray-600">
            <h3 className="text-lg font-semibold text-gray-200 mb-4">
              Timing Metrics
            </h3>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-gray-400 border-b border-gray-600">
                    <th className="text-left py-2 px-3">Metric</th>
                    <th className="text-right py-2 px-3">Average</th>
                    <th className="text-right py-2 px-3">Median</th>
                    <th className="text-right py-2 px-3">P95</th>
                  </tr>
                </thead>
                <tbody className="text-gray-200">
                  <tr className="border-b border-gray-600">
                    <td className="py-2 px-3">Wait Time</td>
                    <td className="text-right py-2 px-3">
                      {formatDuration(kpis.timing.avg_wait_time_hours)}
                    </td>
                    <td className="text-right py-2 px-3">
                      {formatDuration(kpis.timing.median_wait_time_hours)}
                    </td>
                    <td className="text-right py-2 px-3">
                      {formatDuration(kpis.timing.p95_wait_time_hours)}
                    </td>
                  </tr>
                  <tr className="border-b border-gray-600">
                    <td className="py-2 px-3">Transport Time</td>
                    <td className="text-right py-2 px-3">
                      {formatDuration(kpis.timing.avg_transport_time_hours)}
                    </td>
                    <td className="text-right py-2 px-3">
                      {formatDuration(kpis.timing.median_transport_time_hours)}
                    </td>
                    <td className="text-right py-2 px-3">
                      {formatDuration(kpis.timing.p95_transport_time_hours)}
                    </td>
                  </tr>
                  <tr>
                    <td className="py-2 px-3">Total Time</td>
                    <td className="text-right py-2 px-3">
                      {formatDuration(
                        kpis.timing.avg_wait_time_hours +
                          kpis.timing.avg_transport_time_hours,
                      )}
                    </td>
                    <td className="text-right py-2 px-3">
                      {formatDuration(
                        kpis.timing.median_wait_time_hours +
                          kpis.timing.median_transport_time_hours,
                      )}
                    </td>
                    <td className="text-right py-2 px-3">
                      {formatDuration(kpis.timing.p95_total_time_hours)}
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}

      {/* Run Comparison Table */}
      {summaryRuns.length > 0 && (
        <div className="mt-8 bg-gray-700 rounded-lg p-4 border border-gray-600">
          <h3 className="text-lg font-semibold text-gray-200 mb-4">
            Recent Simulation Runs
          </h3>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-gray-400 border-b border-gray-600">
                  <th className="text-left py-2 px-3">Run</th>
                  <th className="text-left py-2 px-3">Strategy</th>
                  <th className="text-right py-2 px-3">Completed</th>
                  <th className="text-right py-2 px-3">Rate</th>
                  <th className="text-right py-2 px-3">Avg Wait</th>
                  <th className="text-right py-2 px-3">Avg Transport</th>
                  <th className="text-left py-2 px-3">Date</th>
                </tr>
              </thead>
              <tbody className="text-gray-200">
                {summaryRuns.slice(0, 10).map((run) => (
                  <tr
                    key={run.run_id}
                    className={`border-b border-gray-600 cursor-pointer hover:bg-gray-600 ${
                      selectedRunId === run.run_id ? "bg-gray-600" : ""
                    }`}
                    onClick={() => handleRunSelect(run.run_id)}
                  >
                    <td className="py-2 px-3">#{run.run_id}</td>
                    <td className="py-2 px-3">{run.dispatch_strategy}</td>
                    <td className="text-right py-2 px-3">
                      {run.completed} / {run.total_requests}
                    </td>
                    <td className="text-right py-2 px-3">
                      {run.completion_rate}%
                    </td>
                    <td className="text-right py-2 px-3">
                      {formatDuration(run.avg_wait_time_hours)}
                    </td>
                    <td className="text-right py-2 px-3">
                      {formatDuration(run.avg_transport_time_hours)}
                    </td>
                    <td className="py-2 px-3">
                      {new Date(run.created_at).toLocaleDateString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}

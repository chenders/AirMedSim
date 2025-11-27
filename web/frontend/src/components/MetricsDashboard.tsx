import { useState, useEffect } from "react";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from "recharts";
import type { SimulationMetrics, TimeSeriesDataPoint } from "../types";

interface MetricsDashboardProps {
  metrics: SimulationMetrics;
  currentTime: number;
}

type ViewMode = "standard" | "compact";

const STORAGE_KEY = "metrics-dashboard-view-mode";

/**
 * Load view mode preference from localStorage
 */
function loadViewMode(): ViewMode {
  try {
    const saved = localStorage.getItem(STORAGE_KEY);
    if (saved === "standard" || saved === "compact") {
      return saved;
    }
  } catch {
    // localStorage might not be available
  }
  return "standard";
}

/**
 * Save view mode preference to localStorage
 */
function saveViewMode(mode: ViewMode): void {
  try {
    localStorage.setItem(STORAGE_KEY, mode);
  } catch {
    // localStorage might not be available
  }
}

/**
 * Format time in hours to string (e.g., "24h")
 */
function formatTime(hours: number): string {
  const h = Math.floor(hours);
  return `${h}h`;
}

/**
 * Format duration in hours to human-readable string
 */
function formatDuration(hours: number): string {
  const h = Math.floor(hours);
  const m = Math.floor((hours - h) * 60);
  if (h === 0) return `${m}m`;
  if (m === 0) return `${h}h`;
  return `${h}h ${m}m`;
}

/**
 * Compact inline metric component for ultra-compact view
 */
function CompactMetric({
  icon,
  value,
  label,
  colorClass,
}: {
  icon: string;
  value: string | number;
  label: string;
  colorClass: string;
}) {
  return (
    <div
      className={`flex-1 ${colorClass} rounded px-2 py-1.5 border text-white min-w-0`}
      data-testid={`metric-${label.toLowerCase().replace(/\s+/g, "-")}`}
    >
      <div className="flex items-center gap-1.5">
        <span className="text-sm flex-shrink-0">{icon}</span>
        <span
          className="text-base font-bold tabular-nums truncate"
          data-testid="metric-value"
        >
          {value}
        </span>
      </div>
      <div className="text-[10px] uppercase tracking-wide opacity-80 truncate">
        {label}
      </div>
    </div>
  );
}

/**
 * Mini sparkline chart for compact view
 */
function MiniSparkline({
  data,
  label,
  color,
}: {
  data: TimeSeriesDataPoint[];
  label: string;
  color: string;
}) {
  const latestValue = data.length > 0 ? data[data.length - 1]?.value : 0;

  return (
    <div className="bg-gray-800/50 rounded p-2 border border-gray-600/50">
      <div className="flex justify-between items-center mb-1">
        <span className="text-[10px] text-gray-400 uppercase">{label}</span>
        <span className="text-xs font-medium" style={{ color }}>
          {formatDuration(latestValue || 0)}
        </span>
      </div>
      <ResponsiveContainer width="100%" height={40}>
        <LineChart data={data}>
          <Line
            type="monotone"
            dataKey="value"
            stroke={color}
            strokeWidth={1.5}
            dot={false}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}

/**
 * MetricsDashboard component displays real-time simulation metrics
 * Supports two view modes: Standard (tighter spacing) and Compact (ultra-compact with sparklines)
 */
export function MetricsDashboard({
  metrics,
  currentTime,
}: MetricsDashboardProps) {
  const [viewMode, setViewMode] = useState<ViewMode>(loadViewMode);

  // Save preference when changed
  useEffect(() => {
    saveViewMode(viewMode);
  }, [viewMode]);

  const toggleView = () => {
    setViewMode((prev) => (prev === "standard" ? "compact" : "standard"));
  };

  // Compact view (Option B)
  if (viewMode === "compact") {
    return (
      <div
        className="bg-gray-700 rounded-lg p-3 shadow-lg border border-gray-600"
        data-testid="metrics-dashboard"
      >
        {/* Header row */}
        <div className="flex justify-between items-center mb-3">
          <h3 className="text-sm font-semibold text-gray-100">Metrics</h3>
          <div className="flex items-center gap-2">
            <span
              className="bg-primary-600/80 text-white px-2 py-0.5 rounded text-xs"
              data-testid="current-time"
            >
              Time: {formatTime(currentTime)}
            </span>
            <button
              onClick={toggleView}
              className="text-gray-400 hover:text-gray-200 p-1 rounded hover:bg-gray-600 transition-colors"
              title="Switch to standard view"
            >
              <svg
                className="w-4 h-4"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M4 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2V6zM14 6a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2V6zM4 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2H6a2 2 0 01-2-2v-2zM14 16a2 2 0 012-2h2a2 2 0 012 2v2a2 2 0 01-2 2h-2a2 2 0 01-2-2v-2z"
                />
              </svg>
            </button>
          </div>
        </div>

        {/* Metrics row - all 4 inline */}
        <div className="flex gap-2 mb-3" data-testid="metrics-grid">
          <CompactMetric
            icon="🚁"
            value={metrics.activeTransfers}
            label="Active"
            colorClass="bg-primary-600/80 border-primary-500/50"
          />
          <CompactMetric
            icon="✓"
            value={metrics.completedTransfers}
            label="Done"
            colorClass="bg-green-600/80 border-green-500/50"
          />
          <CompactMetric
            icon="⏱"
            value={formatDuration(metrics.averageWaitTime)}
            label="Wait"
            colorClass="bg-yellow-600/80 border-yellow-500/50"
          />
          <CompactMetric
            icon="🚑"
            value={formatDuration(metrics.averageTransportTime)}
            label="Transport"
            colorClass="bg-cyan-600/80 border-cyan-500/50"
          />
        </div>

        {/* Sparklines row - side by side */}
        {(metrics.waitTimeSeries.length > 0 ||
          metrics.transportTimeSeries.length > 0) && (
          <div className="grid grid-cols-2 gap-2">
            {metrics.waitTimeSeries.length > 0 && (
              <MiniSparkline
                data={metrics.waitTimeSeries}
                label="Wait Time"
                color="#ef4444"
              />
            )}
            {metrics.transportTimeSeries.length > 0 && (
              <MiniSparkline
                data={metrics.transportTimeSeries}
                label="Transport"
                color="#06b6d4"
              />
            )}
          </div>
        )}
      </div>
    );
  }

  // Standard view (Option A - tighter spacing)
  return (
    <div
      className="bg-gray-700 rounded-lg p-4 shadow-lg border border-gray-600"
      data-testid="metrics-dashboard"
    >
      <div className="flex justify-between items-center mb-3 pb-2 border-b border-gray-600 md:flex-col md:items-start md:gap-2">
        <h3 className="m-0 text-gray-100 text-lg md:text-base">
          Simulation Metrics
        </h3>
        <div className="flex items-center gap-2">
          <span
            className="bg-primary-600 text-white px-3 py-1 rounded-full font-semibold text-xs"
            data-testid="current-time"
          >
            Time: {formatTime(currentTime)}
          </span>
          <button
            onClick={toggleView}
            className="text-gray-400 hover:text-gray-200 p-1 rounded hover:bg-gray-600 transition-colors"
            title="Switch to compact view"
          >
            <svg
              className="w-4 h-4"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M4 6h16M4 12h16M4 18h16"
              />
            </svg>
          </button>
        </div>
      </div>

      <div
        className="grid grid-cols-[repeat(auto-fit,minmax(140px,1fr))] gap-3 mb-4 md:grid-cols-2"
        data-testid="metrics-grid"
      >
        <div
          className="bg-primary-600 rounded-md p-3 flex items-center gap-3 transition-all duration-200 ease-in-out hover:-translate-y-0.5 hover:shadow-lg text-white border border-primary-500"
          data-testid="metric-active-transfers"
        >
          <div className="text-2xl leading-none opacity-90">🚁</div>
          <div className="flex-1 min-w-0">
            <div
              className="text-xl font-bold leading-tight"
              data-testid="metric-value"
            >
              {metrics.activeTransfers}
            </div>
            <div className="text-xs opacity-90 font-medium uppercase tracking-wide">
              Active
            </div>
          </div>
        </div>

        <div
          className="bg-green-600 rounded-md p-3 flex items-center gap-3 transition-all duration-200 ease-in-out hover:-translate-y-0.5 hover:shadow-lg text-white border border-green-500"
          data-testid="metric-completed"
        >
          <div className="text-2xl leading-none opacity-90">✓</div>
          <div className="flex-1 min-w-0">
            <div
              className="text-xl font-bold leading-tight"
              data-testid="metric-value"
            >
              {metrics.completedTransfers}
            </div>
            <div className="text-xs opacity-90 font-medium uppercase tracking-wide">
              Completed
            </div>
          </div>
        </div>

        <div
          className="bg-yellow-600 rounded-md p-3 flex items-center gap-3 transition-all duration-200 ease-in-out hover:-translate-y-0.5 hover:shadow-lg text-white border border-yellow-500"
          data-testid="metric-wait-time"
        >
          <div className="text-2xl leading-none opacity-90">⏱</div>
          <div className="flex-1 min-w-0">
            <div
              className="text-xl font-bold leading-tight"
              data-testid="metric-value"
            >
              {formatDuration(metrics.averageWaitTime)}
            </div>
            <div className="text-xs opacity-90 font-medium uppercase tracking-wide">
              Avg Wait
            </div>
          </div>
        </div>

        <div
          className="bg-cyan-600 rounded-md p-3 flex items-center gap-3 transition-all duration-200 ease-in-out hover:-translate-y-0.5 hover:shadow-lg text-white border border-cyan-500"
          data-testid="metric-transport-time"
        >
          <div className="text-2xl leading-none opacity-90">🚑</div>
          <div className="flex-1 min-w-0">
            <div
              className="text-xl font-bold leading-tight"
              data-testid="metric-value"
            >
              {formatDuration(metrics.averageTransportTime)}
            </div>
            <div className="text-xs opacity-90 font-medium uppercase tracking-wide">
              Avg Transport
            </div>
          </div>
        </div>
      </div>

      {metrics.waitTimeSeries.length > 0 && (
        <div className="mt-4 p-3 bg-gray-800 rounded-md border border-gray-600">
          <h4 className="m-0 mb-2 text-gray-200 text-sm font-semibold">
            Wait Time Over Time
          </h4>
          <ResponsiveContainer width="100%" height={120}>
            <LineChart
              data={metrics.waitTimeSeries}
              margin={{ top: 5, right: 20, left: 10, bottom: 5 }}
            >
              <CartesianGrid strokeDasharray="3 3" stroke="#4b5563" />
              <XAxis
                dataKey="time"
                tickFormatter={formatTime}
                stroke="#9ca3af"
                style={{ fontSize: "0.7rem" }}
              />
              <YAxis
                stroke="#9ca3af"
                style={{ fontSize: "0.7rem" }}
                tickFormatter={(value) => `${Math.round(value * 60)}m`}
                width={35}
              />
              <Tooltip
                formatter={(value: number) => [
                  formatDuration(value),
                  "Wait Time",
                ]}
                labelFormatter={(label) =>
                  `Time: ${formatTime(label as number)}`
                }
                contentStyle={{
                  backgroundColor: "#1f2937",
                  border: "1px solid #4b5563",
                  borderRadius: "6px",
                  fontSize: "0.8rem",
                  color: "#f3f4f6",
                }}
              />
              <Legend wrapperStyle={{ fontSize: "0.7rem" }} />
              <Line
                type="monotone"
                dataKey="value"
                stroke="#ef4444"
                strokeWidth={2}
                dot={false}
                name="Wait Time"
                animationDuration={300}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      )}

      {metrics.transportTimeSeries.length > 0 && (
        <div className="mt-4 p-3 bg-gray-800 rounded-md border border-gray-600">
          <h4 className="m-0 mb-2 text-gray-200 text-sm font-semibold">
            Transport Time Over Time
          </h4>
          <ResponsiveContainer width="100%" height={120}>
            <LineChart
              data={metrics.transportTimeSeries}
              margin={{ top: 5, right: 20, left: 10, bottom: 5 }}
            >
              <CartesianGrid strokeDasharray="3 3" stroke="#4b5563" />
              <XAxis
                dataKey="time"
                tickFormatter={formatTime}
                stroke="#9ca3af"
                style={{ fontSize: "0.7rem" }}
              />
              <YAxis
                stroke="#9ca3af"
                style={{ fontSize: "0.7rem" }}
                tickFormatter={(value) => `${Math.round(value * 60)}m`}
                width={35}
              />
              <Tooltip
                formatter={(value: number) => [
                  formatDuration(value),
                  "Transport Time",
                ]}
                labelFormatter={(label) =>
                  `Time: ${formatTime(label as number)}`
                }
                contentStyle={{
                  backgroundColor: "#1f2937",
                  border: "1px solid #4b5563",
                  borderRadius: "6px",
                  fontSize: "0.8rem",
                  color: "#f3f4f6",
                }}
              />
              <Legend wrapperStyle={{ fontSize: "0.7rem" }} />
              <Line
                type="monotone"
                dataKey="value"
                stroke="#06b6d4"
                strokeWidth={2}
                dot={false}
                name="Transport Time"
                animationDuration={300}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      )}
    </div>
  );
}

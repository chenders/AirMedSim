import { LineChart, Line, ResponsiveContainer } from "recharts";
import type { SimulationMetrics, TimeSeriesDataPoint } from "../types";
import { formatDuration, formatTime } from "../utils/formatters";

interface MetricsDashboardProps {
  metrics: SimulationMetrics;
  currentTime: number;
}

/**
 * Compact inline metric component for ultra-compact view
 */
function CompactMetric({
  value,
  label,
  colorClass,
  testId,
}: {
  value: string | number;
  label: string;
  colorClass: string;
  testId: string;
}) {
  return (
    <div
      className={`flex-1 ${colorClass} rounded px-2 py-1.5 border text-white min-w-0`}
      data-testid={testId}
      title={label}
    >
      <span
        className="text-base font-bold tabular-nums truncate block"
        data-testid="metric-value"
      >
        {value}
      </span>
      <div
        className="text-[10px] uppercase tracking-wide opacity-80 truncate"
        title={label}
      >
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
 * Uses compact view with inline metrics and mini sparklines
 */
export function MetricsDashboard({
  metrics,
  currentTime,
}: MetricsDashboardProps) {
  return (
    <div
      className="bg-gray-700 rounded-lg p-3 shadow-lg border border-gray-600"
      data-testid="metrics-dashboard"
    >
      {/* Header row */}
      <div className="flex justify-between items-center mb-3">
        <h3 className="text-sm font-semibold text-gray-100">Metrics</h3>
        <span
          className="bg-primary-600/80 text-white px-2 py-0.5 rounded text-xs"
          data-testid="current-time"
        >
          Time: {formatTime(currentTime)}
        </span>
      </div>

      {/* Metrics row - wraps on narrow widths */}
      <div className="flex flex-wrap gap-2 mb-3" data-testid="metrics-grid">
        <CompactMetric
          value={metrics.activeTransfers}
          label="Active Transfers"
          colorClass="bg-primary-600/80 border-primary-500/50"
          testId="metric-active-transfers"
        />
        <CompactMetric
          value={metrics.completedTransfers}
          label="Completed"
          colorClass="bg-green-600/80 border-green-500/50"
          testId="metric-completed"
        />
        <CompactMetric
          value={formatDuration(metrics.averageWaitTime)}
          label="Avg Wait Time"
          colorClass="bg-yellow-600/80 border-yellow-500/50"
          testId="metric-wait-time"
        />
        <CompactMetric
          value={formatDuration(metrics.averageTransportTime)}
          label="Avg Transport"
          colorClass="bg-cyan-600/80 border-cyan-500/50"
          testId="metric-transport-time"
        />
      </div>

      {/* Sparklines row - wraps on narrow widths */}
      {(metrics.waitTimeSeries.length > 0 ||
        metrics.transportTimeSeries.length > 0) && (
        <div className="flex flex-wrap gap-2 [&>*]:flex-1 [&>*]:min-w-[120px]">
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

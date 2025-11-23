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
import type { SimulationMetrics } from "../types";

interface MetricsDashboardProps {
  metrics: SimulationMetrics;
  currentTime: number;
}

/**
 * MetricsDashboard component displays real-time simulation metrics
 * Shows key statistics and time series charts
 */
export function MetricsDashboard({
  metrics,
  currentTime,
}: MetricsDashboardProps) {
  const formatTime = (hours: number): string => {
    const h = Math.floor(hours);
    return `${h}h`;
  };

  const formatDuration = (hours: number): string => {
    const h = Math.floor(hours);
    const m = Math.floor((hours - h) * 60);
    if (h === 0) return `${m}m`;
    if (m === 0) return `${h}h`;
    return `${h}h ${m}m`;
  };

  return (
    <div
      className="bg-gray-700 rounded-xl p-6 shadow-lg border border-gray-600"
      data-testid="metrics-dashboard"
    >
      <div className="flex justify-between items-center mb-6 pb-4 border-b-2 border-gray-600 md:flex-col md:items-start md:gap-3">
        <h3 className="m-0 text-gray-100 text-2xl md:text-xl">
          Simulation Metrics
        </h3>
        <span
          className="bg-primary-600 text-white px-4 py-2 rounded-full font-semibold text-sm"
          data-testid="current-time"
        >
          Time: {formatTime(currentTime)}
        </span>
      </div>

      <div
        className="grid grid-cols-[repeat(auto-fit,minmax(200px,1fr))] gap-4 mb-8 md:grid-cols-1"
        data-testid="metrics-grid"
      >
        <div
          className="bg-primary-600 rounded-lg p-5 flex items-center gap-4 transition-all duration-200 ease-in-out hover:-translate-y-0.5 hover:shadow-lg text-white border border-primary-500"
          data-testid="metric-active-transfers"
        >
          <div className="text-[2.5rem] leading-none opacity-90">🚁</div>
          <div className="flex-1">
            <div
              className="text-[1.75rem] font-bold leading-tight mb-1"
              data-testid="metric-value"
            >
              {metrics.activeTransfers}
            </div>
            <div className="text-[0.85rem] opacity-90 font-medium uppercase tracking-wide">
              Active Transfers
            </div>
          </div>
        </div>

        <div
          className="bg-green-600 rounded-lg p-5 flex items-center gap-4 transition-all duration-200 ease-in-out hover:-translate-y-0.5 hover:shadow-lg text-white border border-green-500"
          data-testid="metric-completed"
        >
          <div className="text-[2.5rem] leading-none opacity-90">✓</div>
          <div className="flex-1">
            <div
              className="text-[1.75rem] font-bold leading-tight mb-1"
              data-testid="metric-value"
            >
              {metrics.completedTransfers}
            </div>
            <div className="text-[0.85rem] opacity-90 font-medium uppercase tracking-wide">
              Completed
            </div>
          </div>
        </div>

        <div
          className="bg-yellow-600 rounded-lg p-5 flex items-center gap-4 transition-all duration-200 ease-in-out hover:-translate-y-0.5 hover:shadow-lg text-white border border-yellow-500"
          data-testid="metric-wait-time"
        >
          <div className="text-[2.5rem] leading-none opacity-90">⏱</div>
          <div className="flex-1">
            <div
              className="text-[1.75rem] font-bold leading-tight mb-1"
              data-testid="metric-value"
            >
              {formatDuration(metrics.averageWaitTime)}
            </div>
            <div className="text-[0.85rem] opacity-90 font-medium uppercase tracking-wide">
              Avg Wait Time
            </div>
          </div>
        </div>

        <div
          className="bg-cyan-600 rounded-lg p-5 flex items-center gap-4 transition-all duration-200 ease-in-out hover:-translate-y-0.5 hover:shadow-lg text-white border border-cyan-500"
          data-testid="metric-transport-time"
        >
          <div className="text-[2.5rem] leading-none opacity-90">🚑</div>
          <div className="flex-1">
            <div
              className="text-[1.75rem] font-bold leading-tight mb-1"
              data-testid="metric-value"
            >
              {formatDuration(metrics.averageTransportTime)}
            </div>
            <div className="text-[0.85rem] opacity-90 font-medium uppercase tracking-wide">
              Avg Transport Time
            </div>
          </div>
        </div>
      </div>

      {metrics.waitTimeSeries.length > 0 && (
        <div className="mt-8 p-4 bg-gray-800 rounded-lg border border-gray-600 md:p-3">
          <h4 className="m-0 mb-4 text-gray-200 text-lg font-semibold md:text-base">
            Wait Time Over Time
          </h4>
          <ResponsiveContainer width="100%" height={200}>
            <LineChart
              data={metrics.waitTimeSeries}
              margin={{ top: 5, right: 30, left: 20, bottom: 5 }}
            >
              <CartesianGrid strokeDasharray="3 3" stroke="#4b5563" />
              <XAxis
                dataKey="time"
                tickFormatter={formatTime}
                stroke="#9ca3af"
                style={{ fontSize: "0.85rem" }}
              />
              <YAxis
                stroke="#9ca3af"
                style={{ fontSize: "0.85rem" }}
                tickFormatter={(value) => `${Math.round(value * 60)}m`}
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
                  fontSize: "0.9rem",
                  color: "#f3f4f6",
                }}
              />
              <Legend />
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
        <div className="mt-8 p-4 bg-gray-800 rounded-lg border border-gray-600 md:p-3">
          <h4 className="m-0 mb-4 text-gray-200 text-lg font-semibold md:text-base">
            Transport Time Over Time
          </h4>
          <ResponsiveContainer width="100%" height={200}>
            <LineChart
              data={metrics.transportTimeSeries}
              margin={{ top: 5, right: 30, left: 20, bottom: 5 }}
            >
              <CartesianGrid strokeDasharray="3 3" stroke="#4b5563" />
              <XAxis
                dataKey="time"
                tickFormatter={formatTime}
                stroke="#9ca3af"
                style={{ fontSize: "0.85rem" }}
              />
              <YAxis
                stroke="#9ca3af"
                style={{ fontSize: "0.85rem" }}
                tickFormatter={(value) => `${Math.round(value * 60)}m`}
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
                  fontSize: "0.9rem",
                  color: "#f3f4f6",
                }}
              />
              <Legend />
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

/**
 * Flight Patterns Tab - Visualizes operational patterns for simulation calibration
 */

import {
  useFlightPatterns,
  useMonthlyVolume,
  useActiveAircraft,
} from "../../hooks/useFR24Analytics";
import {
  BarChart,
  Bar,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from "recharts";

function StatBox({
  label,
  value,
  unit,
}: {
  label: string;
  value: number;
  unit?: string;
}) {
  return (
    <div className="text-center">
      <p className="text-xs text-gray-400">{label}</p>
      <p className="text-lg font-bold text-gray-100">
        {value.toLocaleString()}
        {unit && <span className="text-sm font-normal text-gray-400"> {unit}</span>}
      </p>
    </div>
  );
}

export function FlightPatterns() {
  const { data: patterns, isLoading: loadingPatterns } = useFlightPatterns();
  const { data: monthly, isLoading: loadingMonthly } = useMonthlyVolume();
  const { data: activeAircraft, isLoading: loadingActive } =
    useActiveAircraft(10);

  if (loadingPatterns || loadingMonthly || loadingActive) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-gray-400">Loading flight patterns...</div>
      </div>
    );
  }

  if (!patterns) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-red-400">Failed to load flight patterns</div>
      </div>
    );
  }

  return (
    <div className="space-y-6" data-testid="flight-patterns">
      {/* Duration Stats */}
      <div className="bg-gray-800 rounded-lg p-4 border border-gray-700">
        <h3 className="text-lg font-semibold text-gray-100 mb-4">
          Flight Duration Statistics
        </h3>
        <div className="grid grid-cols-3 md:grid-cols-6 gap-4 mb-4">
          <StatBox label="Mean" value={patterns.duration.mean} unit="min" />
          <StatBox label="Median" value={patterns.duration.median} unit="min" />
          <StatBox label="Std Dev" value={patterns.duration.std_dev} unit="min" />
          <StatBox label="10th %" value={patterns.duration.p10} unit="min" />
          <StatBox label="90th %" value={patterns.duration.p90} unit="min" />
          <StatBox label="Sample Size" value={patterns.duration.count} />
        </div>
        <div className="h-48">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={patterns.duration.distribution}>
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis dataKey="bucket" stroke="#9ca3af" fontSize={11} />
              <YAxis stroke="#9ca3af" fontSize={11} />
              <Tooltip
                contentStyle={{
                  backgroundColor: "#1f2937",
                  border: "1px solid #374151",
                  borderRadius: "0.5rem",
                }}
                formatter={(value: number) => [
                  value.toLocaleString(),
                  "Flights",
                ]}
              />
              <Bar
                dataKey="count"
                fill="#3b82f6"
                radius={[4, 4, 0, 0]}
                name="Flights"
              />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Speed and Altitude Distribution */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-gray-800 rounded-lg p-4 border border-gray-700">
          <h3 className="text-md font-semibold text-gray-100 mb-2">
            Ground Speed Distribution
          </h3>
          <div className="grid grid-cols-4 gap-2 mb-3 text-center text-xs">
            <StatBox label="Mean" value={patterns.speed.mean} unit="kts" />
            <StatBox label="Median" value={patterns.speed.median} unit="kts" />
            <StatBox label="10th %" value={patterns.speed.p10} unit="kts" />
            <StatBox label="90th %" value={patterns.speed.p90} unit="kts" />
          </div>
          <div className="h-40">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={patterns.speed.distribution}>
                <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                <XAxis dataKey="bucket" stroke="#9ca3af" fontSize={10} />
                <YAxis stroke="#9ca3af" fontSize={10} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#1f2937",
                    border: "1px solid #374151",
                  }}
                  formatter={(value: number) => [
                    value.toLocaleString(),
                    "Positions",
                  ]}
                />
                <Bar dataKey="count" fill="#22c55e" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-gray-800 rounded-lg p-4 border border-gray-700">
          <h3 className="text-md font-semibold text-gray-100 mb-2">
            Altitude Distribution
          </h3>
          <div className="grid grid-cols-4 gap-2 mb-3 text-center text-xs">
            <StatBox label="Mean" value={patterns.altitude.mean} unit="ft" />
            <StatBox label="Median" value={patterns.altitude.median} unit="ft" />
            <StatBox label="10th %" value={patterns.altitude.p10} unit="ft" />
            <StatBox label="90th %" value={patterns.altitude.p90} unit="ft" />
          </div>
          <div className="h-40">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={patterns.altitude.distribution}>
                <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                <XAxis dataKey="bucket" stroke="#9ca3af" fontSize={10} />
                <YAxis stroke="#9ca3af" fontSize={10} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#1f2937",
                    border: "1px solid #374151",
                  }}
                  formatter={(value: number) => [
                    value.toLocaleString(),
                    "Positions",
                  ]}
                />
                <Bar dataKey="count" fill="#f59e0b" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Hourly and Daily Distribution */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-gray-800 rounded-lg p-4 border border-gray-700">
          <h3 className="text-md font-semibold text-gray-100 mb-3">
            Flights by Hour of Day (UTC)
          </h3>
          <div className="h-48">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={patterns.hourly_distribution}>
                <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                <XAxis
                  dataKey="hour"
                  stroke="#9ca3af"
                  fontSize={10}
                  tickFormatter={(h) => `${h}:00`}
                />
                <YAxis stroke="#9ca3af" fontSize={10} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#1f2937",
                    border: "1px solid #374151",
                  }}
                  labelFormatter={(h) => `${h}:00 UTC`}
                  formatter={(value: number) => [value.toLocaleString(), "Flights"]}
                />
                <Bar dataKey="flights" fill="#8b5cf6" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-gray-800 rounded-lg p-4 border border-gray-700">
          <h3 className="text-md font-semibold text-gray-100 mb-3">
            Flights by Day of Week
          </h3>
          <div className="h-48">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={patterns.daily_distribution}>
                <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                <XAxis
                  dataKey="day_name"
                  stroke="#9ca3af"
                  fontSize={10}
                  tickFormatter={(d) => d.slice(0, 3)}
                />
                <YAxis stroke="#9ca3af" fontSize={10} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#1f2937",
                    border: "1px solid #374151",
                  }}
                  formatter={(value: number) => [value.toLocaleString(), "Flights"]}
                />
                <Bar dataKey="flights" fill="#ec4899" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Monthly Volume */}
      <div className="bg-gray-800 rounded-lg p-4 border border-gray-700">
        <h3 className="text-lg font-semibold text-gray-100 mb-4">
          Monthly Flight Volume
        </h3>
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={monthly ?? []}>
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis dataKey="month" stroke="#9ca3af" fontSize={11} />
              <YAxis stroke="#9ca3af" fontSize={11} />
              <Tooltip
                contentStyle={{
                  backgroundColor: "#1f2937",
                  border: "1px solid #374151",
                  borderRadius: "0.5rem",
                }}
              />
              <Legend />
              <Line
                type="monotone"
                dataKey="flights"
                stroke="#3b82f6"
                strokeWidth={2}
                dot={{ fill: "#3b82f6" }}
                name="Flights"
              />
              <Line
                type="monotone"
                dataKey="tracks"
                stroke="#22c55e"
                strokeWidth={2}
                dot={{ fill: "#22c55e" }}
                name="Tracks Downloaded"
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Top Active Aircraft */}
      <div className="bg-gray-800 rounded-lg p-4 border border-gray-700">
        <h3 className="text-lg font-semibold text-gray-100 mb-4">
          Top 10 Most Active Aircraft
        </h3>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-gray-400 border-b border-gray-700">
                <th className="text-left py-2 px-2">#</th>
                <th className="text-left py-2 px-2">N-Number</th>
                <th className="text-left py-2 px-2">Operator</th>
                <th className="text-right py-2 px-2">Flights</th>
                <th className="text-right py-2 px-2">Positions</th>
              </tr>
            </thead>
            <tbody>
              {activeAircraft?.map((aircraft, index) => (
                <tr
                  key={aircraft.n_number}
                  className="border-b border-gray-700/50 hover:bg-gray-700/30"
                >
                  <td className="py-2 px-2 text-gray-500">{index + 1}</td>
                  <td className="py-2 px-2 text-primary-400 font-mono">
                    {aircraft.n_number}
                  </td>
                  <td className="py-2 px-2 text-gray-100 truncate max-w-[200px]">
                    {aircraft.operator}
                  </td>
                  <td className="py-2 px-2 text-right text-gray-300">
                    {aircraft.flights.toLocaleString()}
                  </td>
                  <td className="py-2 px-2 text-right text-gray-300">
                    {aircraft.positions.toLocaleString()}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

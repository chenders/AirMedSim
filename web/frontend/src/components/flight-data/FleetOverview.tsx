/**
 * Fleet Overview Tab - Shows air ambulance fleet composition and FR24 coverage
 */

import {
  useFleetSummary,
  useCoverageByOperator,
  useCoverageByState,
} from "../../hooks/useFR24Analytics";
import {
  PieChart,
  Pie,
  Cell,
  ResponsiveContainer,
  Tooltip,
  Legend,
} from "recharts";

function StatCard({
  label,
  value,
  subValue,
  color = "primary",
}: {
  label: string;
  value: string | number;
  subValue?: string;
  color?: "primary" | "green" | "red" | "yellow";
}) {
  const colorClasses = {
    primary: "text-primary-400",
    green: "text-green-400",
    red: "text-red-400",
    yellow: "text-yellow-400",
  };

  return (
    <div
      className="bg-gray-800 rounded-lg p-4 border border-gray-700"
      data-testid="stat-card"
    >
      <p className="text-sm text-gray-400 mb-1">{label}</p>
      <p className={`text-2xl md:text-3xl font-bold ${colorClasses[color]}`}>
        {typeof value === "number" ? value.toLocaleString() : value}
      </p>
      {subValue && <p className="text-xs text-gray-500 mt-1">{subValue}</p>}
    </div>
  );
}

function CoverageIndicator({ pct }: { pct: number }) {
  const color =
    pct >= 50 ? "text-green-400" : pct >= 25 ? "text-yellow-400" : "text-red-400";
  const bg =
    pct >= 50
      ? "bg-green-400/20"
      : pct >= 25
        ? "bg-yellow-400/20"
        : "bg-red-400/20";
  return (
    <span className={`px-2 py-0.5 rounded text-xs font-medium ${color} ${bg}`}>
      {pct}%
    </span>
  );
}

export function FleetOverview() {
  const { data: summary, isLoading: loadingSummary } = useFleetSummary();
  const { data: operators, isLoading: loadingOperators } =
    useCoverageByOperator();
  const { data: states, isLoading: loadingStates } = useCoverageByState();

  if (loadingSummary || loadingOperators || loadingStates) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-gray-400">Loading fleet data...</div>
      </div>
    );
  }

  if (!summary) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-red-400">Failed to load fleet data</div>
      </div>
    );
  }

  const coverageData = [
    { name: "With FR24 Data", value: summary.with_fr24_data },
    {
      name: "No FR24 Data",
      value: summary.total_aircraft - summary.with_fr24_data,
    },
  ];

  return (
    <div className="space-y-6" data-testid="fleet-overview">
      {/* Summary Cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <StatCard
          label="Total Aircraft"
          value={summary.total_aircraft}
          subValue="In fleet database"
        />
        <StatCard
          label="With FR24 Data"
          value={summary.with_fr24_data}
          subValue={`${summary.coverage_pct}% coverage`}
          color="green"
        />
        <StatCard
          label="Total Flights"
          value={summary.total_flights}
          subValue="Flight logs collected"
        />
        <StatCard
          label="GPS Positions"
          value={summary.total_positions}
          subValue="Track points"
        />
      </div>

      {/* Coverage Pie Chart */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-gray-800 rounded-lg p-4 border border-gray-700">
          <h3 className="text-lg font-semibold text-gray-100 mb-4">
            FR24 Coverage
          </h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={coverageData}
                  cx="50%"
                  cy="50%"
                  innerRadius={60}
                  outerRadius={80}
                  paddingAngle={5}
                  dataKey="value"
                  label={({ name, value }) => `${name}: ${value}`}
                  labelLine={false}
                >
                  {coverageData.map((_, index) => (
                    <Cell
                      key={`cell-${index}`}
                      fill={index === 0 ? "#22c55e" : "#6b7280"}
                    />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#1f2937",
                    border: "1px solid #374151",
                    borderRadius: "0.5rem",
                  }}
                  labelStyle={{ color: "#f3f4f6" }}
                />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="text-center mt-2">
            <p className="text-sm text-gray-400">
              {summary.pending_downloads > 0 && (
                <span className="text-yellow-400">
                  {summary.pending_downloads} tracks pending download
                </span>
              )}
            </p>
          </div>
        </div>

        {/* Data Quality Stats */}
        <div className="bg-gray-800 rounded-lg p-4 border border-gray-700">
          <h3 className="text-lg font-semibold text-gray-100 mb-4">
            Data Summary
          </h3>
          <div className="space-y-4">
            <div className="flex justify-between items-center py-2 border-b border-gray-700">
              <span className="text-gray-400">Flight Discoveries</span>
              <span className="text-gray-100 font-medium">
                {summary.total_discoveries.toLocaleString()}
              </span>
            </div>
            <div className="flex justify-between items-center py-2 border-b border-gray-700">
              <span className="text-gray-400">Downloaded Tracks</span>
              <span className="text-gray-100 font-medium">
                {summary.total_flights.toLocaleString()}
              </span>
            </div>
            <div className="flex justify-between items-center py-2 border-b border-gray-700">
              <span className="text-gray-400">GPS Positions</span>
              <span className="text-gray-100 font-medium">
                {summary.total_positions.toLocaleString()}
              </span>
            </div>
            <div className="flex justify-between items-center py-2 border-b border-gray-700">
              <span className="text-gray-400">Avg Positions/Flight</span>
              <span className="text-gray-100 font-medium">
                {summary.total_flights > 0
                  ? Math.round(
                      summary.total_positions / summary.total_flights,
                    ).toLocaleString()
                  : 0}
              </span>
            </div>
            <div className="flex justify-between items-center py-2">
              <span className="text-gray-400">Pending Downloads</span>
              <span
                className={`font-medium ${summary.pending_downloads > 0 ? "text-yellow-400" : "text-green-400"}`}
              >
                {summary.pending_downloads}
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* Coverage by Operator */}
      <div className="bg-gray-800 rounded-lg p-4 border border-gray-700">
        <h3 className="text-lg font-semibold text-gray-100 mb-4">
          Coverage by Operator
        </h3>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-gray-400 border-b border-gray-700">
                <th className="text-left py-2 px-2">Operator</th>
                <th className="text-right py-2 px-2">Aircraft</th>
                <th className="text-right py-2 px-2">With Data</th>
                <th className="text-right py-2 px-2">Coverage</th>
                <th className="text-right py-2 px-2">Flights</th>
              </tr>
            </thead>
            <tbody>
              {operators?.slice(0, 15).map((op) => (
                <tr
                  key={op.operator}
                  className="border-b border-gray-700/50 hover:bg-gray-700/30"
                >
                  <td className="py-2 px-2 text-gray-100 truncate max-w-[200px]">
                    {op.operator}
                  </td>
                  <td className="py-2 px-2 text-right text-gray-300">
                    {op.aircraft_count}
                  </td>
                  <td className="py-2 px-2 text-right text-gray-300">
                    {op.with_data}
                  </td>
                  <td className="py-2 px-2 text-right">
                    <CoverageIndicator pct={op.coverage_pct} />
                  </td>
                  <td className="py-2 px-2 text-right text-gray-300">
                    {op.flights.toLocaleString()}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Coverage by State */}
      <div className="bg-gray-800 rounded-lg p-4 border border-gray-700">
        <h3 className="text-lg font-semibold text-gray-100 mb-4">
          Coverage by State
        </h3>
        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-6 gap-2">
          {states?.map((state) => (
            <div
              key={state.state}
              className="bg-gray-700/50 rounded-lg p-3 text-center"
            >
              <p className="text-lg font-bold text-gray-100">{state.state}</p>
              <p className="text-xs text-gray-400">
                {state.aircraft_count} aircraft
              </p>
              <CoverageIndicator pct={state.coverage_pct} />
              <p className="text-xs text-gray-500 mt-1">
                {state.flights.toLocaleString()} flights
              </p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

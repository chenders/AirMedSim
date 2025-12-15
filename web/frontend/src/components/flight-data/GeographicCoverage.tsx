/**
 * Geographic Coverage Tab - Map visualization of flight data coverage
 */

import { useCoverageByState, useFleetSummary } from "../../hooks/useFR24Analytics";

function CoverageIndicator({ pct }: { pct: number }) {
  const color =
    pct >= 50 ? "text-green-400" : pct >= 25 ? "text-yellow-400" : "text-red-400";
  const bg =
    pct >= 50
      ? "bg-green-500"
      : pct >= 25
        ? "bg-yellow-500"
        : "bg-red-500";
  return (
    <div className="flex items-center gap-2">
      <div className={`w-3 h-3 rounded-full ${bg}`} />
      <span className={`text-sm font-medium ${color}`}>{pct}%</span>
    </div>
  );
}

export function GeographicCoverage() {
  const { data: states, isLoading: loadingStates } = useCoverageByState();
  const { data: summary, isLoading: loadingSummary } = useFleetSummary();

  if (loadingStates || loadingSummary) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-gray-400">Loading geographic coverage...</div>
      </div>
    );
  }

  if (!states || !summary) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-red-400">Failed to load coverage data</div>
      </div>
    );
  }

  // Separate states by coverage level
  const goodCoverage = states.filter((s) => s.coverage_pct >= 50);
  const mediumCoverage = states.filter(
    (s) => s.coverage_pct >= 25 && s.coverage_pct < 50,
  );
  const lowCoverage = states.filter(
    (s) => s.coverage_pct > 0 && s.coverage_pct < 25,
  );
  const noCoverage = states.filter((s) => s.coverage_pct === 0);

  // Total stats
  const totalStates = states.length;
  const statesWithData = states.filter((s) => s.with_data > 0).length;

  return (
    <div className="space-y-6" data-testid="geographic-coverage">
      {/* Coverage Summary */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="bg-gray-800 rounded-lg p-4 border border-gray-700">
          <p className="text-sm text-gray-400">States with Aircraft</p>
          <p className="text-2xl font-bold text-gray-100">{totalStates}</p>
        </div>
        <div className="bg-gray-800 rounded-lg p-4 border border-gray-700">
          <p className="text-sm text-gray-400">States with FR24 Data</p>
          <p className="text-2xl font-bold text-green-400">{statesWithData}</p>
        </div>
        <div className="bg-gray-800 rounded-lg p-4 border border-gray-700">
          <p className="text-sm text-gray-400">Good Coverage (&ge;50%)</p>
          <p className="text-2xl font-bold text-green-400">
            {goodCoverage.length}
          </p>
        </div>
        <div className="bg-gray-800 rounded-lg p-4 border border-gray-700">
          <p className="text-sm text-gray-400">No Coverage</p>
          <p className="text-2xl font-bold text-red-400">{noCoverage.length}</p>
        </div>
      </div>

      {/* Coverage Legend */}
      <div className="bg-gray-800 rounded-lg p-4 border border-gray-700">
        <h3 className="text-lg font-semibold text-gray-100 mb-4">
          Coverage Legend
        </h3>
        <div className="flex flex-wrap gap-6">
          <div className="flex items-center gap-2">
            <div className="w-4 h-4 rounded bg-green-500" />
            <span className="text-sm text-gray-300">
              Good Coverage (&ge;50%)
            </span>
          </div>
          <div className="flex items-center gap-2">
            <div className="w-4 h-4 rounded bg-yellow-500" />
            <span className="text-sm text-gray-300">
              Moderate Coverage (25-49%)
            </span>
          </div>
          <div className="flex items-center gap-2">
            <div className="w-4 h-4 rounded bg-red-500" />
            <span className="text-sm text-gray-300">
              Low Coverage (&lt;25%)
            </span>
          </div>
          <div className="flex items-center gap-2">
            <div className="w-4 h-4 rounded bg-gray-600" />
            <span className="text-sm text-gray-300">No Coverage (0%)</span>
          </div>
        </div>
      </div>

      {/* Coverage Grid by Level */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Good Coverage */}
        <div className="bg-gray-800 rounded-lg p-4 border border-green-700/50">
          <h3 className="text-md font-semibold text-green-400 mb-3 flex items-center gap-2">
            <div className="w-3 h-3 rounded-full bg-green-500" />
            Good Coverage (&ge;50%)
          </h3>
          <div className="space-y-2">
            {goodCoverage.length === 0 ? (
              <p className="text-sm text-gray-500">No states with good coverage</p>
            ) : (
              goodCoverage.map((state) => (
                <div
                  key={state.state}
                  className="flex items-center justify-between py-1 px-2 bg-gray-700/30 rounded"
                >
                  <div className="flex items-center gap-3">
                    <span className="font-bold text-gray-100 w-8">
                      {state.state}
                    </span>
                    <span className="text-xs text-gray-400">
                      {state.with_data}/{state.aircraft_count} aircraft
                    </span>
                  </div>
                  <div className="flex items-center gap-4">
                    <span className="text-xs text-gray-400">
                      {state.flights.toLocaleString()} flights
                    </span>
                    <CoverageIndicator pct={state.coverage_pct} />
                  </div>
                </div>
              ))
            )}
          </div>
        </div>

        {/* Medium Coverage */}
        <div className="bg-gray-800 rounded-lg p-4 border border-yellow-700/50">
          <h3 className="text-md font-semibold text-yellow-400 mb-3 flex items-center gap-2">
            <div className="w-3 h-3 rounded-full bg-yellow-500" />
            Moderate Coverage (25-49%)
          </h3>
          <div className="space-y-2">
            {mediumCoverage.length === 0 ? (
              <p className="text-sm text-gray-500">
                No states with moderate coverage
              </p>
            ) : (
              mediumCoverage.map((state) => (
                <div
                  key={state.state}
                  className="flex items-center justify-between py-1 px-2 bg-gray-700/30 rounded"
                >
                  <div className="flex items-center gap-3">
                    <span className="font-bold text-gray-100 w-8">
                      {state.state}
                    </span>
                    <span className="text-xs text-gray-400">
                      {state.with_data}/{state.aircraft_count} aircraft
                    </span>
                  </div>
                  <div className="flex items-center gap-4">
                    <span className="text-xs text-gray-400">
                      {state.flights.toLocaleString()} flights
                    </span>
                    <CoverageIndicator pct={state.coverage_pct} />
                  </div>
                </div>
              ))
            )}
          </div>
        </div>

        {/* Low Coverage */}
        <div className="bg-gray-800 rounded-lg p-4 border border-red-700/50">
          <h3 className="text-md font-semibold text-red-400 mb-3 flex items-center gap-2">
            <div className="w-3 h-3 rounded-full bg-red-500" />
            Low Coverage (&lt;25%)
          </h3>
          <div className="space-y-2">
            {lowCoverage.length === 0 ? (
              <p className="text-sm text-gray-500">No states with low coverage</p>
            ) : (
              lowCoverage.map((state) => (
                <div
                  key={state.state}
                  className="flex items-center justify-between py-1 px-2 bg-gray-700/30 rounded"
                >
                  <div className="flex items-center gap-3">
                    <span className="font-bold text-gray-100 w-8">
                      {state.state}
                    </span>
                    <span className="text-xs text-gray-400">
                      {state.with_data}/{state.aircraft_count} aircraft
                    </span>
                  </div>
                  <div className="flex items-center gap-4">
                    <span className="text-xs text-gray-400">
                      {state.flights.toLocaleString()} flights
                    </span>
                    <CoverageIndicator pct={state.coverage_pct} />
                  </div>
                </div>
              ))
            )}
          </div>
        </div>

        {/* No Coverage */}
        <div className="bg-gray-800 rounded-lg p-4 border border-gray-600">
          <h3 className="text-md font-semibold text-gray-400 mb-3 flex items-center gap-2">
            <div className="w-3 h-3 rounded-full bg-gray-600" />
            No Coverage (0%)
          </h3>
          <div className="space-y-2">
            {noCoverage.length === 0 ? (
              <p className="text-sm text-gray-500">
                All states have some coverage
              </p>
            ) : (
              noCoverage.map((state) => (
                <div
                  key={state.state}
                  className="flex items-center justify-between py-1 px-2 bg-gray-700/30 rounded"
                >
                  <div className="flex items-center gap-3">
                    <span className="font-bold text-gray-100 w-8">
                      {state.state}
                    </span>
                    <span className="text-xs text-gray-400">
                      {state.aircraft_count} aircraft (no FR24 data)
                    </span>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      </div>

      {/* Full State Table */}
      <div className="bg-gray-800 rounded-lg p-4 border border-gray-700">
        <h3 className="text-lg font-semibold text-gray-100 mb-4">
          All States Coverage
        </h3>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-gray-400 border-b border-gray-700">
                <th className="text-left py-2 px-2">State</th>
                <th className="text-right py-2 px-2">Aircraft</th>
                <th className="text-right py-2 px-2">With Data</th>
                <th className="text-right py-2 px-2">Coverage</th>
                <th className="text-right py-2 px-2">Flights</th>
              </tr>
            </thead>
            <tbody>
              {states.map((state) => (
                <tr
                  key={state.state}
                  className="border-b border-gray-700/50 hover:bg-gray-700/30"
                >
                  <td className="py-2 px-2 text-gray-100 font-bold">
                    {state.state}
                  </td>
                  <td className="py-2 px-2 text-right text-gray-300">
                    {state.aircraft_count}
                  </td>
                  <td className="py-2 px-2 text-right text-gray-300">
                    {state.with_data}
                  </td>
                  <td className="py-2 px-2 text-right">
                    <CoverageIndicator pct={state.coverage_pct} />
                  </td>
                  <td className="py-2 px-2 text-right text-gray-300">
                    {state.flights.toLocaleString()}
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

/**
 * ComparisonResultsTable - Results summary table for scenario comparison
 */

import type { AnalyticsKPIs } from "../../types";
import { getChartColor } from "../../constants/colors";
import { formatCurrency, formatDuration } from "../../utils/formatters";

interface CompletedRun {
  id: string;
  config_name: string;
  dispatch_strategy: string;
  kpis: AnalyticsKPIs;
}

interface ComparisonResultsTableProps {
  completedRuns: CompletedRun[];
}

export function ComparisonResultsTable({
  completedRuns,
}: ComparisonResultsTableProps) {
  // Find best values for highlighting
  const bestCompletion = Math.max(
    ...completedRuns.map((r) => r.kpis.counts.completion_rate),
  );
  const bestWait = Math.min(
    ...completedRuns.map((r) => r.kpis.timing.avg_wait_time_hours),
  );
  const bestTransport = Math.min(
    ...completedRuns.map((r) => r.kpis.timing.avg_transport_time_hours),
  );
  const bestNetBenefit = Math.max(
    ...completedRuns.map((r) => r.kpis.costs.net_benefit),
  );
  const bestROI = Math.max(
    ...completedRuns.map((r) => r.kpis.costs.roi_percent),
  );

  return (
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
              const kpis = run.kpis;
              return (
                <tr key={run.id} className="border-b border-gray-600">
                  <td className="py-2 px-3 flex items-center gap-2">
                    <div
                      className="w-3 h-3 rounded-full"
                      style={{ backgroundColor: getChartColor(index) }}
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
                      kpis.timing.avg_transport_time_hours === bestTransport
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
  );
}

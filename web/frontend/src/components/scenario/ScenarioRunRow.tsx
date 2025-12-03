/**
 * ScenarioRunRow - Individual scenario run configuration row
 */

import type {
  ScenarioListItem,
  DispatchStrategy,
  AnalyticsKPIs,
} from "../../types";
import { getChartColor } from "../../constants/colors";
import { DISPATCH_STRATEGIES } from "../../constants/dispatchStrategies";

export interface ScenarioRun {
  id: string;
  config_name: string;
  dispatch_strategy: DispatchStrategy;
  run_id?: number;
  status: "pending" | "running" | "completed" | "error";
  kpis?: AnalyticsKPIs;
  error?: string;
}

interface ScenarioRunRowProps {
  run: ScenarioRun;
  index: number;
  scenarios: ScenarioListItem[];
  onUpdate: (
    id: string,
    field: "config_name" | "dispatch_strategy",
    value: string,
  ) => void;
  onRemove: (id: string) => void;
}

export function ScenarioRunRow({
  run,
  index,
  scenarios,
  onUpdate,
  onRemove,
}: ScenarioRunRowProps) {
  return (
    <div className="flex items-center gap-4 bg-gray-700/50 rounded-lg p-3 border border-gray-600">
      <div
        className="w-3 h-3 rounded-full"
        style={{ backgroundColor: getChartColor(index) }}
        role="img"
        aria-label={`Run ${index + 1} color indicator`}
      />
      <span className="text-sm text-gray-400 w-16">Run {index + 1}</span>
      <select
        value={run.config_name}
        onChange={(e) => onUpdate(run.id, "config_name", e.target.value)}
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
          onUpdate(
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
        onClick={() => onRemove(run.id)}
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
  );
}

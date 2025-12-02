import { memo } from "react";
import type { TransferState } from "../types";
import { TransferProgressBar } from "./TransferProgressBar";
import { AircraftTelemetryRow } from "./AircraftTelemetryRow";
import { formatDuration } from "../utils/formatters";

interface TransferCardProps {
  transfer: TransferState;
  currentTime: number;
  compact?: boolean;
}

/**
 * Get short transfer ID for display (last 6 chars)
 */
function getShortId(transferId: string): string {
  if (transferId.length <= 8) return transferId;
  return `...${transferId.slice(-6)}`;
}

/**
 * Get priority badge color classes
 */
function getPriorityClasses(priority?: string): string {
  switch (priority?.toLowerCase()) {
    case "critical":
      return "bg-red-600 text-white";
    case "urgent":
      return "bg-yellow-500 text-gray-900";
    case "stable":
      return "bg-green-600 text-white";
    default:
      return "bg-gray-600 text-white";
  }
}

/**
 * TransferCard displays a single transfer's status and progress
 * Has full and compact views for active vs completed transfers
 */
export const TransferCard = memo(function TransferCard({
  transfer,
  currentTime,
  compact = false,
}: TransferCardProps) {
  const {
    transferId,
    stage,
    priority,
    originHospital,
    destinationHospital,
    ambulanceId,
    requestedTime,
    waitTime,
    totalTime,
    isCompleted,
    aircraftTelemetry,
  } = transfer;

  // Calculate elapsed time if transfer is active
  const elapsedTime =
    requestedTime !== undefined ? currentTime - requestedTime : undefined;

  // Compact view for completed transfers
  if (compact) {
    return (
      <div
        className="flex items-center gap-2 p-2 bg-gray-800 rounded border border-gray-700 hover:bg-gray-750 transition-colors"
        data-testid="transfer-card"
      >
        <span className="text-green-400 text-sm">&#10003;</span>
        <span className="text-xs font-mono text-gray-400">
          {getShortId(transferId)}
        </span>
        <span className="text-xs text-gray-300 truncate flex-1">
          {originHospital || "Origin"} &rarr; {destinationHospital || "Dest"}
        </span>
        <span className="text-xs text-gray-400">
          {formatDuration(totalTime)}
        </span>
      </div>
    );
  }

  // Full view for active transfers
  return (
    <div
      className="p-3 bg-gray-800 rounded-lg border border-gray-600 hover:border-gray-500 transition-colors"
      data-testid="transfer-card"
    >
      {/* Header row: ID and priority badge */}
      <div className="flex items-center justify-between mb-2">
        <span className="text-xs font-mono text-gray-300">
          #{getShortId(transferId)}
        </span>
        {priority && (
          <span
            className={`text-[10px] font-bold uppercase px-2 py-0.5 rounded ${getPriorityClasses(priority)}`}
            data-testid="priority-badge"
            data-priority={priority.toLowerCase()}
          >
            {priority}
          </span>
        )}
      </div>

      {/* Progress bar */}
      <div className="mb-2">
        <TransferProgressBar stage={stage} isCompleted={isCompleted} />
      </div>

      {/* Aircraft telemetry for air ambulances */}
      {aircraftTelemetry && (
        <div className="mb-2">
          <AircraftTelemetryRow telemetry={aircraftTelemetry} />
        </div>
      )}

      {/* Route info */}
      <div className="text-xs text-gray-300 mb-2 truncate">
        {originHospital || "Origin"} &rarr;{" "}
        {destinationHospital || "Destination"}
      </div>

      {/* Timing info row */}
      <div className="flex items-center gap-3 text-[10px] text-gray-400">
        {waitTime !== undefined && waitTime > 0 && (
          <span>
            Wait:{" "}
            <span className="text-yellow-400">{formatDuration(waitTime)}</span>
          </span>
        )}
        {elapsedTime !== undefined && !isCompleted && (
          <span>
            Elapsed:{" "}
            <span className="text-cyan-400">{formatDuration(elapsedTime)}</span>
          </span>
        )}
        {isCompleted && totalTime !== undefined && (
          <span>
            Total:{" "}
            <span className="text-green-400">{formatDuration(totalTime)}</span>
          </span>
        )}
        {ambulanceId && (
          <span className="text-gray-500 ml-auto">{ambulanceId}</span>
        )}
      </div>
    </div>
  );
});

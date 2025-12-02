import { useMemo, useState, useEffect } from "react";
import type { SimulationEvent, TransferState, AmbulanceState } from "../types";
import { TransferCard } from "./TransferCard";
import { STAGE_ORDER, eventTypeToStage } from "../constants/transfers";
import {
  calculateGroundSpeed,
  calculateETA,
  isAirVehicle,
} from "../utils/aircraftUtils";

interface TransfersPanelProps {
  events: SimulationEvent[];
  currentTime: number;
  /** When true, triggers attention animation on header and first transfer */
  highlightActive?: boolean;
  /** Map of ambulance states for populating aircraft telemetry */
  ambulances?: Map<string, AmbulanceState>;
}

/**
 * Build transfer states from events up to current time
 * Optionally populates aircraft telemetry from ambulance states
 */
function buildTransferStates(
  events: SimulationEvent[],
  currentTime: number,
  ambulances?: Map<string, AmbulanceState>,
): Map<string, TransferState> {
  const transferMap = new Map<string, TransferState>();

  // Filter events up to current time and sort chronologically
  const relevantEvents = events
    .filter((e) => e.timestamp <= currentTime && e.transfer_id)
    .sort((a, b) => a.timestamp - b.timestamp);

  for (const event of relevantEvents) {
    const transferId = event.transfer_id!;
    const stage = eventTypeToStage(event.event_type);

    if (stage === null) continue; // Skip non-transfer events

    // Get or create transfer state
    let transfer = transferMap.get(transferId);
    if (!transfer) {
      transfer = {
        transferId,
        stage: "requested",
        isActive: true,
        isCompleted: false,
      };
    }

    // Update stage (only advance, never go backwards)
    const currentStageIndex = STAGE_ORDER.indexOf(transfer.stage);
    const newStageIndex = STAGE_ORDER.indexOf(stage);
    if (newStageIndex > currentStageIndex) {
      transfer.stage = stage;
    }

    // Extract data from events
    switch (event.event_type) {
      case "transfer_requested":
        transfer.requestedTime = event.timestamp;
        transfer.priority = event.priority;
        transfer.condition = event.condition;
        transfer.originHospital = event.origin_hospital || event.origin;
        break;

      case "ambulance_dispatched":
        transfer.dispatchedTime = event.timestamp;
        transfer.ambulanceId = event.ambulance_id;
        transfer.destinationHospital =
          event.destination_hospital || event.destination;
        if (transfer.requestedTime !== undefined) {
          transfer.waitTime = event.timestamp - transfer.requestedTime;
        }
        break;

      case "ambulance_arrived_at_scene":
        transfer.arrivedAtSceneTime = event.timestamp;
        break;

      case "ambulance_departed_scene":
        transfer.departedSceneTime = event.timestamp;
        break;

      case "ambulance_arrived_at_hospital":
        transfer.arrivedAtHospitalTime = event.timestamp;
        break;

      case "transfer_completed":
        transfer.completedTime = event.timestamp;
        transfer.isCompleted = true;
        transfer.isActive = false;
        transfer.totalTime = event.total_time;
        transfer.waitTime = event.wait_time ?? transfer.waitTime;
        break;
    }

    transferMap.set(transferId, transfer);
  }

  // Populate aircraft telemetry for air ambulances
  if (ambulances) {
    transferMap.forEach((transfer) => {
      if (transfer.ambulanceId && transfer.isActive) {
        const ambulance = ambulances.get(transfer.ambulanceId);
        if (ambulance && isAirVehicle(ambulance)) {
          transfer.aircraftTelemetry = {
            altitude_agl_feet: ambulance.altitude_agl_feet ?? 0,
            flight_phase: ambulance.flight_phase ?? "ground",
            ground_speed_knots: calculateGroundSpeed(ambulance),
            eta_minutes: calculateETA(ambulance),
            is_airborne: ambulance.is_airborne ?? false,
            vehicle_type: ambulance.vehicle_type as "air" | "air_fixed_wing",
          };
        }
      }
    });
  }

  return transferMap;
}

/**
 * TransfersPanel displays transfers grouped by lifecycle stage
 * Shows active transfers at top, completed transfers in collapsible section
 */
export function TransfersPanel({
  events,
  currentTime,
  highlightActive = false,
  ambulances,
}: TransfersPanelProps) {
  const [showCompleted, setShowCompleted] = useState(false);
  const [showAttentionAnimation, setShowAttentionAnimation] = useState(false);

  // Trigger attention animation when highlightActive becomes true
  useEffect(() => {
    if (highlightActive) {
      setShowAttentionAnimation(true);
      // Clear animation after it completes (header: 2s, shimmer: 1.8s)
      const timer = setTimeout(() => setShowAttentionAnimation(false), 2500);
      return () => clearTimeout(timer);
    }
  }, [highlightActive]);

  // Build transfer states from events (memoized for performance)
  // Include ambulances to populate aircraft telemetry
  const transferStates = useMemo(
    () => buildTransferStates(events, currentTime, ambulances),
    [events, currentTime, ambulances],
  );

  // Separate active and completed transfers
  const { activeTransfers, completedTransfers } = useMemo(() => {
    const active: TransferState[] = [];
    const completed: TransferState[] = [];

    transferStates.forEach((transfer) => {
      if (transfer.isCompleted) {
        completed.push(transfer);
      } else {
        active.push(transfer);
      }
    });

    // Sort active by most recently requested first
    active.sort((a, b) => (b.requestedTime || 0) - (a.requestedTime || 0));

    // Sort completed by completion time (most recent first)
    completed.sort((a, b) => (b.completedTime || 0) - (a.completedTime || 0));

    // Limit active to 50 most recent, completed to 20 most recent
    return {
      activeTransfers: active.slice(0, 50),
      completedTransfers: completed.slice(0, 20),
    };
  }, [transferStates]);

  const activeCount = activeTransfers.length;
  const completedCount = completedTransfers.length;
  const totalCompleted = Array.from(transferStates.values()).filter(
    (t) => t.isCompleted,
  ).length;

  return (
    <div
      data-testid="transfers-panel"
      className="flex flex-col h-full overflow-hidden"
    >
      {/* Header */}
      <div className="flex items-center justify-between mb-3">
        <h3
          className={`text-sm font-semibold text-gray-100 ${showAttentionAnimation ? "animate-header-attention" : ""}`}
        >
          Transfers
        </h3>
        <div className="flex items-center gap-2 text-xs">
          <span className="text-yellow-400">{activeCount} active</span>
          <span className="text-gray-500">|</span>
          <span className="text-green-400">{totalCompleted} done</span>
        </div>
      </div>

      {/* Scrollable content */}
      <div
        className="flex-1 overflow-y-auto space-y-2
          [&::-webkit-scrollbar]:w-2
          [&::-webkit-scrollbar-track]:bg-gray-800
          [&::-webkit-scrollbar-track]:rounded
          [&::-webkit-scrollbar-thumb]:bg-gray-600
          [&::-webkit-scrollbar-thumb]:rounded
          [&::-webkit-scrollbar-thumb:hover]:bg-gray-500"
      >
        {/* Active transfers section */}
        {activeTransfers.length > 0 ? (
          <div className="space-y-2">
            {activeTransfers.map((transfer, index) => (
              <div
                key={transfer.transferId}
                className={`rounded ${index === 0 && showAttentionAnimation ? "animate-shimmer-border" : ""}`}
              >
                <TransferCard transfer={transfer} currentTime={currentTime} />
              </div>
            ))}
          </div>
        ) : (
          <div className="text-center py-4 text-gray-500 text-sm">
            No active transfers
          </div>
        )}

        {/* Completed transfers section (collapsible) */}
        {completedCount > 0 && (
          <div className="mt-4 pt-3 border-t border-gray-700">
            <button
              onClick={() => setShowCompleted(!showCompleted)}
              className="w-full flex items-center justify-between text-xs text-gray-400 hover:text-gray-300 transition-colors mb-2"
              aria-expanded={showCompleted}
              aria-label={`${showCompleted ? "Collapse" : "Expand"} completed transfers section`}
            >
              <span className="font-medium">Completed ({totalCompleted})</span>
              <span className="text-gray-500">
                {showCompleted ? "▼" : "▶"}
              </span>
            </button>

            {showCompleted && (
              <div className="space-y-1">
                {completedTransfers.map((transfer) => (
                  <TransferCard
                    key={transfer.transferId}
                    transfer={transfer}
                    currentTime={currentTime}
                    compact
                  />
                ))}
                {totalCompleted > 20 && (
                  <div className="text-center text-xs text-gray-500 py-1">
                    Showing 20 of {totalCompleted}
                  </div>
                )}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

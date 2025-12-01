/**
 * Transfer lifecycle constants and mappings.
 * Single source of truth for transfer stage definitions.
 */

import type { TransferStage } from "../types";

/**
 * All transfer stages in order of progression.
 * Used for stage comparison and ordering.
 */
export const STAGE_ORDER: TransferStage[] = [
  "requested",
  "dispatched",
  "en_route_to_scene",
  "at_scene",
  "en_route_to_hospital",
  "at_hospital",
  "completed",
];

/**
 * Stage metadata for progress bar display.
 * Note: en_route_to_scene is excluded as it's an intermediate state.
 */
export const PROGRESS_STAGES: {
  key: TransferStage;
  label: string;
  shortLabel: string;
}[] = [
  { key: "requested", label: "Requested", shortLabel: "Req" },
  { key: "dispatched", label: "Dispatched", shortLabel: "Disp" },
  { key: "at_scene", label: "At Scene", shortLabel: "Scene" },
  { key: "en_route_to_hospital", label: "In Transit", shortLabel: "Transit" },
  { key: "at_hospital", label: "At Hospital", shortLabel: "Hosp" },
  { key: "completed", label: "Completed", shortLabel: "Done" },
];

/**
 * Map event types to transfer stages.
 */
export const EVENT_TO_STAGE: Record<string, TransferStage | null> = {
  transfer_requested: "requested",
  ambulance_dispatched: "dispatched",
  ambulance_arrived_at_scene: "at_scene",
  patient_loaded: "at_scene",
  ambulance_departed_scene: "en_route_to_hospital",
  ambulance_arrived_at_hospital: "at_hospital",
  transfer_completed: "completed",
  transfer_refused: null,
};

/**
 * Get the index of a stage in STAGE_ORDER.
 */
export function getStageIndex(stage: TransferStage): number {
  return STAGE_ORDER.indexOf(stage);
}

/**
 * Check if stageA comes before stageB in the lifecycle.
 */
export function isEarlierStage(
  stageA: TransferStage,
  stageB: TransferStage,
): boolean {
  return getStageIndex(stageA) < getStageIndex(stageB);
}

/**
 * Get the progress bar index for a stage.
 * Handles intermediate stages (en_route_to_scene) by returning a decimal.
 */
export function getProgressIndex(stage: TransferStage): number {
  if (stage === "en_route_to_scene") {
    return 1.5; // Between dispatched and at_scene
  }
  const index = PROGRESS_STAGES.findIndex((s) => s.key === stage);
  return index >= 0 ? index : 0;
}

/**
 * Map an event type to a transfer stage.
 */
export function eventTypeToStage(eventType: string): TransferStage | null {
  return EVENT_TO_STAGE[eventType] ?? null;
}

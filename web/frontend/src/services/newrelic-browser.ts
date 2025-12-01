/**
 * New Relic Browser monitoring utilities for AirMedSim frontend.
 *
 * This module provides type-safe wrappers for New Relic Browser agent APIs.
 * The functions gracefully handle cases where the agent is not loaded.
 */

// Extend Window interface to include New Relic global
declare global {
  interface Window {
    NREUM?: {
      setCustomAttribute: (
        name: string,
        value: string | number | boolean,
      ) => void;
      addPageAction: (
        name: string,
        attributes?: Record<string, unknown>,
      ) => void;
      noticeError: (
        error: Error,
        customAttributes?: Record<string, unknown>,
      ) => void;
      interaction: () => {
        setName: (name: string) => BrowserInteraction;
        save: () => void;
        setAttribute: (
          name: string,
          value: string | number | boolean,
        ) => BrowserInteraction;
        end: () => void;
      };
      finished: (time?: number) => void;
    };
  }
}

interface BrowserInteraction {
  setName: (name: string) => BrowserInteraction;
  save: () => void;
  setAttribute: (
    name: string,
    value: string | number | boolean,
  ) => BrowserInteraction;
  end: () => void;
}

/**
 * Check if New Relic Browser agent is loaded and available.
 */
export function isNewRelicAvailable(): boolean {
  return typeof window !== "undefined" && !!window.NREUM;
}

/**
 * Set a custom attribute on the current page view.
 * Attributes are attached to PageView and BrowserInteraction events.
 */
export function setCustomAttribute(
  name: string,
  value: string | number | boolean,
): void {
  if (isNewRelicAvailable() && window.NREUM?.setCustomAttribute) {
    window.NREUM.setCustomAttribute(name, value);
  }
}

/**
 * Record a custom page action event.
 * Page actions appear in New Relic as PageAction events.
 */
export function addPageAction(
  name: string,
  attributes?: Record<string, unknown>,
): void {
  if (isNewRelicAvailable() && window.NREUM?.addPageAction) {
    window.NREUM.addPageAction(name, attributes);
  }
}

/**
 * Report a JavaScript error to New Relic.
 * Errors appear in the JS Errors section of the Browser application.
 */
export function noticeError(
  error: Error,
  customAttributes?: Record<string, unknown>,
): void {
  if (isNewRelicAvailable() && window.NREUM?.noticeError) {
    window.NREUM.noticeError(error, customAttributes);
  }
}

/**
 * Start a new browser interaction for tracking custom user flows.
 * Returns an interaction object that can be used to set attributes.
 */
export function startInteraction(): BrowserInteraction | null {
  if (isNewRelicAvailable() && window.NREUM?.interaction) {
    return window.NREUM.interaction();
  }
  return null;
}

/**
 * Mark the page as fully loaded (for SPA timing).
 */
export function markPageFinished(time?: number): void {
  if (isNewRelicAvailable() && window.NREUM?.finished) {
    window.NREUM.finished(time);
  }
}

// =============================================================================
// Simulation-specific tracking helpers
// =============================================================================

/**
 * Helpers for tracking simulation-specific events.
 */
export const SimulationTracking = {
  /**
   * Track when a simulation is started.
   */
  started: (
    runId: number | null,
    configName: string,
    dispatchStrategy: string,
  ) => {
    addPageAction("SimulationStarted", {
      runId,
      configName,
      dispatchStrategy,
    });
  },

  /**
   * Track when a simulation completes.
   */
  completed: (
    runId: number | null,
    totalTransfers: number,
    completedTransfers: number,
    durationSeconds: number,
  ) => {
    addPageAction("SimulationCompleted", {
      runId,
      totalTransfers,
      completedTransfers,
      durationSeconds,
    });
  },

  /**
   * Track simulation errors.
   */
  error: (error: Error, context?: Record<string, unknown>) => {
    noticeError(error, { component: "SimulationViewer", ...context });
  },

  /**
   * Track when playback starts.
   */
  playbackStarted: (runId: number) => {
    addPageAction("PlaybackStarted", { runId });
  },

  /**
   * Track when playback pauses or stops.
   */
  playbackStopped: (runId: number, playbackTimeSeconds: number) => {
    addPageAction("PlaybackStopped", { runId, playbackTimeSeconds });
  },

  /**
   * Track scenario comparison.
   */
  scenarioComparison: (scenarioCount: number, runIds: number[]) => {
    addPageAction("ScenarioComparison", {
      scenarioCount,
      runIds: runIds.join(","),
    });
  },

  /**
   * Track PDF report generation.
   */
  reportGenerated: (reportType: string, runId: number | number[]) => {
    addPageAction("ReportGenerated", {
      reportType,
      runIds: Array.isArray(runId) ? runId.join(",") : String(runId),
    });
  },
};

// =============================================================================
// API error tracking
// =============================================================================

/**
 * Track API call errors.
 * Can be used with axios interceptors.
 */
export function trackApiError(
  error: Error,
  url: string | undefined,
  method: string | undefined,
  status: number | undefined,
): void {
  noticeError(error, {
    component: "ApiClient",
    url: url || "unknown",
    method: method || "unknown",
    statusCode: status,
  });
}

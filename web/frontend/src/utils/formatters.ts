/**
 * Shared formatting utilities for consistent display across components
 */

/**
 * Format time duration in hours to human-readable string
 * Handles undefined/null values and very short durations
 */
export function formatDuration(hours: number | undefined | null): string {
  if (hours === undefined || hours === null) return "-";
  if (hours < 1 / 60) return "<1m";

  const totalMinutes = Math.round(hours * 60);
  if (totalMinutes < 60) {
    return `${totalMinutes}m`;
  }

  const h = Math.floor(totalMinutes / 60);
  const m = totalMinutes % 60;
  return m > 0 ? `${h}h ${m}m` : `${h}h`;
}

/**
 * Format time in hours to string (e.g., "24h")
 */
export function formatTime(hours: number): string {
  const h = Math.floor(hours);
  return `${h}h`;
}

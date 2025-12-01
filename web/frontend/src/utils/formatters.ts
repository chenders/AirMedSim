/**
 * Shared formatting utilities for consistent display across components
 */

/**
 * Format time duration in hours to human-readable string
 * Handles undefined/null values and very short durations
 * Example: 2.5 -> "2h 30m", 0.25 -> "15m"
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

/**
 * Format time in hours to HH:MM:SS format for event timestamps
 * Example: 2.5 -> "02:30:00"
 */
export function formatTimeHMS(hours: number): string {
  const h = Math.floor(hours);
  const m = Math.floor((hours - h) * 60);
  const s = Math.floor(((hours - h) * 60 - m) * 60);
  return `${h.toString().padStart(2, "0")}:${m.toString().padStart(2, "0")}:${s.toString().padStart(2, "0")}`;
}

/**
 * Format time in hours to Xh Xm format for playback display
 * Example: 2.5 -> "2h 30m"
 */
export function formatTimeHM(hours: number): string {
  const h = Math.floor(hours);
  const m = Math.floor((hours - h) * 60);
  return `${h}h ${m}m`;
}

/**
 * Format number as USD currency
 * Example: 12345.67 -> "$12,346"
 */
export function formatCurrency(value: number): string {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(value);
}

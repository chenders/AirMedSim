/**
 * Consolidated color constants for the application.
 * Single source of truth for all color definitions.
 */

// Chart and visualization colors
export const CHART_COLORS = [
  "#3b82f6", // blue
  "#22c55e", // green
  "#eab308", // yellow
  "#ef4444", // red
  "#8b5cf6", // purple
  "#06b6d4", // cyan
] as const;

// Semantic colors for UI elements
export const COLORS = {
  primary: "#3b82f6",
  success: "#22c55e",
  warning: "#eab308",
  danger: "#ef4444",
  info: "#06b6d4",
  purple: "#8b5cf6",
} as const;

// Patient priority colors
export const PRIORITY_COLORS = {
  critical: "#ef4444",
  urgent: "#eab308",
  stable: "#22c55e",
} as const;

// Ambulance status colors
export const STATUS_COLORS = {
  idle: "#64B5F6", // Blue - at base
  dispatched: "#FFC107", // Amber - en route
  en_route_to_scene: "#FFC107", // Amber - en route to scene
  at_scene: "#4CAF50", // Green - at scene
  en_route_to_hospital: "#F44336", // Red - transporting patient
  at_hospital: "#9C27B0", // Purple - at hospital
  returning: "#78909C", // Gray - returning to base
} as const;

// Lighter versions for legend display
export const STATUS_COLORS_LIGHT = {
  idle: "#90CAF9",
  en_route: "#FFD54F",
  at_scene: "#81C784",
  transporting: "#E57373",
  at_hospital: "#BA68C8",
  returning: "#B0BEC5",
} as const;

// Hospital type colors
export const HOSPITAL_COLORS = {
  acute: "#ef4444",
  critical_access: "#3b82f6",
  veterans: "#10b981",
  other: "#8b5cf6",
} as const;

// Status metadata for legend display
export const STATUS_METADATA = [
  {
    key: "idle",
    color: STATUS_COLORS_LIGHT.idle,
    label: "Idle",
    description: "At base, available",
  },
  {
    key: "en_route",
    color: STATUS_COLORS_LIGHT.en_route,
    label: "En Route",
    description: "Traveling to patient",
  },
  {
    key: "at_scene",
    color: STATUS_COLORS_LIGHT.at_scene,
    label: "At Scene",
    description: "Loading patient",
  },
  {
    key: "transporting",
    color: STATUS_COLORS_LIGHT.transporting,
    label: "Transporting",
    description: "Patient in vehicle",
  },
  {
    key: "at_hospital",
    color: STATUS_COLORS_LIGHT.at_hospital,
    label: "At Hospital",
    description: "Delivering patient",
  },
  {
    key: "returning",
    color: STATUS_COLORS_LIGHT.returning,
    label: "Returning",
    description: "Back to base",
  },
] as const;

// Hospital metadata for legend display
export const HOSPITAL_METADATA = [
  {
    key: "acute",
    color: HOSPITAL_COLORS.acute,
    label: "Acute Care",
    description: "Major hospitals",
  },
  {
    key: "critical_access",
    color: HOSPITAL_COLORS.critical_access,
    label: "Critical Access",
    description: "Rural hospitals",
  },
  {
    key: "veterans",
    color: HOSPITAL_COLORS.veterans,
    label: "Veterans",
    description: "VA facilities",
  },
  {
    key: "other",
    color: HOSPITAL_COLORS.other,
    label: "Other",
    description: "Specialty facilities",
  },
] as const;

// Helper to get status color with fallback
export function getStatusColor(status: string): string {
  return (
    STATUS_COLORS[status as keyof typeof STATUS_COLORS] ?? STATUS_COLORS.idle
  );
}

// Helper to get priority color with fallback
export function getPriorityColor(priority: string): string {
  return (
    PRIORITY_COLORS[priority as keyof typeof PRIORITY_COLORS] ??
    PRIORITY_COLORS.stable
  );
}

// Helper to get chart color by index (cycles through available colors)
export function getChartColor(index: number): string {
  return CHART_COLORS[index % CHART_COLORS.length];
}

// Helper to get hospital color based on hospital type string
export function getHospitalColor(hospitalType: string): string {
  if (hospitalType === "Acute Care Hospitals") {
    return HOSPITAL_COLORS.acute;
  } else if (hospitalType === "Critical Access Hospitals") {
    return HOSPITAL_COLORS.critical_access;
  } else if (hospitalType.includes("Veterans")) {
    return HOSPITAL_COLORS.veterans;
  } else {
    return HOSPITAL_COLORS.other;
  }
}

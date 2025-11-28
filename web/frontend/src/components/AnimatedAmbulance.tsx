import { useMemo } from "react";
import { OverlayView } from "@react-google-maps/api";
import type { AmbulanceState, Position } from "../types";

interface AnimatedAmbulanceProps {
  ambulanceState: AmbulanceState;
}

/**
 * Calculate heading (bearing) between two positions in degrees
 * 0 = North, 90 = East, 180 = South, 270 = West
 */
function calculateHeading(from: Position, to: Position): number {
  const lat1 = (from.lat * Math.PI) / 180;
  const lat2 = (to.lat * Math.PI) / 180;
  const dLng = ((to.lng - from.lng) * Math.PI) / 180;

  const y = Math.sin(dLng) * Math.cos(lat2);
  const x =
    Math.cos(lat1) * Math.sin(lat2) -
    Math.sin(lat1) * Math.cos(lat2) * Math.cos(dLng);

  const bearing = (Math.atan2(y, x) * 180) / Math.PI;
  return (bearing + 360) % 360;
}

/**
 * SVG icon components for each vehicle type
 * All icons are designed to point RIGHT (East) by default
 * They get rotated based on heading
 */

// Helicopter icon - top-down view with rotor (60x60 = 2.5x original 24x24)
const HelicopterIcon = ({ color }: { color: string }) => (
  <svg width="60" height="60" viewBox="0 0 24 24" fill="none">
    {/* Main body */}
    <ellipse cx="12" cy="12" rx="4" ry="6" fill={color} />
    {/* Tail boom */}
    <rect x="16" y="11" width="6" height="2" fill={color} />
    {/* Tail rotor */}
    <rect x="21" y="9" width="2" height="6" fill={color} rx="1" />
    {/* Main rotor - horizontal line */}
    <rect x="2" y="11.5" width="20" height="1" fill={color} opacity="0.7" />
    {/* Cockpit */}
    <ellipse cx="10" cy="12" rx="2" ry="3" fill="white" opacity="0.4" />
  </svg>
);

// Fixed-wing aircraft icon - top-down view (60x60 = 2.5x original 24x24)
const FixedWingIcon = ({ color }: { color: string }) => (
  <svg width="60" height="60" viewBox="0 0 24 24" fill="none">
    {/* Fuselage */}
    <ellipse cx="12" cy="12" rx="8" ry="2" fill={color} />
    {/* Wings */}
    <path d="M8 12 L6 6 L10 10 L14 10 L18 6 L16 12 Z" fill={color} />
    {/* Tail */}
    <path d="M3 12 L1 9 L4 11 L4 13 L1 15 Z" fill={color} />
    {/* Nose */}
    <ellipse cx="20" cy="12" rx="2" ry="1.5" fill="white" opacity="0.4" />
  </svg>
);

// Ground ambulance icon - top-down view (50x50 = 2.5x original 20x20)
const AmbulanceIcon = ({ color }: { color: string }) => (
  <svg width="50" height="50" viewBox="0 0 20 20" fill="none">
    {/* Body */}
    <rect x="2" y="6" width="16" height="8" rx="2" fill={color} />
    {/* Front/cab area */}
    <rect x="14" y="7" width="3" height="6" rx="1" fill="white" opacity="0.3" />
    {/* Cross symbol */}
    <rect x="6" y="9" width="6" height="2" fill="white" />
    <rect x="8" y="7" width="2" height="6" fill="white" />
    {/* Wheels - left */}
    <circle cx="5" cy="6" r="1.5" fill="#333" />
    <circle cx="5" cy="14" r="1.5" fill="#333" />
    {/* Wheels - right */}
    <circle cx="15" cy="6" r="1.5" fill="#333" />
    <circle cx="15" cy="14" r="1.5" fill="#333" />
  </svg>
);

// Van/BLS icon - simpler vehicle (45x45 = 2.5x original 18x18)
const VanIcon = ({ color }: { color: string }) => (
  <svg width="45" height="45" viewBox="0 0 18 18" fill="none">
    {/* Body */}
    <rect x="2" y="5" width="14" height="8" rx="2" fill={color} />
    {/* Cab window */}
    <rect x="12" y="6" width="3" height="6" rx="1" fill="white" opacity="0.3" />
    {/* Wheels */}
    <circle cx="5" cy="5" r="1.5" fill="#333" />
    <circle cx="5" cy="13" r="1.5" fill="#333" />
    <circle cx="13" cy="5" r="1.5" fill="#333" />
    <circle cx="13" cy="13" r="1.5" fill="#333" />
  </svg>
);

// Stationary marker for idle/at_scene/at_hospital (40x40 = 2.5x original 16x16)
const StationaryMarker = ({ color }: { color: string }) => (
  <svg width="40" height="40" viewBox="0 0 16 16" fill="none">
    <circle cx="8" cy="8" r="6" fill={color} stroke="white" strokeWidth="2" />
    <circle cx="8" cy="8" r="2" fill="white" opacity="0.6" />
  </svg>
);

/**
 * AnimatedAmbulance component renders a compact vehicle marker on the map
 * - SVG icons shaped like the actual vehicle
 * - Rotates to show direction of travel
 * - Color-coded by status
 * - ID shown on hover only
 */
export function AnimatedAmbulance({ ambulanceState }: AnimatedAmbulanceProps) {
  // Get color based on status
  const getStatusColor = (status: AmbulanceState["status"]): string => {
    switch (status) {
      case "idle":
        return "#64B5F6"; // Blue - at base
      case "dispatched":
      case "en_route_to_scene":
        return "#FFC107"; // Amber - en route to scene
      case "at_scene":
        return "#4CAF50"; // Green - at scene
      case "en_route_to_hospital":
        return "#F44336"; // Red - transporting patient
      case "at_hospital":
        return "#9C27B0"; // Purple - at hospital
      case "returning":
        return "#78909C"; // Gray - returning to base
      default:
        return "#64B5F6";
    }
  };

  // Calculate heading from path
  const heading = useMemo(() => {
    const { path, progress, status } = ambulanceState;

    // Stationary states don't need heading
    if (
      status === "idle" ||
      status === "at_scene" ||
      status === "at_hospital"
    ) {
      return 0;
    }

    if (!path || path.length < 2) {
      return 90; // Default to pointing East
    }

    // Find current segment based on progress
    const segmentIndex = Math.min(
      Math.floor(progress * (path.length - 1)),
      path.length - 2,
    );
    const from = path[segmentIndex];
    const to = path[segmentIndex + 1];

    if (!from || !to) return 90;

    return calculateHeading(from, to);
  }, [ambulanceState.path, ambulanceState.progress, ambulanceState.status]);

  // Determine if vehicle is stationary
  const isStationary =
    ambulanceState.status === "idle" ||
    ambulanceState.status === "at_scene" ||
    ambulanceState.status === "at_hospital";

  // Get the appropriate icon
  const renderIcon = () => {
    const color = getStatusColor(ambulanceState.status);

    // Use stationary marker for non-moving states
    if (isStationary) {
      return <StationaryMarker color={color} />;
    }

    // Use vehicle-specific icons for moving states
    switch (ambulanceState.vehicle_type) {
      case "air":
        return <HelicopterIcon color={color} />;
      case "air_fixed_wing":
        return <FixedWingIcon color={color} />;
      case "ground_cct":
      case "ground_als":
        return <AmbulanceIcon color={color} />;
      case "ground_bls":
        return <VanIcon color={color} />;
      default:
        return <AmbulanceIcon color={color} />;
    }
  };

  // Get status label for tooltip
  const getStatusLabel = (status: AmbulanceState["status"]): string => {
    switch (status) {
      case "idle":
        return "Idle";
      case "dispatched":
        return "Dispatched";
      case "en_route_to_scene":
        return "En Route to Scene";
      case "at_scene":
        return "At Scene";
      case "en_route_to_hospital":
        return "Transporting";
      case "at_hospital":
        return "At Hospital";
      case "returning":
        return "Returning";
      default:
        return "Unknown";
    }
  };

  // Get vehicle type label for tooltip
  const getVehicleTypeLabel = (
    vehicleType?: AmbulanceState["vehicle_type"],
  ): string => {
    switch (vehicleType) {
      case "air":
        return "Helicopter";
      case "air_fixed_wing":
        return "Fixed-Wing";
      case "ground_cct":
        return "Ground CCT";
      case "ground_als":
        return "Ground ALS";
      case "ground_bls":
        return "Ground BLS";
      default:
        return "";
    }
  };

  const statusColor = getStatusColor(ambulanceState.status);
  const statusLabel = getStatusLabel(ambulanceState.status);
  const vehicleTypeLabel = getVehicleTypeLabel(ambulanceState.vehicle_type);
  const isDualUse = ambulanceState.service_type === "dual_use";

  // Build tooltip text
  const tooltipParts = [
    ambulanceState.id,
    vehicleTypeLabel,
    ambulanceState.operator,
    statusLabel,
    isDualUse ? "(Dual-Use)" : "",
  ].filter(Boolean);
  const tooltipText = tooltipParts.join(" | ");

  // Rotation: SVG icons point right (90°), so subtract 90 to align with heading
  // heading 0 = North, so rotate -90 to point up
  const rotation = isStationary ? 0 : heading - 90;

  return (
    <OverlayView
      position={{
        lat: ambulanceState.position.lat,
        lng: ambulanceState.position.lng,
      }}
      mapPaneName={OverlayView.OVERLAY_MOUSE_TARGET}
    >
      <div
        className="relative cursor-pointer transition-transform duration-200 hover:scale-150 hover:z-[1000]"
        style={{
          transform: `translate(-50%, -50%) rotate(${rotation}deg)`,
          filter: `drop-shadow(0 1px 2px rgba(0,0,0,0.4))`,
        }}
        title={tooltipText}
      >
        {renderIcon()}
        {/* Dual-use indicator - orange dot (scaled up for larger icons) */}
        {isDualUse && !isStationary && (
          <div
            className="absolute -top-1 -right-1 w-4 h-4 rounded-full border-2 border-white"
            style={{ backgroundColor: "#FF9800" }}
          />
        )}
        {/* Pulsing ring for active transport */}
        {ambulanceState.status === "en_route_to_hospital" && (
          <div
            className="absolute inset-0 rounded-full animate-ping opacity-30"
            style={{
              backgroundColor: statusColor,
              transform: `rotate(-${rotation}deg)`,
            }}
          />
        )}
      </div>
    </OverlayView>
  );
}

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

// Helicopter icon - realistic top-down view (60x60)
const HelicopterIcon = ({ color }: { color: string }) => (
  <svg width="60" height="60" viewBox="0 0 32 32" fill="none">
    {/* Main rotor disc (translucent) */}
    <ellipse
      cx="12"
      cy="16"
      rx="10"
      ry="10"
      fill={color}
      opacity="0.2"
      stroke={color}
      strokeWidth="0.5"
    />
    {/* Rotor blades */}
    <line x1="2" y1="16" x2="22" y2="16" stroke={color} strokeWidth="1.5" />
    <line x1="12" y1="6" x2="12" y2="26" stroke={color} strokeWidth="1.5" />
    {/* Fuselage - teardrop shape pointing right */}
    <path
      d="M6 16 Q6 12, 12 12 L18 14 Q20 16, 18 18 L12 20 Q6 20, 6 16 Z"
      fill={color}
      stroke="#333"
      strokeWidth="0.5"
    />
    {/* Tail boom */}
    <rect
      x="18"
      y="15"
      width="10"
      height="2"
      fill={color}
      stroke="#333"
      strokeWidth="0.3"
    />
    {/* Tail fin */}
    <path
      d="M27 15 L30 12 L30 20 L27 17 Z"
      fill={color}
      stroke="#333"
      strokeWidth="0.3"
    />
    {/* Tail rotor */}
    <ellipse cx="29" cy="16" rx="1" ry="3" fill={color} opacity="0.6" />
    {/* Cockpit glass */}
    <ellipse cx="10" cy="16" rx="2.5" ry="2" fill="#87CEEB" opacity="0.7" />
    {/* Landing skids */}
    <rect x="8" y="11" width="8" height="0.8" fill="#333" rx="0.4" />
    <rect x="8" y="20.2" width="8" height="0.8" fill="#333" rx="0.4" />
  </svg>
);

// Fixed-wing aircraft icon - realistic top-down view (60x60)
const FixedWingIcon = ({ color }: { color: string }) => (
  <svg width="60" height="60" viewBox="0 0 32 32" fill="none">
    {/* Main wings - swept back */}
    <path
      d="M8 16 L4 8 L14 14 L18 14 L28 8 L24 16 L28 24 L18 18 L14 18 L4 24 Z"
      fill={color}
      stroke="#333"
      strokeWidth="0.5"
    />
    {/* Fuselage */}
    <path
      d="M2 16 Q2 14, 6 14 L26 14 Q30 14, 30 16 Q30 18, 26 18 L6 18 Q2 18, 2 16 Z"
      fill={color}
      stroke="#333"
      strokeWidth="0.5"
    />
    {/* Tail horizontal stabilizer */}
    <path
      d="M2 16 L0 12 L6 15 L6 17 L0 20 Z"
      fill={color}
      stroke="#333"
      strokeWidth="0.3"
    />
    {/* Cockpit glass */}
    <ellipse cx="26" cy="16" rx="2" ry="1.5" fill="#87CEEB" opacity="0.8" />
    {/* Engine nacelles */}
    <ellipse
      cx="10"
      cy="12"
      rx="2"
      ry="1"
      fill={color}
      stroke="#333"
      strokeWidth="0.3"
    />
    <ellipse
      cx="10"
      cy="20"
      rx="2"
      ry="1"
      fill={color}
      stroke="#333"
      strokeWidth="0.3"
    />
    {/* Propeller discs */}
    <ellipse cx="12" cy="12" rx="0.8" ry="2" fill="#333" opacity="0.4" />
    <ellipse cx="12" cy="20" rx="0.8" ry="2" fill="#333" opacity="0.4" />
  </svg>
);

// Ground ambulance icon - realistic top-down view (50x50)
const AmbulanceIcon = ({ color }: { color: string }) => (
  <svg width="50" height="50" viewBox="0 0 32 32" fill="none">
    {/* Main body - box ambulance shape */}
    <rect
      x="2"
      y="9"
      width="24"
      height="14"
      rx="2"
      fill={color}
      stroke="#333"
      strokeWidth="0.5"
    />
    {/* Cab section - slightly narrower */}
    <path
      d="M26 11 L30 11 Q31 11, 31 12 L31 20 Q31 21, 30 21 L26 21 Z"
      fill={color}
      stroke="#333"
      strokeWidth="0.5"
    />
    {/* Windshield */}
    <rect
      x="27"
      y="12"
      width="3"
      height="8"
      rx="1"
      fill="#87CEEB"
      opacity="0.8"
    />
    {/* Emergency lights on roof */}
    <rect x="20" y="14" width="4" height="1.5" fill="#FF0000" rx="0.5" />
    <rect x="20" y="16.5" width="4" height="1.5" fill="#0066FF" rx="0.5" />
    {/* Medical cross on roof */}
    <rect x="8" y="14.5" width="8" height="3" fill="white" />
    <rect x="10.5" y="12" width="3" height="8" fill="white" />
    {/* Side mirrors */}
    <rect x="28" y="9" width="1.5" height="2" fill="#333" rx="0.3" />
    <rect x="28" y="21" width="1.5" height="2" fill="#333" rx="0.3" />
    {/* Wheels */}
    <ellipse cx="7" cy="8" rx="3" ry="2" fill="#222" />
    <ellipse cx="7" cy="24" rx="3" ry="2" fill="#222" />
    <ellipse cx="22" cy="8" rx="3" ry="2" fill="#222" />
    <ellipse cx="22" cy="24" rx="3" ry="2" fill="#222" />
    {/* Wheel hubs */}
    <ellipse cx="7" cy="8" rx="1.2" ry="0.8" fill="#666" />
    <ellipse cx="7" cy="24" rx="1.2" ry="0.8" fill="#666" />
    <ellipse cx="22" cy="8" rx="1.2" ry="0.8" fill="#666" />
    <ellipse cx="22" cy="24" rx="1.2" ry="0.8" fill="#666" />
  </svg>
);

// Van/BLS icon - realistic top-down view (45x45)
const VanIcon = ({ color }: { color: string }) => (
  <svg width="45" height="45" viewBox="0 0 32 32" fill="none">
    {/* Main body - van shape */}
    <rect
      x="2"
      y="10"
      width="22"
      height="12"
      rx="2"
      fill={color}
      stroke="#333"
      strokeWidth="0.5"
    />
    {/* Cab/front section */}
    <path
      d="M24 12 L28 12 Q30 12, 30 14 L30 18 Q30 20, 28 20 L24 20 Z"
      fill={color}
      stroke="#333"
      strokeWidth="0.5"
    />
    {/* Windshield */}
    <rect
      x="25"
      y="13"
      width="4"
      height="6"
      rx="1"
      fill="#87CEEB"
      opacity="0.8"
    />
    {/* Side windows */}
    <rect
      x="16"
      y="11"
      width="6"
      height="3"
      rx="0.5"
      fill="#87CEEB"
      opacity="0.5"
    />
    <rect
      x="16"
      y="18"
      width="6"
      height="3"
      rx="0.5"
      fill="#87CEEB"
      opacity="0.5"
    />
    {/* Side mirrors */}
    <rect x="26" y="10" width="1.2" height="1.5" fill="#333" rx="0.2" />
    <rect x="26" y="20.5" width="1.2" height="1.5" fill="#333" rx="0.2" />
    {/* Wheels */}
    <ellipse cx="7" cy="9" rx="2.5" ry="1.8" fill="#222" />
    <ellipse cx="7" cy="23" rx="2.5" ry="1.8" fill="#222" />
    <ellipse cx="20" cy="9" rx="2.5" ry="1.8" fill="#222" />
    <ellipse cx="20" cy="23" rx="2.5" ry="1.8" fill="#222" />
    {/* Wheel hubs */}
    <ellipse cx="7" cy="9" rx="1" ry="0.7" fill="#666" />
    <ellipse cx="7" cy="23" rx="1" ry="0.7" fill="#666" />
    <ellipse cx="20" cy="9" rx="1" ry="0.7" fill="#666" />
    <ellipse cx="20" cy="23" rx="1" ry="0.7" fill="#666" />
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

  // Get the appropriate icon - always show vehicle-specific icons
  const renderIcon = () => {
    const color = getStatusColor(ambulanceState.status);

    // Always show vehicle-specific icons regardless of status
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

import { useMemo } from "react";
import { OverlayView } from "@react-google-maps/api";
import type { AmbulanceState, FlightPhase } from "../types";
import { useSmoothedPosition } from "../hooks/useSmoothedPosition";
import { useSmoothedAltitude } from "../hooks/useSmoothedAltitude";
import { getStatusColor } from "../constants/colors";

/**
 * Calculate heading (bearing) between two positions in degrees
 * 0 = North, 90 = East, 180 = South, 270 = West
 */
function calculateBearing(
  from: { lat: number; lng: number },
  to: { lat: number; lng: number },
): number {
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

interface AnimatedAmbulanceProps {
  ambulanceState: AmbulanceState;
}

/**
 * SVG icon components for each vehicle type
 * All icons are designed to point RIGHT (East) by default
 * They get rotated based on heading
 */

// Helicopter icon - realistic top-down view (60x60)
// Designed to point RIGHT (East) - nose on right, tail on left
const HelicopterIcon = ({ color }: { color: string }) => (
  <svg width="60" height="60" viewBox="0 0 32 32" fill="none">
    {/* Main rotor disc (translucent) - centered over fuselage */}
    <ellipse
      cx="20"
      cy="16"
      rx="10"
      ry="10"
      fill={color}
      opacity="0.2"
      stroke={color}
      strokeWidth="0.5"
    />
    {/* Rotor blades */}
    <line x1="10" y1="16" x2="30" y2="16" stroke={color} strokeWidth="1.5" />
    <line x1="20" y1="6" x2="20" y2="26" stroke={color} strokeWidth="1.5" />
    {/* Fuselage - teardrop shape pointing right (nose on right) */}
    <path
      d="M26 16 Q26 12, 20 12 L14 14 Q12 16, 14 18 L20 20 Q26 20, 26 16 Z"
      fill={color}
      stroke="#333"
      strokeWidth="0.5"
    />
    {/* Tail boom - extends to the left */}
    <rect
      x="4"
      y="15"
      width="10"
      height="2"
      fill={color}
      stroke="#333"
      strokeWidth="0.3"
    />
    {/* Tail fin - on the left */}
    <path
      d="M5 15 L2 12 L2 20 L5 17 Z"
      fill={color}
      stroke="#333"
      strokeWidth="0.3"
    />
    {/* Tail rotor - on the left */}
    <ellipse cx="3" cy="16" rx="1" ry="3" fill={color} opacity="0.6" />
    {/* Cockpit glass - on the right (front) */}
    <ellipse cx="22" cy="16" rx="2.5" ry="2" fill="#87CEEB" opacity="0.7" />
    {/* Landing skids */}
    <rect x="16" y="11" width="8" height="0.8" fill="#333" rx="0.4" />
    <rect x="16" y="20.2" width="8" height="0.8" fill="#333" rx="0.4" />
  </svg>
);

// Fixed-wing aircraft icon - clean airplane silhouette (60x60)
// Designed to look like a classic airplane from above, pointing RIGHT
const FixedWingIcon = ({ color }: { color: string }) => (
  <svg width="60" height="60" viewBox="0 0 32 32" fill="none">
    {/* Single path for clean airplane silhouette - pointing right */}
    <path
      d={`
        M 30 16
        L 26 14.5
        L 20 14.5
        L 18 6
        L 16 6
        L 17 14.5
        L 6 14.5
        L 4 11
        L 2 11
        L 3 14.5
        L 1 14.5
        L 1 17.5
        L 3 17.5
        L 2 21
        L 4 21
        L 6 17.5
        L 17 17.5
        L 16 26
        L 18 26
        L 20 17.5
        L 26 17.5
        L 30 16
        Z
      `}
      fill={color}
      stroke="#333"
      strokeWidth="0.5"
      strokeLinejoin="round"
    />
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

/**
 * Altitude label for air ambulances
 * Shows altitude in feet AGL with directional arrow during climb/descent
 */
interface AltitudeLabelProps {
  altitude: number;
  phase: FlightPhase | undefined;
  parentRotation: number;
}

const AltitudeLabel = ({
  altitude,
  phase,
  parentRotation,
}: AltitudeLabelProps) => {
  // Only hide when on ground (altitude 0)
  if (!phase || phase === "ground") {
    return null;
  }

  // Show directional arrow during climb/descent, no arrow during cruise
  const arrow = phase === "climb" ? "↑ " : phase === "descent" ? "↓ " : "";
  const formatted =
    altitude >= 1000
      ? `${(altitude / 1000).toFixed(1)}K`
      : Math.round(altitude).toLocaleString();

  return (
    <div
      className="absolute top-0 left-1/2 pointer-events-none"
      style={{
        // Counter-rotate to keep label horizontal, position just above aircraft
        transform: `translate(-50%, -50%) rotate(${-parentRotation}deg)`,
      }}
    >
      <div
        className="px-0.5 rounded text-[8px] font-bold text-white bg-gray-800/80 whitespace-nowrap leading-tight"
        data-testid="altitude-label"
      >
        {arrow}
        {formatted} ft
      </div>
    </div>
  );
};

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
  ].filter(Boolean);
  const baseTooltip = tooltipParts.join(" | ");
  const tooltipText = isDualUse
    ? `${baseTooltip}\n🚨 Dual-Use: Also responds to 911 emergency calls`
    : baseTooltip;

  // Calculate heading from path segment based on progress
  // This ensures the vehicle points in the direction of the current route segment
  const { targetHeading, hasValidPath } = useMemo(() => {
    const { path, progress } = ambulanceState;

    // No path available - default to East, mark as no valid path
    if (!path || path.length < 2) {
      return { targetHeading: 0, hasValidPath: false };
    }

    // Find the current segment based on progress
    // Use segment 0 if progress is 0 (just started moving)
    const segmentIndex = Math.min(
      Math.max(0, Math.floor(progress * (path.length - 1))),
      path.length - 2,
    );

    const segmentStart = path[segmentIndex];
    const segmentEnd = path[segmentIndex + 1];

    // Calculate bearing from segment start to end
    const bearing = calculateBearing(segmentStart, segmentEnd);

    // Convert to rotation: SVG icons point right (East = 90°)
    // So we need: bearing - 90 to align with the heading
    return { targetHeading: bearing - 90, hasValidPath: true };
  }, [ambulanceState]);

  // Apply position and rotation smoothing for fluid animation
  // Pass hasValidPath so the hook knows when to snap vs smooth rotation
  const { position: smoothedPosition, rotation: smoothedRotation } =
    useSmoothedPosition(
      ambulanceState.position,
      targetHeading,
      0.15,
      hasValidPath,
    );

  // Apply altitude smoothing for air ambulances
  const smoothedAltitude = useSmoothedAltitude(
    ambulanceState.altitude_agl_feet ?? 0,
  );

  // Check if this is an air ambulance
  const isAirAmbulance =
    ambulanceState.vehicle_type === "air" ||
    ambulanceState.vehicle_type === "air_fixed_wing";

  // Calculate scale based on altitude (aircraft appear slightly larger when airborne)
  const altitudeScale =
    isAirAmbulance && ambulanceState.is_airborne ? 1.1 : 1.0;

  return (
    <OverlayView
      position={{
        lat: smoothedPosition.lat,
        lng: smoothedPosition.lng,
      }}
      mapPaneName={OverlayView.OVERLAY_MOUSE_TARGET}
    >
      <div
        className="group relative cursor-pointer transition-transform duration-200 hover:scale-150 hover:z-[1000]"
        style={{
          transform: `translate(-50%, -50%) rotate(${smoothedRotation}deg) scale(${altitudeScale})`,
          filter: `drop-shadow(0 ${ambulanceState.is_airborne ? 3 : 1}px ${ambulanceState.is_airborne ? 4 : 2}px rgba(0,0,0,${ambulanceState.is_airborne ? 0.5 : 0.4}))`,
        }}
        title={tooltipText}
        data-testid={`ambulance-${ambulanceState.id}`}
        data-ambulance-id={ambulanceState.id}
        data-rotation={smoothedRotation.toFixed(1)}
        data-target-heading={targetHeading.toFixed(1)}
        data-lat={smoothedPosition.lat.toFixed(6)}
        data-lng={smoothedPosition.lng.toFixed(6)}
        data-status={ambulanceState.status}
        data-progress={ambulanceState.progress.toFixed(4)}
        data-path-length={ambulanceState.path?.length || 0}
        data-altitude={smoothedAltitude.toFixed(0)}
        data-flight-phase={ambulanceState.flight_phase || "ground"}
        data-is-airborne={ambulanceState.is_airborne || false}
      >
        {renderIcon()}
        {/* Dual-use indicator - 911 badge (always visible, rotated to fit along vehicle) */}
        {isDualUse && (
          <div
            className="absolute top-1/2 left-[58%] pointer-events-none"
            style={{
              transform: `translate(-50%, -50%) rotate(90deg)`,
            }}
          >
            <div
              className="px-0.5 py-0 rounded text-[8px] font-black text-white bg-black border border-white shadow-md whitespace-nowrap"
              style={{ maxWidth: "40px" }}
              data-testid="dual-use-badge"
            >
              911
            </div>
          </div>
        )}
        {/* Altitude label for air ambulances during climb/descent */}
        {isAirAmbulance && (
          <AltitudeLabel
            altitude={smoothedAltitude}
            phase={ambulanceState.flight_phase}
            parentRotation={smoothedRotation}
          />
        )}
        {/* Pulsing ring for active transport */}
        {ambulanceState.status === "en_route_to_hospital" && (
          <div
            className="absolute inset-0 rounded-full animate-ping opacity-30"
            style={{
              backgroundColor: statusColor,
              transform: `rotate(-${smoothedRotation}deg)`,
            }}
          />
        )}
      </div>
    </OverlayView>
  );
}

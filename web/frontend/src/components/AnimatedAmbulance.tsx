import { useMemo } from "react";
import { OverlayView } from "@react-google-maps/api";
import type { AmbulanceState, FlightPhase } from "../types";
import { useSmoothedPosition } from "../hooks/useSmoothedPosition";
import { useSmoothedAltitude } from "../hooks/useSmoothedAltitude";
import { getStatusColor } from "../constants/colors";
import { HelicopterIcon, FixedWingIcon, AmbulanceIcon, VanIcon } from "./icons";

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

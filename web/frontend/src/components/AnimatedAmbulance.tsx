import { useEffect, useRef } from "react";
import { OverlayView } from "@react-google-maps/api";
import type { AmbulanceState } from "../types";

interface AnimatedAmbulanceProps {
  ambulanceState: AmbulanceState;
}

/**
 * AnimatedAmbulance component renders a moving ambulance marker on the map
 * Color-coded by status with smooth position transitions
 */
export function AnimatedAmbulance({ ambulanceState }: AnimatedAmbulanceProps) {
  const markerRef = useRef<HTMLDivElement>(null);

  // Get color based on status
  const getStatusColor = (status: AmbulanceState["status"]): string => {
    switch (status) {
      case "idle":
        return "#90CAF9"; // Blue - at base
      case "dispatched":
      case "en_route_to_scene":
        return "#FFD54F"; // Yellow - en route to scene
      case "at_scene":
        return "#81C784"; // Green - loading patient
      case "en_route_to_hospital":
        return "#E57373"; // Red - transporting patient
      case "at_hospital":
        return "#BA68C8"; // Purple - at hospital
      case "returning":
        return "#B0BEC5"; // Gray - returning to base
      default:
        return "#90CAF9";
    }
  };

  // Get icon based on vehicle type and status
  const getVehicleIcon = (
    vehicleType: AmbulanceState["vehicle_type"],
    status: AmbulanceState["status"],
  ): string => {
    // At scene or hospital, show medical/facility icons regardless of vehicle type
    if (status === "at_scene") return "⚕️";
    if (status === "at_hospital" || status === "idle") return "🏥";

    // For movement states, differentiate by vehicle type
    switch (vehicleType) {
      case "air":
        return "🚁"; // Helicopter for air ambulance
      case "air_fixed_wing":
        return "✈️"; // Fixed-wing aircraft (e.g., King Air)
      case "ground_cct":
        return "🚑"; // Ambulance (CCT is advanced)
      case "ground_als":
        return "🚑"; // Ambulance (ALS)
      case "ground_bls":
        return "🚐"; // Van (BLS is basic)
      default:
        // Fallback based on status if vehicle type unknown
        return status === "returning" ? "↩️" : "🚑";
    }
  };

  // Get status label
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

  // Animate marker on status change
  useEffect(() => {
    if (markerRef.current) {
      markerRef.current.classList.add("pulse");
      const timer = setTimeout(() => {
        if (markerRef.current) {
          markerRef.current.classList.remove("pulse");
        }
      }, 600);
      return () => clearTimeout(timer);
    }
  }, [ambulanceState.status]);

  const statusColor = getStatusColor(ambulanceState.status);
  const vehicleIcon = getVehicleIcon(
    ambulanceState.vehicle_type,
    ambulanceState.status,
  );
  const statusLabel = getStatusLabel(ambulanceState.status);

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
        return "Ambulance";
    }
  };

  // Get service type label for tooltip
  const getServiceTypeLabel = (
    serviceType?: AmbulanceState["service_type"],
  ): string => {
    switch (serviceType) {
      case "dedicated":
        return "Dedicated";
      case "dual_use":
        return "Dual-Use (911)";
      default:
        return "";
    }
  };

  const vehicleTypeLabel = getVehicleTypeLabel(ambulanceState.vehicle_type);
  const serviceTypeLabel = getServiceTypeLabel(ambulanceState.service_type);
  const operatorLabel = ambulanceState.operator || "";

  // Build tooltip text
  const tooltipParts = [
    ambulanceState.id,
    vehicleTypeLabel,
    serviceTypeLabel,
    operatorLabel,
    statusLabel,
  ].filter(Boolean);
  const tooltipText = tooltipParts.join(" | ");

  // Dual-use ambulances get a dashed border to indicate limited availability
  const isDualUse = ambulanceState.service_type === "dual_use";
  const borderStyle = isDualUse ? "dashed" : "solid";

  return (
    <OverlayView
      position={{
        lat: ambulanceState.position.lat,
        lng: ambulanceState.position.lng,
      }}
      mapPaneName={OverlayView.OVERLAY_MOUSE_TARGET}
    >
      <div
        ref={markerRef}
        className="relative flex flex-col items-center p-2 rounded-xl shadow-[0_2px_8px_rgba(0,0,0,0.2)] transition-all duration-300 ease-in-out cursor-pointer min-w-[60px] border-2 hover:scale-115 hover:shadow-[0_4px_12px_rgba(0,0,0,0.3)] hover:z-[1000]"
        style={{
          backgroundColor: statusColor,
          transform: "translate(-50%, -50%)",
          borderStyle: borderStyle,
          borderColor: isDualUse ? "#FFA500" : "white",
        }}
        title={tooltipText}
      >
        <div className="text-2xl leading-none mb-1">{vehicleIcon}</div>
        <div className="text-[0.7rem] font-semibold text-gray-800 text-center bg-white/90 px-1.5 py-0.5 rounded-lg whitespace-nowrap overflow-hidden text-ellipsis max-w-[80px]">
          {ambulanceState.id}
        </div>
        <div
          className="absolute -bottom-1 -right-1 w-3.5 h-3.5 rounded-full border-2 border-white shadow-[0_2px_4px_rgba(0,0,0,0.2)] animate-blink"
          style={{ backgroundColor: statusColor }}
        />
      </div>
    </OverlayView>
  );
}

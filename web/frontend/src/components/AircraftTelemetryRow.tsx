/**
 * Aircraft Telemetry Row Component
 *
 * Displays real-time flight data for air ambulances in the transfer card:
 * - Aircraft type icon (helicopter or fixed-wing)
 * - Flight phase badge (GROUND, CLIMB, CRUISE, DESCENT, HOVER)
 * - Altitude with direction arrow
 * - Ground speed in knots
 * - Estimated time of arrival
 */

import type { AircraftTelemetry, FlightPhase } from "../types";
import { formatAltitude, getAltitudeArrow } from "../utils/aircraftUtils";

interface AircraftTelemetryRowProps {
  telemetry: AircraftTelemetry;
}

// Phase badge colors using Tailwind classes
const PHASE_COLORS: Record<FlightPhase, string> = {
  ground: "bg-gray-500",
  climb: "bg-cyan-500",
  cruise: "bg-blue-500",
  descent: "bg-orange-500",
  hover: "bg-purple-500",
};

export const AircraftTelemetryRow: React.FC<AircraftTelemetryRowProps> = ({
  telemetry,
}) => {
  const {
    altitude_agl_feet,
    flight_phase,
    ground_speed_knots,
    eta_minutes,
    vehicle_type,
  } = telemetry;

  // Icon based on vehicle type
  const icon = vehicle_type === "air" ? "🚁" : "✈️";

  // Altitude with direction arrow
  const altArrow = getAltitudeArrow(flight_phase);
  const altFormatted = formatAltitude(altitude_agl_feet);

  // Get phase color
  const phaseColor = PHASE_COLORS[flight_phase] ?? "bg-gray-500";

  return (
    <div
      className="flex items-center gap-2 text-xs text-gray-400 mt-1 px-2 py-1 bg-gray-800/50 rounded"
      data-testid="aircraft-telemetry-row"
    >
      {/* Aircraft icon */}
      <span className="text-sm" data-testid="aircraft-icon">
        {icon}
      </span>

      {/* Flight phase badge */}
      <span
        className={`px-1.5 py-0.5 rounded text-[10px] font-semibold text-white ${phaseColor}`}
        data-testid="flight-phase-badge"
      >
        {flight_phase.toUpperCase()}
      </span>

      {/* Altitude */}
      <span className="text-cyan-400" data-testid="altitude-display">
        {altArrow && <span className="mr-0.5">{altArrow}</span>}
        {altFormatted} ft
      </span>

      <span className="text-gray-600">•</span>

      {/* Ground speed */}
      <span className="text-green-400" data-testid="speed-display">
        {ground_speed_knots} kt
      </span>

      <span className="text-gray-600">•</span>

      {/* ETA */}
      <span className="text-yellow-400" data-testid="eta-display">
        ETA: {eta_minutes > 0 ? `${eta_minutes} min` : "--"}
      </span>
    </div>
  );
};

export default AircraftTelemetryRow;

/**
 * Aircraft utility functions for calculating speed and ETA
 */

import type { AmbulanceState, FlightPhase } from "../types";

// Default cruise speeds in knots
const AIRCRAFT_SPEEDS: Record<string, number> = {
  air: 140, // Helicopter: ~140 knots cruise
  air_fixed_wing: 250, // Fixed-wing: ~250 knots cruise
};

// Speed reduction factors by flight phase
const PHASE_SPEED_FACTORS: Record<FlightPhase, number> = {
  ground: 0,
  climb: 0.7, // 70% of cruise during climb
  cruise: 1.0,
  descent: 0.7, // 70% of cruise during descent
  hover: 0,
};

/**
 * Calculate ground speed based on aircraft type and flight phase
 * @param ambulance - The ambulance state containing vehicle type and flight phase
 * @returns Ground speed in knots
 */
export function calculateGroundSpeed(ambulance: AmbulanceState): number {
  if (!ambulance.vehicle_type) return 0;

  const baseSpeed = AIRCRAFT_SPEEDS[ambulance.vehicle_type] ?? 0;
  if (baseSpeed === 0) return 0; // Not an air vehicle

  const phase = ambulance.flight_phase ?? "ground";
  const factor = PHASE_SPEED_FACTORS[phase] ?? 0;

  return Math.round(baseSpeed * factor);
}

/**
 * Calculate estimated time of arrival based on remaining progress
 * @param ambulance - The ambulance state containing progress and flight phase
 * @param estimatedLegMinutes - Estimated total leg time in minutes (default 15)
 * @returns ETA in minutes
 */
export function calculateETA(
  ambulance: AmbulanceState,
  estimatedLegMinutes: number = 15,
): number {
  if (!ambulance.is_airborne || ambulance.flight_phase === "ground") {
    return 0;
  }

  // Calculate remaining distance from progress (0-1)
  const remainingProgress = 1 - (ambulance.progress ?? 0);

  // ETA based on remaining progress and estimated leg time
  return Math.max(0, Math.round(remainingProgress * estimatedLegMinutes));
}

/**
 * Check if an ambulance is an air vehicle
 * @param ambulance - The ambulance state to check
 * @returns True if the ambulance is an air vehicle (helicopter or fixed-wing)
 */
export function isAirVehicle(ambulance: AmbulanceState): boolean {
  return (
    ambulance.vehicle_type === "air" ||
    ambulance.vehicle_type === "air_fixed_wing"
  );
}

/**
 * Format altitude for display
 * Uses K notation for altitudes >= 1000 feet
 * @param altitude - Altitude in feet AGL
 * @returns Formatted altitude string (e.g., "1.5K" or "750")
 */
export function formatAltitude(altitude: number): string {
  if (altitude >= 1000) {
    return `${(altitude / 1000).toFixed(1)}K`;
  }
  return Math.round(altitude).toLocaleString();
}

/**
 * Get the direction arrow for altitude display based on flight phase
 * @param phase - Current flight phase
 * @returns Arrow string ("↑", "↓", or "")
 */
export function getAltitudeArrow(phase: FlightPhase | undefined): string {
  if (phase === "climb") return "↑";
  if (phase === "descent") return "↓";
  return "";
}

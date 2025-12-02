import { useState, useEffect, useRef, useCallback } from "react";
import { lerp, getFrameIndependentFactor } from "../utils/animation";

// Altitude change threshold for teleportation detection (in feet)
// If altitude changes by more than this, snap immediately instead of smoothing
const TELEPORT_THRESHOLD = 5000;

// Smoothing factor for altitude changes
// Higher = faster response, lower = smoother
const ALTITUDE_SMOOTHING_FACTOR = 0.12;

// Throttle state updates to ~30fps to reduce React overhead
const MIN_UPDATE_INTERVAL_MS = 33;

// Threshold for altitude change - below this, skip state update
const ALTITUDE_UPDATE_THRESHOLD = 1; // feet

/**
 * Custom hook for smoothing altitude changes for air ambulances
 * Uses requestAnimationFrame for frame-rate independent animation
 *
 * @param targetAltitude - The target altitude in feet AGL
 * @returns Smoothed altitude value
 */
export function useSmoothedAltitude(targetAltitude: number): number {
  // Track previous altitude to detect teleportation
  const prevAltitudeRef = useRef<number>(targetAltitude);

  // Check if altitude teleported (large jump)
  const altitudeJumped =
    Math.abs(prevAltitudeRef.current - targetAltitude) > TELEPORT_THRESHOLD;

  // Smoothed altitude state
  const [smoothedAltitude, setSmoothedAltitude] =
    useState<number>(targetAltitude);

  // Current interpolated altitude (used by animation loop)
  const currentAltitudeRef = useRef<number>(targetAltitude);

  // Target altitude for animation loop
  const targetAltitudeRef = useRef<number>(targetAltitude);

  const lastTimeRef = useRef<number>(0);
  const lastStateUpdateTimeRef = useRef<number>(0);
  const animationFrameRef = useRef<number>();

  // Track if we need to snap
  const needsSnapRef = useRef<boolean>(false);

  // Track last rendered value to skip unnecessary state updates
  const lastRenderedRef = useRef<number>(targetAltitude);

  // Update refs synchronously during render
  targetAltitudeRef.current = targetAltitude;

  // Handle teleportation
  if (altitudeJumped) {
    currentAltitudeRef.current = targetAltitude;
    prevAltitudeRef.current = targetAltitude;
    needsSnapRef.current = true;
  } else {
    prevAltitudeRef.current = targetAltitude;
    needsSnapRef.current = false;
  }

  // Effect for snap state updates
  useEffect(() => {
    if (needsSnapRef.current) {
      const newAltitude = targetAltitudeRef.current;
      lastRenderedRef.current = newAltitude;
      setSmoothedAltitude(newAltitude);
    }
  }, [altitudeJumped]);

  // Animation loop
  const animate = useCallback((time: number) => {
    if (lastTimeRef.current === 0) {
      lastTimeRef.current = time;
      lastStateUpdateTimeRef.current = time;
    }

    const deltaTime = (time - lastTimeRef.current) / 1000; // Convert to seconds
    lastTimeRef.current = time;

    // Get frame-rate independent smoothing factor
    const altFactor = getFrameIndependentFactor(
      ALTITUDE_SMOOTHING_FACTOR,
      deltaTime,
    );

    const currentAlt = currentAltitudeRef.current;
    const targetAlt = targetAltitudeRef.current;

    // Smoothly interpolate altitude
    const newAltitude = lerp(currentAlt, targetAlt, altFactor);

    // Update current ref (always, for accurate interpolation)
    currentAltitudeRef.current = newAltitude;

    // Throttle state updates to reduce React overhead
    const timeSinceLastUpdate = time - lastStateUpdateTimeRef.current;
    if (timeSinceLastUpdate >= MIN_UPDATE_INTERVAL_MS) {
      // Only update state if value changed meaningfully
      const lastRendered = lastRenderedRef.current;
      const altitudeChanged =
        Math.abs(newAltitude - lastRendered) > ALTITUDE_UPDATE_THRESHOLD;

      if (altitudeChanged) {
        lastRenderedRef.current = newAltitude;
        lastStateUpdateTimeRef.current = time;
        setSmoothedAltitude(newAltitude);
      }
    }

    // Continue animation loop
    animationFrameRef.current = requestAnimationFrame(animate);
  }, []);

  // Start/stop animation loop
  useEffect(() => {
    lastTimeRef.current = 0;
    lastStateUpdateTimeRef.current = 0;
    animationFrameRef.current = requestAnimationFrame(animate);

    return () => {
      if (animationFrameRef.current) {
        cancelAnimationFrame(animationFrameRef.current);
      }
    };
  }, [animate]);

  // If altitude teleported, return target directly for immediate visual response
  if (altitudeJumped) {
    return targetAltitude;
  }

  return smoothedAltitude;
}

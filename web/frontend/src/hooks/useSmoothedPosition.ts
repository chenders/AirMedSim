import { useState, useEffect, useRef, useCallback } from "react";
import {
  lerp,
  getFrameIndependentFactor,
  positionDistance,
} from "../utils/animation";

interface Position {
  lat: number;
  lng: number;
}

interface SmoothedState {
  position: Position;
  rotation: number;
}

// Distance threshold for teleportation detection (in degrees)
// ~0.01 degrees ≈ ~1km at Montana's latitude
const TELEPORT_THRESHOLD = 0.05;

/**
 * Custom hook for smoothing position changes
 * Uses requestAnimationFrame for frame-rate independent animation
 *
 * NOTE: Rotation is NOT smoothed - it's set directly to avoid heading direction bugs.
 * When ambulances transition from idle to moving, smoothing the rotation caused them
 * to briefly point in the wrong direction (interpolating from 0 to the target heading).
 *
 * @param targetPosition - The target position to smooth towards
 * @param targetRotation - The target rotation (heading) - applied directly without smoothing
 * @param smoothingFactor - How fast to smooth position (0-1). Higher = faster. Default 0.15
 * @returns Smoothed position and direct rotation
 */
export function useSmoothedPosition(
  targetPosition: Position,
  targetRotation: number,
  smoothingFactor: number = 0.15,
): SmoothedState {
  // Track previous position to detect teleportation
  const prevPositionRef = useRef<Position>(targetPosition);

  // Check if position teleported (large jump)
  const positionJumped =
    positionDistance(prevPositionRef.current, targetPosition) >
    TELEPORT_THRESHOLD;

  // Initialize state with target values
  const [smoothedPosition, setSmoothedPosition] =
    useState<Position>(targetPosition);

  // Current interpolated position (used by animation loop)
  const currentPositionRef = useRef<Position>(targetPosition);

  // Target position for animation loop to interpolate towards
  const targetPositionRef = useRef<Position>(targetPosition);

  const lastTimeRef = useRef<number>(0);
  const animationFrameRef = useRef<number>();

  // When teleportation detected, update everything SYNCHRONOUSLY during render
  if (positionJumped) {
    currentPositionRef.current = targetPosition;
    targetPositionRef.current = targetPosition;
    prevPositionRef.current = targetPosition;
  }

  // Update target ref and prev position ref when props change
  useEffect(() => {
    if (positionJumped) {
      // State update for teleport case
      setSmoothedPosition(targetPosition);
    }

    // Always keep target ref in sync
    targetPositionRef.current = targetPosition;

    // Update prev position for next comparison
    prevPositionRef.current = targetPosition;
  }, [targetPosition, positionJumped]);

  // Animation loop - only smooths position, not rotation
  const animate = useCallback(
    (time: number) => {
      if (lastTimeRef.current === 0) {
        lastTimeRef.current = time;
      }

      const deltaTime = (time - lastTimeRef.current) / 1000; // Convert to seconds
      lastTimeRef.current = time;

      // Get frame-rate independent smoothing factor
      const factor = getFrameIndependentFactor(smoothingFactor, deltaTime);

      const current = currentPositionRef.current;
      const target = targetPositionRef.current;

      // Smoothly interpolate position only
      const newLat = lerp(current.lat, target.lat, factor);
      const newLng = lerp(current.lng, target.lng, factor);

      // Update current ref
      currentPositionRef.current = { lat: newLat, lng: newLng };

      // Update state (this triggers re-render)
      setSmoothedPosition({ lat: newLat, lng: newLng });

      // Continue animation loop
      animationFrameRef.current = requestAnimationFrame(animate);
    },
    [smoothingFactor],
  );

  // Start/stop animation loop
  useEffect(() => {
    lastTimeRef.current = 0; // Reset time on mount
    animationFrameRef.current = requestAnimationFrame(animate);

    return () => {
      if (animationFrameRef.current) {
        cancelAnimationFrame(animationFrameRef.current);
      }
    };
  }, [animate]);

  // If position teleported, return target position directly
  if (positionJumped) {
    return {
      position: targetPosition,
      rotation: targetRotation, // Always use target rotation directly
    };
  }

  return {
    position: smoothedPosition,
    rotation: targetRotation, // Always use target rotation directly - no smoothing
  };
}

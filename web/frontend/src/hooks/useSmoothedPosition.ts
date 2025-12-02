import { useState, useEffect, useRef, useCallback } from "react";
import {
  lerp,
  lerpAngle,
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

// Rotation smoothing factor - slower than position for more realistic turning
// Aircraft need slower turns than ground vehicles
const ROTATION_SMOOTHING_FACTOR = 0.06;

// Throttle state updates to ~30fps to reduce React overhead
const MIN_UPDATE_INTERVAL_MS = 33; // ~30fps

// Threshold for position/rotation change - below this, skip state update
const POSITION_UPDATE_THRESHOLD = 0.000001; // ~0.1 meters
const ROTATION_UPDATE_THRESHOLD = 0.1; // degrees

/**
 * Custom hook for smoothing position and rotation changes
 * Uses requestAnimationFrame for frame-rate independent animation
 *
 * Rotation smoothing strategy:
 * - When a vehicle transitions from idle (no path, heading=0) to moving,
 *   we snap to the target heading instantly to avoid spinning from 0°
 * - When a vehicle is already moving and changes direction, we smooth
 *   the rotation using lerpAngle for realistic turning
 * - We track "hasValidHeading" to know if the previous heading was meaningful
 *
 * @param targetPosition - The target position to smooth towards
 * @param targetRotation - The target rotation (heading) in degrees
 * @param smoothingFactor - How fast to smooth position (0-1). Higher = faster. Default 0.15
 * @param hasPath - Whether the vehicle currently has a valid path (is moving)
 * @returns Smoothed position and rotation
 */
export function useSmoothedPosition(
  targetPosition: Position,
  targetRotation: number,
  smoothingFactor: number = 0.15,
  hasPath: boolean = true,
): SmoothedState {
  // Track previous position to detect teleportation
  const prevPositionRef = useRef<Position>(targetPosition);

  // Track whether we had a valid heading in the previous frame
  // A heading is "valid" when the vehicle has a path (is moving)
  const hadValidHeadingRef = useRef<boolean>(false);

  // Check if position teleported (large jump)
  const positionJumped =
    positionDistance(prevPositionRef.current, targetPosition) >
    TELEPORT_THRESHOLD;

  // Use a single combined state to ensure batched updates
  const [smoothedState, setSmoothedState] = useState<SmoothedState>({
    position: targetPosition,
    rotation: targetRotation,
  });

  // Current interpolated values (used by animation loop)
  const currentPositionRef = useRef<Position>(targetPosition);
  const currentRotationRef = useRef<number>(targetRotation);

  // Target values for animation loop to interpolate towards
  const targetPositionRef = useRef<Position>(targetPosition);
  const targetRotationRef = useRef<number>(targetRotation);

  const lastTimeRef = useRef<number>(0);
  const lastStateUpdateTimeRef = useRef<number>(0);
  const animationFrameRef = useRef<number>();

  // Track if we need to snap (computed during render, applied in effect)
  const needsSnapRef = useRef<{ position: boolean; rotation: boolean }>({
    position: false,
    rotation: false,
  });

  // Track last rendered values to skip unnecessary state updates
  const lastRenderedRef = useRef<{
    lat: number;
    lng: number;
    rotation: number;
  }>({
    lat: targetPosition.lat,
    lng: targetPosition.lng,
    rotation: targetRotation,
  });

  // Update refs synchronously during render (no setState here)
  // This avoids useEffect dependency on frequently-changing objects

  // Always keep target refs in sync
  targetPositionRef.current = targetPosition;
  targetRotationRef.current = targetRotation;

  // Handle teleportation
  if (positionJumped) {
    currentPositionRef.current = targetPosition;
    prevPositionRef.current = targetPosition;
    currentRotationRef.current = targetRotation;
    needsSnapRef.current = { position: true, rotation: true };
  } else {
    // Update prev position for next comparison
    prevPositionRef.current = targetPosition;
    needsSnapRef.current.position = false;
  }

  // Handle transition from no-path to having-path (idle to moving)
  // In this case, snap to target rotation immediately
  // Note: We only SET the snap flag here, we don't clear it - clearing happens in the effect
  if (hasPath && !hadValidHeadingRef.current) {
    currentRotationRef.current = targetRotation;
    needsSnapRef.current.rotation = true;
  }
  // Only clear rotation snap flag if position also doesn't need snap AND
  // the smoothed rotation is close to the target (within 1 degree)
  const rotationDiff = Math.abs(smoothedState.rotation - targetRotation);
  const normalizedDiff = Math.min(rotationDiff, 360 - rotationDiff);
  if (
    !needsSnapRef.current.position &&
    !positionJumped &&
    normalizedDiff < 1
  ) {
    needsSnapRef.current.rotation = false;
  }

  // Update heading validity tracking
  hadValidHeadingRef.current = hasPath;

  // Effect for snap state updates - only runs when snap is needed
  // Use primitive values in deps to avoid re-running on object reference changes
  useEffect(() => {
    if (needsSnapRef.current.position || needsSnapRef.current.rotation) {
      const newState = {
        position: targetPositionRef.current,
        rotation: targetRotationRef.current,
      };
      lastRenderedRef.current = {
        lat: newState.position.lat,
        lng: newState.position.lng,
        rotation: newState.rotation,
      };
      setSmoothedState(newState);
    }
  }, [positionJumped, hasPath]);

  // Animation loop - smooths both position and rotation
  const animate = useCallback(
    (time: number) => {
      if (lastTimeRef.current === 0) {
        lastTimeRef.current = time;
        lastStateUpdateTimeRef.current = time;
      }

      const deltaTime = (time - lastTimeRef.current) / 1000; // Convert to seconds
      lastTimeRef.current = time;

      // Get frame-rate independent smoothing factors
      const posFactor = getFrameIndependentFactor(smoothingFactor, deltaTime);
      const rotFactor = getFrameIndependentFactor(
        ROTATION_SMOOTHING_FACTOR,
        deltaTime,
      );

      const currentPos = currentPositionRef.current;
      const targetPos = targetPositionRef.current;
      const currentRot = currentRotationRef.current;
      const targetRot = targetRotationRef.current;

      // Smoothly interpolate position
      const newLat = lerp(currentPos.lat, targetPos.lat, posFactor);
      const newLng = lerp(currentPos.lng, targetPos.lng, posFactor);

      // Smoothly interpolate rotation using angular lerp (shortest path)
      const newRotation = lerpAngle(currentRot, targetRot, rotFactor);

      // Update current refs (always, for accurate interpolation)
      currentPositionRef.current = { lat: newLat, lng: newLng };
      currentRotationRef.current = newRotation;

      // Throttle state updates to reduce React overhead
      const timeSinceLastUpdate = time - lastStateUpdateTimeRef.current;
      if (timeSinceLastUpdate >= MIN_UPDATE_INTERVAL_MS) {
        // Only update state if values changed meaningfully
        const lastRendered = lastRenderedRef.current;
        const positionChanged =
          Math.abs(newLat - lastRendered.lat) > POSITION_UPDATE_THRESHOLD ||
          Math.abs(newLng - lastRendered.lng) > POSITION_UPDATE_THRESHOLD;
        const rotationChanged =
          Math.abs(newRotation - lastRendered.rotation) >
          ROTATION_UPDATE_THRESHOLD;

        if (positionChanged || rotationChanged) {
          lastRenderedRef.current = {
            lat: newLat,
            lng: newLng,
            rotation: newRotation,
          };
          lastStateUpdateTimeRef.current = time;
          // Single setState call with combined state
          setSmoothedState({
            position: { lat: newLat, lng: newLng },
            rotation: newRotation,
          });
        }
      }

      // Continue animation loop
      animationFrameRef.current = requestAnimationFrame(animate);
    },
    [smoothingFactor],
  );

  // Start/stop animation loop
  useEffect(() => {
    lastTimeRef.current = 0; // Reset time on mount
    lastStateUpdateTimeRef.current = 0;
    animationFrameRef.current = requestAnimationFrame(animate);

    return () => {
      if (animationFrameRef.current) {
        cancelAnimationFrame(animationFrameRef.current);
      }
    };
  }, [animate]);

  // If position teleported or rotation needs to snap, return target values directly
  // This ensures immediate visual response before the useEffect can run
  if (positionJumped || needsSnapRef.current.rotation) {
    return {
      position: positionJumped ? targetPosition : smoothedState.position,
      rotation: targetRotation,
    };
  }

  return smoothedState;
}

/**
 * Animation utility functions for smooth interpolation
 */

/**
 * Normalize an angle to the [0, 360) range
 */
export function normalizeAngle(angle: number): number {
  const normalized = angle % 360;
  // Handle negative zero case and negative angles
  if (normalized < 0) {
    return normalized + 360;
  }
  // Convert -0 to 0
  return normalized === 0 ? 0 : normalized;
}

/**
 * Linear interpolation between two values
 * @param a - Start value
 * @param b - End value
 * @param t - Interpolation factor (0-1)
 */
export function lerp(a: number, b: number, t: number): number {
  return a + (b - a) * t;
}

/**
 * Interpolate between two angles using the shortest path
 * Handles the 0°/360° wraparound correctly
 * @param from - Start angle in degrees
 * @param to - End angle in degrees
 * @param t - Interpolation factor (0-1)
 */
export function lerpAngle(from: number, to: number, t: number): number {
  // Normalize both angles
  from = normalizeAngle(from);
  to = normalizeAngle(to);

  // Calculate the shortest path
  let diff = to - from;

  // If diff is more than 180, go the other way
  // Note: At exactly ±180°, we take the positive (clockwise) direction
  // due to the else-if structure. This is arbitrary but deterministic.
  if (diff > 180) {
    diff -= 360;
  } else if (diff < -180) {
    diff += 360;
  }

  return normalizeAngle(from + diff * t);
}

/**
 * Calculate frame-rate independent smoothing factor
 * @param baseFactor - Base smoothing factor (0-1), higher = faster smoothing
 * @param deltaTime - Time since last frame in seconds
 * @returns Adjusted smoothing factor for this frame
 */
export function getFrameIndependentFactor(
  baseFactor: number,
  deltaTime: number,
): number {
  // Adjust for frame rate: at 60fps, deltaTime ≈ 0.0167s
  // We want consistent smoothing regardless of frame rate
  // Using exponential decay: factor = 1 - (1 - baseFactor)^(deltaTime * 60)
  return 1 - Math.pow(1 - baseFactor, deltaTime * 60);
}

/**
 * Calculate distance between two positions (in degrees, approximate)
 * Used to detect large jumps that should bypass smoothing
 *
 * Note: Uses simple Euclidean distance in degrees with latitude adjustment.
 * At Montana's latitude (~46°), this provides reasonable accuracy for
 * teleportation detection without complex spherical math.
 */
export function positionDistance(
  a: { lat: number; lng: number },
  b: { lat: number; lng: number },
): number {
  const dLat = b.lat - a.lat;
  const dLng = b.lng - a.lng;
  // Adjust longitude by cosine of average latitude for better accuracy
  const avgLatRad = ((a.lat + b.lat) / 2) * (Math.PI / 180);
  const adjustedDLng = dLng * Math.cos(avgLatRad);
  return Math.sqrt(dLat * dLat + adjustedDLng * adjustedDLng);
}

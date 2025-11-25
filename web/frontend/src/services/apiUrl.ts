/**
 * Compute API base URL from location components.
 *
 * Rules:
 * 1. Standard ports (80/443/empty) → same origin (production)
 * 2. Non-standard ports + envApiUrl → use env var (local dev with custom URL)
 * 3. Non-standard ports, no env → hostname:9000 (local dev default)
 */
export const computeApiBaseUrl = (
  hostname: string,
  protocol: string,
  port: string,
  envApiUrl?: string,
): string => {
  // Check if we're running on standard ports (production/staging)
  const isStandardPort = !port || port === "80" || port === "443";

  // For standard ports, always use same origin (reverse proxy handles routing)
  // This ensures production builds use the correct host regardless of build-time env vars
  if (isStandardPort) {
    return `${protocol}//${hostname}`;
  }

  // Only use env var for local development (non-standard ports)
  if (envApiUrl) {
    return envApiUrl;
  }

  // Fallback for local development: use port 9000 for API
  return `${protocol}//${hostname}:9000`;
};

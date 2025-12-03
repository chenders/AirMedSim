import { describe, it, expect } from "vitest";
import type { Hospital } from "../types";

// Extract the pure functions from SimulationViewer for testing
// These are internal functions but we can test the logic

const FALLBACK_CENTER = { lat: 46.8797, lng: -110.3626 };
const DEFAULT_ZOOM = 7;

/**
 * Calculate the geographic center of a set of hospitals
 */
function calculateMapCenter(hospitals: Hospital[]): {
  lat: number;
  lng: number;
} {
  if (!hospitals || hospitals.length === 0) {
    return FALLBACK_CENTER;
  }

  const sum = hospitals.reduce(
    (acc, h) => ({
      lat: acc.lat + h.latitude,
      lng: acc.lng + h.longitude,
    }),
    { lat: 0, lng: 0 },
  );

  return {
    lat: sum.lat / hospitals.length,
    lng: sum.lng / hospitals.length,
  };
}

/**
 * Calculate appropriate zoom level based on geographic spread
 */
function calculateZoom(hospitals: Hospital[]): number {
  if (!hospitals || hospitals.length < 2) {
    return DEFAULT_ZOOM;
  }

  const lats = hospitals.map((h) => h.latitude);
  const lngs = hospitals.map((h) => h.longitude);

  const latSpread = Math.max(...lats) - Math.min(...lats);
  const lngSpread = Math.max(...lngs) - Math.min(...lngs);
  const maxSpread = Math.max(latSpread, lngSpread);

  if (maxSpread > 8) return 5;
  if (maxSpread > 4) return 6;
  if (maxSpread > 2) return 7;
  if (maxSpread > 1) return 8;
  if (maxSpread > 0.6) return 9;
  if (maxSpread > 0.3) return 10;
  if (maxSpread > 0.15) return 11;
  if (maxSpread > 0.07) return 12;
  return 13;
}

// Helper to create test hospitals
const createHospital = (id: string, lat: number, lng: number): Hospital => ({
  id,
  name: `Hospital ${id}`,
  latitude: lat,
  longitude: lng,
  city: "Test City",
  type: "Acute Care",
  total_beds: 100,
  has_emergency: true,
});

describe("calculateMapCenter", () => {
  it("returns fallback center for empty hospital list", () => {
    const center = calculateMapCenter([]);
    expect(center).toEqual(FALLBACK_CENTER);
  });

  it("returns fallback center for undefined hospitals", () => {
    const center = calculateMapCenter(undefined as unknown as Hospital[]);
    expect(center).toEqual(FALLBACK_CENTER);
  });

  it("returns single hospital location as center", () => {
    const hospitals = [createHospital("1", 40.0, -75.0)];
    const center = calculateMapCenter(hospitals);
    expect(center.lat).toBeCloseTo(40.0, 4);
    expect(center.lng).toBeCloseTo(-75.0, 4);
  });

  it("returns average of two hospitals", () => {
    const hospitals = [
      createHospital("1", 40.0, -75.0),
      createHospital("2", 42.0, -77.0),
    ];
    const center = calculateMapCenter(hospitals);
    expect(center.lat).toBeCloseTo(41.0, 4);
    expect(center.lng).toBeCloseTo(-76.0, 4);
  });

  it("correctly centers Phoenix area hospitals", () => {
    // Phoenix metro area hospitals
    const hospitals = [
      createHospital("1", 33.4484, -112.074), // Downtown Phoenix
      createHospital("2", 33.5387, -112.1859), // North Phoenix
      createHospital("3", 33.3062, -111.8413), // Chandler
    ];
    const center = calculateMapCenter(hospitals);

    // Should be roughly central Phoenix area
    expect(center.lat).toBeGreaterThan(33.3);
    expect(center.lat).toBeLessThan(33.6);
    expect(center.lng).toBeGreaterThan(-112.2);
    expect(center.lng).toBeLessThan(-111.8);
  });

  it("correctly centers Montgomery County PA hospitals", () => {
    // Montgomery County, PA hospitals
    const hospitals = [
      createHospital("1", 40.1543, -75.3862), // Norristown area
      createHospital("2", 40.0792, -75.2893), // King of Prussia
      createHospital("3", 40.2098, -75.4156), // Lansdale area
    ];
    const center = calculateMapCenter(hospitals);

    // Should be roughly central Montgomery County
    expect(center.lat).toBeGreaterThan(40.0);
    expect(center.lat).toBeLessThan(40.3);
    expect(center.lng).toBeGreaterThan(-75.5);
    expect(center.lng).toBeLessThan(-75.2);
  });
});

describe("calculateZoom", () => {
  it("returns default zoom for empty hospital list", () => {
    const zoom = calculateZoom([]);
    expect(zoom).toBe(DEFAULT_ZOOM);
  });

  it("returns default zoom for single hospital", () => {
    const hospitals = [createHospital("1", 40.0, -75.0)];
    const zoom = calculateZoom(hospitals);
    expect(zoom).toBe(DEFAULT_ZOOM);
  });

  it("returns high zoom for closely spaced hospitals (city scale)", () => {
    // Hospitals within ~2 miles
    const hospitals = [
      createHospital("1", 40.0, -75.0),
      createHospital("2", 40.02, -75.02),
    ];
    const zoom = calculateZoom(hospitals);
    expect(zoom).toBeGreaterThanOrEqual(12);
  });

  it("returns medium zoom for county-scale spread", () => {
    // Hospitals spread across ~30 miles (Montgomery County scale)
    const hospitals = [
      createHospital("1", 40.0, -75.2),
      createHospital("2", 40.3, -75.5),
    ];
    const zoom = calculateZoom(hospitals);
    expect(zoom).toBeGreaterThanOrEqual(9);
    expect(zoom).toBeLessThanOrEqual(11);
  });

  it("returns low zoom for state-scale spread", () => {
    // Hospitals spread across Montana (~500+ miles)
    const hospitals = [
      createHospital("1", 45.0, -104.0), // East Montana
      createHospital("2", 48.0, -116.0), // West Montana
    ];
    const zoom = calculateZoom(hospitals);
    expect(zoom).toBeLessThanOrEqual(6);
  });

  it("returns appropriate zoom for Phoenix metro area", () => {
    // Phoenix metro spread (~40-50 miles)
    const hospitals = [
      createHospital("1", 33.4484, -112.074),
      createHospital("2", 33.6119, -112.1133),
      createHospital("3", 33.3062, -111.8413),
    ];
    const zoom = calculateZoom(hospitals);
    expect(zoom).toBeGreaterThanOrEqual(9);
    expect(zoom).toBeLessThanOrEqual(11);
  });
});

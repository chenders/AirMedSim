import { describe, it, expect } from "vitest";
import { interpolatePosition } from "./mapUtils";

describe("mapUtils", () => {
  describe("interpolatePosition", () => {
    it("should return start position when progress is 0", () => {
      const from = { lat: 46.0, lng: -110.0 };
      const to = { lat: 47.0, lng: -111.0 };
      const result = interpolatePosition(from, to, 0);
      expect(result).toEqual(from);
    });

    it("should return end position when progress is 1", () => {
      const from = { lat: 46.0, lng: -110.0 };
      const to = { lat: 47.0, lng: -111.0 };
      const result = interpolatePosition(from, to, 1);
      expect(result).toEqual(to);
    });

    it("should return midpoint when progress is 0.5", () => {
      const from = { lat: 46.0, lng: -110.0 };
      const to = { lat: 48.0, lng: -112.0 };
      const result = interpolatePosition(from, to, 0.5);
      expect(result).toEqual({ lat: 47.0, lng: -111.0 });
    });

    it("should interpolate correctly at 0.25 progress", () => {
      const from = { lat: 40.0, lng: -100.0 };
      const to = { lat: 44.0, lng: -104.0 };
      const result = interpolatePosition(from, to, 0.25);
      expect(result.lat).toBeCloseTo(41.0);
      expect(result.lng).toBeCloseTo(-101.0);
    });

    it("should handle negative latitude changes", () => {
      const from = { lat: 47.0, lng: -110.0 };
      const to = { lat: 45.0, lng: -108.0 };
      const result = interpolatePosition(from, to, 0.5);
      expect(result).toEqual({ lat: 46.0, lng: -109.0 });
    });

    it("should handle same start and end positions", () => {
      const position = { lat: 46.0, lng: -110.0 };
      const result = interpolatePosition(position, position, 0.5);
      expect(result).toEqual(position);
    });
  });
});

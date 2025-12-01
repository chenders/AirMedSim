import { describe, it, expect, beforeAll } from "vitest";
import { interpolatePosition, createMarkerIcon } from "./mapUtils";

// Mock Google Maps API with class constructors
beforeAll(() => {
  globalThis.google = {
    maps: {
      Size: class {
        width: number;
        height: number;
        constructor(width: number, height: number) {
          this.width = width;
          this.height = height;
        }
        equals(other: google.maps.Size): boolean {
          return this.width === other.width && this.height === other.height;
        }
      },
      Point: class {
        x: number;
        y: number;
        constructor(x: number, y: number) {
          this.x = x;
          this.y = y;
        }
        equals(other: google.maps.Point): boolean {
          return this.x === other.x && this.y === other.y;
        }
      },
    },
  } as typeof google;
});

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

  describe("createMarkerIcon", () => {
    it("should return an icon object with url property", () => {
      const icon = createMarkerIcon("#ff0000");
      expect(icon.url).toBeDefined();
      expect(typeof icon.url).toBe("string");
    });

    it("should include the color in the SVG data URL", () => {
      const color = "#3b82f6";
      const icon = createMarkerIcon(color);
      // URL should be a data URI containing the encoded SVG
      expect(icon.url).toContain("data:image/svg+xml");
      // The encoded URL should contain our color
      expect(decodeURIComponent(icon.url)).toContain(color);
    });

    it("should create a properly sized icon", () => {
      const icon = createMarkerIcon("#000000");
      expect(icon.scaledSize).toEqual({ width: 20, height: 20 });
    });

    it("should center the anchor point", () => {
      const icon = createMarkerIcon("#000000");
      expect(icon.anchor).toEqual({ x: 10, y: 10 });
    });

    it("should create valid SVG with circle element", () => {
      const icon = createMarkerIcon("#22c55e");
      const decodedUrl = decodeURIComponent(icon.url);
      expect(decodedUrl).toContain("<circle");
      expect(decodedUrl).toContain('stroke="white"');
      expect(decodedUrl).toContain('stroke-width="2"');
    });
  });
});

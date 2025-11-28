import { describe, it, expect } from "vitest";
import {
  normalizeAngle,
  lerp,
  lerpAngle,
  getFrameIndependentFactor,
  positionDistance,
} from "./animation";

describe("normalizeAngle", () => {
  it("should keep angles in [0, 360) unchanged", () => {
    expect(normalizeAngle(0)).toBe(0);
    expect(normalizeAngle(90)).toBe(90);
    expect(normalizeAngle(180)).toBe(180);
    expect(normalizeAngle(270)).toBe(270);
    expect(normalizeAngle(359)).toBe(359);
  });

  it("should normalize 360 to 0", () => {
    expect(normalizeAngle(360)).toBe(0);
  });

  it("should normalize angles > 360", () => {
    expect(normalizeAngle(450)).toBe(90);
    expect(normalizeAngle(720)).toBe(0);
    expect(normalizeAngle(725)).toBe(5);
  });

  it("should normalize negative angles", () => {
    expect(normalizeAngle(-90)).toBe(270);
    expect(normalizeAngle(-180)).toBe(180);
    expect(normalizeAngle(-270)).toBe(90);
    expect(normalizeAngle(-360)).toBe(0);
    expect(normalizeAngle(-450)).toBe(270);
  });
});

describe("lerp", () => {
  it("should return start value at t=0", () => {
    expect(lerp(0, 100, 0)).toBe(0);
    expect(lerp(50, 150, 0)).toBe(50);
  });

  it("should return end value at t=1", () => {
    expect(lerp(0, 100, 1)).toBe(100);
    expect(lerp(50, 150, 1)).toBe(150);
  });

  it("should interpolate linearly", () => {
    expect(lerp(0, 100, 0.5)).toBe(50);
    expect(lerp(0, 100, 0.25)).toBe(25);
    expect(lerp(0, 100, 0.75)).toBe(75);
  });

  it("should handle negative values", () => {
    expect(lerp(-100, 100, 0.5)).toBe(0);
    expect(lerp(-50, -10, 0.5)).toBe(-30);
  });

  it("should extrapolate when t > 1 or t < 0", () => {
    expect(lerp(0, 100, 2)).toBe(200);
    expect(lerp(0, 100, -1)).toBe(-100);
  });
});

describe("lerpAngle", () => {
  it("should return start angle at t=0", () => {
    expect(lerpAngle(0, 90, 0)).toBe(0);
    expect(lerpAngle(45, 135, 0)).toBe(45);
  });

  it("should return end angle at t=1", () => {
    expect(lerpAngle(0, 90, 1)).toBe(90);
    expect(lerpAngle(45, 135, 1)).toBe(135);
  });

  it("should interpolate linearly for normal cases", () => {
    expect(lerpAngle(0, 90, 0.5)).toBe(45);
    expect(lerpAngle(0, 180, 0.5)).toBe(90);
  });

  it("should take shortest path across 0/360 boundary", () => {
    // From 350 to 10 should go through 0 (20 degrees), not backwards (340 degrees)
    expect(lerpAngle(350, 10, 0.5)).toBe(0);
    expect(lerpAngle(350, 10, 0.25)).toBe(355);
    expect(lerpAngle(350, 10, 0.75)).toBe(5);
  });

  it("should handle reverse direction across boundary", () => {
    // From 10 to 350 should go through 0 backwards
    expect(lerpAngle(10, 350, 0.5)).toBe(0);
    expect(lerpAngle(10, 350, 0.25)).toBe(5);
    expect(lerpAngle(10, 350, 0.75)).toBe(355);
  });

  it("should handle 180 degree difference", () => {
    // At exactly 180 degrees, it could go either way
    // The algorithm should consistently pick one direction
    const result = lerpAngle(0, 180, 0.5);
    expect(result).toBe(90);
  });

  it("should normalize negative input angles", () => {
    expect(lerpAngle(-10, 10, 0.5)).toBe(0);
    // -90 normalized = 270, to 90 is equidistant both ways (180°)
    // Algorithm goes through 180 in this case
    expect(lerpAngle(-90, 90, 0.5)).toBe(180);
  });
});

describe("getFrameIndependentFactor", () => {
  it("should return baseFactor at 60fps (deltaTime ≈ 0.0167)", () => {
    const factor = getFrameIndependentFactor(0.15, 1 / 60);
    // At 60fps, should be approximately equal to baseFactor
    expect(factor).toBeCloseTo(0.15, 2);
  });

  it("should return higher factor for longer deltaTime", () => {
    const factor30fps = getFrameIndependentFactor(0.15, 1 / 30);
    const factor60fps = getFrameIndependentFactor(0.15, 1 / 60);
    expect(factor30fps).toBeGreaterThan(factor60fps);
  });

  it("should approach 1 for very large deltaTime", () => {
    const factor = getFrameIndependentFactor(0.15, 1); // 1 second
    expect(factor).toBeGreaterThan(0.99);
  });

  it("should return 0 for deltaTime of 0", () => {
    const factor = getFrameIndependentFactor(0.15, 0);
    expect(factor).toBe(0);
  });
});

describe("positionDistance", () => {
  it("should return 0 for same position", () => {
    const pos = { lat: 45.0, lng: -110.0 };
    expect(positionDistance(pos, pos)).toBe(0);
  });

  it("should calculate distance with latitude adjustment", () => {
    // At equator (lat 0), cos(0) = 1, so longitude is not adjusted
    const a = { lat: 0, lng: 0 };
    const b = { lat: 3, lng: 4 };
    // With lat adjustment at avg lat 1.5°: cos(1.5° rad) ≈ 0.9997
    // So adjusted dLng ≈ 3.999, and sqrt(3^2 + 3.999^2) ≈ 4.999
    const dist = positionDistance(a, b);
    expect(dist).toBeCloseTo(5, 1); // Close to 5 at low latitudes
  });

  it("should handle small distances at higher latitudes", () => {
    // At Montana's latitude (~45°), longitude degrees are compressed
    const a = { lat: 45.0, lng: -110.0 };
    const b = { lat: 45.001, lng: -110.001 };
    const dist = positionDistance(a, b);
    // cos(45°) ≈ 0.707, so lng contribution is reduced
    // Expected: sqrt(0.001^2 + (0.001*0.707)^2) ≈ sqrt(0.000001 + 0.0000005) ≈ 0.00122
    expect(dist).toBeCloseTo(0.00122, 4);
  });

  it("should give smaller distances for same degree change at higher latitudes", () => {
    // Same 1° longitude change at different latitudes
    const equator = positionDistance({ lat: 0, lng: 0 }, { lat: 0, lng: 1 });
    const montana = positionDistance({ lat: 45, lng: 0 }, { lat: 45, lng: 1 });
    // Montana should show smaller distance due to latitude adjustment
    expect(montana).toBeLessThan(equator);
    expect(montana).toBeCloseTo(equator * Math.cos((45 * Math.PI) / 180), 3);
  });
});

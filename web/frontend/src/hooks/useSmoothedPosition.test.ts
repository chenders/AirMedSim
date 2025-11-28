import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { renderHook, act, waitFor } from "@testing-library/react";
import { useSmoothedPosition } from "./useSmoothedPosition";

describe("useSmoothedPosition", () => {
  let rafCallbacks: ((time: number) => void)[] = [];
  let rafId = 0;
  let currentTime = 0;

  beforeEach(() => {
    rafCallbacks = [];
    rafId = 0;
    currentTime = 0;

    // Mock requestAnimationFrame to collect callbacks
    vi.spyOn(window, "requestAnimationFrame").mockImplementation((cb) => {
      rafId++;
      rafCallbacks.push(cb);
      return rafId;
    });

    vi.spyOn(window, "cancelAnimationFrame").mockImplementation(() => {
      // Clear callbacks on cancel
    });
  });

  afterEach(() => {
    vi.restoreAllMocks();
    rafCallbacks = [];
  });

  // Helper to simulate RAF frames
  const advanceFrame = (deltaMs: number) => {
    currentTime += deltaMs;
    const callbacks = [...rafCallbacks];
    rafCallbacks = [];
    callbacks.forEach((cb) => cb(currentTime));
  };

  it("should initialize with target position", () => {
    const { result } = renderHook(() =>
      useSmoothedPosition({ lat: 45.0, lng: -110.0 }, 0),
    );

    expect(result.current.position.lat).toBe(45.0);
    expect(result.current.position.lng).toBe(-110.0);
  });

  it("should smoothly interpolate position over time", async () => {
    const { result, rerender } = renderHook(
      ({ pos }) => useSmoothedPosition(pos, 0, 0.15),
      {
        initialProps: { pos: { lat: 45.0, lng: -110.0 } },
      },
    );

    // Change target position
    rerender({ pos: { lat: 46.0, lng: -111.0 } });

    // Simulate several animation frames
    act(() => {
      advanceFrame(16);
      advanceFrame(16);
      advanceFrame(16);
    });

    // Wait for state to update
    await waitFor(() => {
      // Position should be moving towards target
      expect(result.current.position.lat).toBeGreaterThan(45.0);
    });
  });

  describe("Rotation (No Smoothing)", () => {
    // Rotation is NOT smoothed - it's applied directly to avoid heading direction bugs.
    // When ambulances transition from idle to moving, smoothing the rotation caused them
    // to briefly point in the wrong direction (interpolating from 0 to the target heading).

    it("should set rotation directly to target without smoothing", () => {
      const { result, rerender } = renderHook(
        ({ pos, rot }) => useSmoothedPosition(pos, rot, 0.5),
        {
          initialProps: { pos: { lat: 45.0, lng: -110.0 }, rot: 0 },
        },
      );

      // Update with different rotation
      rerender({ pos: { lat: 45.01, lng: -110.0 }, rot: -90 });

      // Rotation should immediately match target (no smoothing)
      expect(result.current.rotation).toBe(-90);
    });

    it("should immediately reflect rotation changes", () => {
      const { result, rerender } = renderHook(
        ({ pos, rot }) => useSmoothedPosition(pos, rot, 0.5),
        {
          initialProps: { pos: { lat: 45.0, lng: -110.0 }, rot: 0 },
        },
      );

      // Test various rotation values - all should be immediate
      const rotations = [-90, 45, 180, -135, 0];
      for (const rot of rotations) {
        rerender({ pos: { lat: 45.0, lng: -110.0 }, rot });
        expect(result.current.rotation).toBe(rot);
      }
    });

    it("should keep rotation stable when target doesn't change", () => {
      const { result, rerender } = renderHook(
        ({ pos, rot }) => useSmoothedPosition(pos, rot, 0.5),
        {
          initialProps: { pos: { lat: 45.0, lng: -110.0 }, rot: 45 },
        },
      );

      // Small position change but same rotation
      rerender({ pos: { lat: 45.00001, lng: -110.0 }, rot: 45 });

      // Rotation should stay at 45
      expect(result.current.rotation).toBe(45);
    });

    it("should maintain rotation during continuous position updates", () => {
      const { result, rerender } = renderHook(
        ({ pos, rot }) => useSmoothedPosition(pos, rot, 0.8),
        {
          initialProps: { pos: { lat: 45.0, lng: -110.0 }, rot: -90 },
        },
      );

      // Simulate continuous northward movement with consistent heading
      const updates = [
        { pos: { lat: 45.005, lng: -110.0 }, rot: -90 },
        { pos: { lat: 45.01, lng: -110.0 }, rot: -90 },
        { pos: { lat: 45.015, lng: -110.0 }, rot: -90 },
      ];

      for (const update of updates) {
        rerender(update);
        // Rotation should always match target exactly
        expect(result.current.rotation).toBe(-90);
      }
    });
  });

  it("should reset position immediately on teleportation (large position jump)", () => {
    const { result, rerender } = renderHook(
      ({ pos }) => useSmoothedPosition(pos, 0, 0.15),
      {
        initialProps: { pos: { lat: 45.0, lng: -110.0 } },
      },
    );

    // Large position jump (teleportation) - exceeds TELEPORT_THRESHOLD of 0.05
    rerender({ pos: { lat: 47.0, lng: -112.0 } });

    // Position should jump immediately (no smoothing for large jumps)
    expect(result.current.position.lat).toBe(47.0);
    expect(result.current.position.lng).toBe(-112.0);
  });

  it("should cleanup animation frame on unmount", () => {
    const cancelSpy = vi.spyOn(window, "cancelAnimationFrame");

    const { unmount } = renderHook(() =>
      useSmoothedPosition({ lat: 45.0, lng: -110.0 }, 0),
    );

    unmount();

    expect(cancelSpy).toHaveBeenCalled();
  });
});

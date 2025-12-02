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

  describe("Rotation Smoothing", () => {
    // Rotation IS smoothed when vehicle is moving (hasPath=true)
    // When transitioning from idle to moving (hasPath false->true), rotation snaps
    // to avoid spinning from arbitrary default heading

    it("should snap rotation when transitioning from no-path to having-path", () => {
      const { result, rerender } = renderHook(
        ({ pos, rot, hasPath }) => useSmoothedPosition(pos, rot, 0.5, hasPath),
        {
          initialProps: {
            pos: { lat: 45.0, lng: -110.0 },
            rot: 0,
            hasPath: false,
          },
        },
      );

      // Transition from idle (no path) to moving (has path) with new rotation
      rerender({ pos: { lat: 45.01, lng: -110.0 }, rot: -90, hasPath: true });

      // Rotation should snap immediately (no smoothing for idle->moving transition)
      expect(result.current.rotation).toBe(-90);
    });

    it("should smooth rotation when already moving (hasPath stays true)", async () => {
      const { result, rerender } = renderHook(
        ({ pos, rot, hasPath }) => useSmoothedPosition(pos, rot, 0.5, hasPath),
        {
          initialProps: {
            pos: { lat: 45.0, lng: -110.0 },
            rot: 0,
            hasPath: true,
          },
        },
      );

      // Change rotation while still moving
      rerender({ pos: { lat: 45.01, lng: -110.0 }, rot: 90, hasPath: true });

      // Simulate animation frames for smoothing (need >33ms for throttle)
      act(() => {
        advanceFrame(20);
        advanceFrame(20);
        advanceFrame(20);
      });

      // Rotation should be moving towards target (smoothed)
      await waitFor(() => {
        expect(result.current.rotation).toBeGreaterThan(0);
        expect(result.current.rotation).toBeLessThan(90);
      });
    });

    it("should keep rotation stable when target doesn't change", () => {
      const { result, rerender } = renderHook(
        ({ pos, rot, hasPath }) => useSmoothedPosition(pos, rot, 0.5, hasPath),
        {
          initialProps: {
            pos: { lat: 45.0, lng: -110.0 },
            rot: 45,
            hasPath: true,
          },
        },
      );

      // Small position change but same rotation
      rerender({ pos: { lat: 45.00001, lng: -110.0 }, rot: 45, hasPath: true });

      // Rotation should stay at 45
      expect(result.current.rotation).toBe(45);
    });

    it("should maintain rotation during continuous position updates with same heading", async () => {
      const { result, rerender } = renderHook(
        ({ pos, rot, hasPath }) => useSmoothedPosition(pos, rot, 0.8, hasPath),
        {
          // Use 270 which is equivalent to -90 but already normalized
          initialProps: {
            pos: { lat: 45.0, lng: -110.0 },
            rot: 270,
            hasPath: true,
          },
        },
      );

      // Simulate continuous northward movement with consistent heading
      const updates = [
        { pos: { lat: 45.005, lng: -110.0 }, rot: 270, hasPath: true },
        { pos: { lat: 45.01, lng: -110.0 }, rot: 270, hasPath: true },
        { pos: { lat: 45.015, lng: -110.0 }, rot: 270, hasPath: true },
      ];

      for (const update of updates) {
        rerender(update);
        act(() => {
          advanceFrame(16);
        });
      }

      // Rotation should converge to target (270 degrees = -90 normalized)
      await waitFor(() => {
        expect(Math.abs(result.current.rotation - 270)).toBeLessThan(1);
      });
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

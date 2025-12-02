import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { renderHook, act, waitFor } from "@testing-library/react";
import { useSmoothedAltitude } from "./useSmoothedAltitude";

describe("useSmoothedAltitude", () => {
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

  it("should initialize with target altitude", () => {
    const { result } = renderHook(() => useSmoothedAltitude(1500));

    expect(result.current).toBe(1500);
  });

  it("should smoothly interpolate altitude over time", async () => {
    const { result, rerender } = renderHook(
      ({ altitude }) => useSmoothedAltitude(altitude),
      {
        initialProps: { altitude: 0 },
      },
    );

    // Change target altitude (simulating climb)
    rerender({ altitude: 1500 });

    // Simulate several animation frames (need >33ms for throttle)
    act(() => {
      advanceFrame(40);
      advanceFrame(40);
      advanceFrame(40);
    });

    // Wait for state to update
    await waitFor(() => {
      // Altitude should be moving towards target
      expect(result.current).toBeGreaterThan(0);
      expect(result.current).toBeLessThan(1500);
    });
  });

  it("should snap altitude immediately on teleportation (large altitude jump)", () => {
    const { result, rerender } = renderHook(
      ({ altitude }) => useSmoothedAltitude(altitude),
      {
        initialProps: { altitude: 1500 },
      },
    );

    // Large altitude jump - exceeds TELEPORT_THRESHOLD of 5000
    rerender({ altitude: 8000 });

    // Altitude should jump immediately (no smoothing for large jumps)
    expect(result.current).toBe(8000);
  });

  it("should smooth small altitude changes", async () => {
    const { result, rerender } = renderHook(
      ({ altitude }) => useSmoothedAltitude(altitude),
      {
        initialProps: { altitude: 1500 },
      },
    );

    // Small altitude change (below teleport threshold)
    rerender({ altitude: 2000 });

    // Simulate multiple animation frames to allow smoothing
    // Each frame moves ~12% of the remaining distance (ALTITUDE_SMOOTHING_FACTOR = 0.12)
    act(() => {
      advanceFrame(40);
      advanceFrame(40);
      advanceFrame(40);
      advanceFrame(40);
      advanceFrame(40);
    });

    // Altitude should be moving towards target (not immediately at target)
    await waitFor(() => {
      expect(result.current).toBeGreaterThanOrEqual(1500);
      expect(result.current).toBeLessThanOrEqual(2000);
      // After several frames, should have moved noticeably
      expect(result.current).toBeGreaterThan(1550);
    });
  });

  it("should handle descent (decreasing altitude)", async () => {
    const { result, rerender } = renderHook(
      ({ altitude }) => useSmoothedAltitude(altitude),
      {
        initialProps: { altitude: 1500 },
      },
    );

    // Simulate descent
    rerender({ altitude: 500 });

    // Simulate animation frames
    act(() => {
      advanceFrame(40);
      advanceFrame(40);
    });

    // Altitude should be moving down towards target
    await waitFor(() => {
      expect(result.current).toBeLessThan(1500);
      expect(result.current).toBeGreaterThan(500);
    });
  });

  it("should converge to target altitude over multiple frames", async () => {
    const { result, rerender } = renderHook(
      ({ altitude }) => useSmoothedAltitude(altitude),
      {
        initialProps: { altitude: 0 },
      },
    );

    // Set target altitude
    rerender({ altitude: 1000 });

    // Simulate many animation frames to allow convergence
    for (let i = 0; i < 50; i++) {
      act(() => {
        advanceFrame(40);
      });
    }

    // Should be very close to target after many frames
    await waitFor(() => {
      expect(Math.abs(result.current - 1000)).toBeLessThan(10);
    });
  });

  it("should cleanup animation frame on unmount", () => {
    const cancelSpy = vi.spyOn(window, "cancelAnimationFrame");

    const { unmount } = renderHook(() => useSmoothedAltitude(1500));

    unmount();

    expect(cancelSpy).toHaveBeenCalled();
  });

  it("should handle zero altitude", () => {
    const { result } = renderHook(() => useSmoothedAltitude(0));

    expect(result.current).toBe(0);
  });

  it("should handle negative altitude gracefully", () => {
    // Edge case: negative altitude (below ground level)
    const { result } = renderHook(() => useSmoothedAltitude(-100));

    expect(result.current).toBe(-100);
  });
});

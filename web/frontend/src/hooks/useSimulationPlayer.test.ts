/**
 * Unit tests for simulation player ambulance state logic.
 *
 * Tests the core ambulance position calculation logic to prevent teleportation bugs.
 * The simulation player processes events to determine ambulance positions
 * through 6 distinct phases of a transfer lifecycle:
 *
 * 1. idle - At base, waiting for dispatch
 * 2. en_route_to_scene - Traveling from base to patient pickup
 * 3. at_scene - Loading patient
 * 4. en_route_to_hospital - Transporting patient to destination
 * 5. at_hospital - Patient handoff
 * 6. returning - Traveling back to base
 *
 * The state machine must handle:
 * - Event ordering by timestamp
 * - Transfer ID matching for multi-transfer scenarios
 * - Missing events (graceful degradation)
 * - Position interpolation between waypoints
 */

import { describe, it, expect } from "vitest";
import type { SimulationEvent } from "../types";

// Helper to create a complete transfer lifecycle events
function createTransferLifecycleEvents(
  transferId: string,
  ambulanceId: string,
  baseTime: number,
  origin: { lat: number; lng: number },
  destination: { lat: number; lng: number },
  baseLoc: { lat: number; lng: number },
): SimulationEvent[] {
  return [
    {
      event_type: "ambulance_dispatched",
      timestamp: baseTime,
      transfer_id: transferId,
      ambulance_id: ambulanceId,
      origin_lat: origin.lat,
      origin_lng: origin.lng,
      destination_lat: destination.lat,
      destination_lng: destination.lng,
    },
    {
      event_type: "ambulance_arrived_at_scene",
      timestamp: baseTime + 10,
      transfer_id: transferId,
      ambulance_id: ambulanceId,
    },
    {
      event_type: "patient_loaded",
      timestamp: baseTime + 12,
      transfer_id: transferId,
      ambulance_id: ambulanceId,
    },
    {
      event_type: "ambulance_departed_scene",
      timestamp: baseTime + 12,
      transfer_id: transferId,
      ambulance_id: ambulanceId,
    },
    {
      event_type: "ambulance_arrived_at_hospital",
      timestamp: baseTime + 25,
      transfer_id: transferId,
      ambulance_id: ambulanceId,
      destination_lat: destination.lat,
      destination_lng: destination.lng,
      travel_time_to_hospital: 13,
    },
    {
      event_type: "transfer_completed",
      timestamp: baseTime + 30,
      transfer_id: transferId,
    },
    {
      event_type: "ambulance_returning",
      timestamp: baseTime + 32,
      transfer_id: transferId,
      ambulance_id: ambulanceId,
      origin_lat: destination.lat,
      origin_lng: destination.lng,
      destination_lat: baseLoc.lat,
      destination_lng: baseLoc.lng,
      estimated_travel_time: 15,
    },
    {
      event_type: "ambulance_returned",
      timestamp: baseTime + 47,
      transfer_id: transferId,
      ambulance_id: ambulanceId,
      base_lat: baseLoc.lat,
      base_lng: baseLoc.lng,
      return_travel_time: 15,
    },
  ];
}

/**
 * Simplified state calculation logic extracted from useSimulationPlayer.
 * This mirrors the hook's logic for testing purposes.
 */
function calculateAmbulanceState(
  events: SimulationEvent[],
  ambulanceId: string,
  currentTime: number,
  basePosition: { lat: number; lng: number },
): {
  status: string;
  position: { lat: number; lng: number };
  progress: number;
} {
  // Filter events for this ambulance up to current time
  const ambEvents = events
    .filter((e) => e.ambulance_id === ambulanceId && e.timestamp <= currentTime)
    .sort((a, b) => a.timestamp - b.timestamp);

  if (ambEvents.length === 0) {
    return { status: "idle", position: basePosition, progress: 0 };
  }

  // Find the most recent dispatch event
  let dispatchEvent: SimulationEvent | undefined;
  for (let i = ambEvents.length - 1; i >= 0; i--) {
    if (ambEvents[i].event_type === "ambulance_dispatched") {
      dispatchEvent = ambEvents[i];
      break;
    }
  }

  if (!dispatchEvent || currentTime < dispatchEvent.timestamp) {
    return { status: "idle", position: basePosition, progress: 0 };
  }

  const transferId = dispatchEvent.transfer_id;

  // Find subsequent events for this transfer
  const findEvent = (eventType: string) =>
    events.find(
      (e) =>
        e.event_type === eventType &&
        e.transfer_id === transferId &&
        e.timestamp > dispatchEvent!.timestamp,
    );

  const arrivedAtSceneEvent = findEvent("ambulance_arrived_at_scene");
  const departedSceneEvent = findEvent("ambulance_departed_scene");
  const arrivedAtHospitalEvent = findEvent("ambulance_arrived_at_hospital");
  const completionEvent = findEvent("transfer_completed");
  const returningEvent = findEvent("ambulance_returning");
  const returnedEvent = findEvent("ambulance_returned");

  const originLat = dispatchEvent.origin_lat!;
  const originLng = dispatchEvent.origin_lng!;
  const destLat = dispatchEvent.destination_lat!;
  const destLng = dispatchEvent.destination_lng!;

  // Phase 6: Returned to base
  if (returnedEvent && currentTime >= returnedEvent.timestamp) {
    return { status: "idle", position: basePosition, progress: 0 };
  }

  // Phase 5: Returning
  if (returningEvent && currentTime >= returningEvent.timestamp) {
    const phaseStart = returningEvent.timestamp;
    const phaseEnd = returnedEvent ? returnedEvent.timestamp : phaseStart + 30;
    const progress = Math.min(
      1,
      (currentTime - phaseStart) / (phaseEnd - phaseStart),
    );

    const hospitalLat = returningEvent.origin_lat ?? destLat;
    const hospitalLng = returningEvent.origin_lng ?? destLng;
    const returnBaseLat = returningEvent.destination_lat ?? basePosition.lat;
    const returnBaseLng = returningEvent.destination_lng ?? basePosition.lng;

    return {
      status: "returning",
      position: {
        lat: hospitalLat + (returnBaseLat - hospitalLat) * progress,
        lng: hospitalLng + (returnBaseLng - hospitalLng) * progress,
      },
      progress,
    };
  }

  // Phase 4b: After completion (at hospital)
  if (completionEvent && currentTime >= completionEvent.timestamp) {
    return {
      status: "at_hospital",
      position: { lat: destLat, lng: destLng },
      progress: 1,
    };
  }

  // Phase 4a: Arrived at hospital
  if (
    arrivedAtHospitalEvent &&
    currentTime >= arrivedAtHospitalEvent.timestamp
  ) {
    return {
      status: "at_hospital",
      position: { lat: destLat, lng: destLng },
      progress: 1,
    };
  }

  // Phase 3: En route to hospital
  if (departedSceneEvent && currentTime >= departedSceneEvent.timestamp) {
    const phaseStart = departedSceneEvent.timestamp;
    const phaseEnd = arrivedAtHospitalEvent
      ? arrivedAtHospitalEvent.timestamp
      : completionEvent
        ? completionEvent.timestamp
        : phaseStart + 60;
    const progress = Math.min(
      1,
      (currentTime - phaseStart) / (phaseEnd - phaseStart),
    );

    return {
      status: "en_route_to_hospital",
      position: {
        lat: originLat + (destLat - originLat) * progress,
        lng: originLng + (destLng - originLng) * progress,
      },
      progress,
    };
  }

  // Phase 2: At scene
  if (arrivedAtSceneEvent && currentTime >= arrivedAtSceneEvent.timestamp) {
    return {
      status: "at_scene",
      position: { lat: originLat, lng: originLng },
      progress: 1,
    };
  }

  // Phase 1: En route to scene
  const phaseStart = dispatchEvent.timestamp;
  const phaseEnd = arrivedAtSceneEvent
    ? arrivedAtSceneEvent.timestamp
    : phaseStart + 30;
  const progress = Math.min(
    1,
    (currentTime - phaseStart) / (phaseEnd - phaseStart),
  );

  return {
    status: "en_route_to_scene",
    position: {
      lat: basePosition.lat + (originLat - basePosition.lat) * progress,
      lng: basePosition.lng + (originLng - basePosition.lng) * progress,
    },
    progress,
  };
}

describe("Ambulance State Machine Logic", () => {
  const basePosition = { lat: 46.6, lng: -111.6 };
  const origin = { lat: 46.4, lng: -111.4 };
  const destination = { lat: 46.8, lng: -111.8 };

  const events = createTransferLifecycleEvents(
    "transfer-001",
    "AMB001",
    10, // dispatch at t=10
    origin,
    destination,
    basePosition,
  );

  describe("Phase transitions", () => {
    it("should be idle before dispatch", () => {
      const state = calculateAmbulanceState(events, "AMB001", 5, basePosition);
      expect(state.status).toBe("idle");
      expect(state.position).toEqual(basePosition);
    });

    it("should be en_route_to_scene after dispatch", () => {
      const state = calculateAmbulanceState(events, "AMB001", 15, basePosition);
      expect(state.status).toBe("en_route_to_scene");
      expect(state.progress).toBeGreaterThan(0);
      expect(state.progress).toBeLessThan(1);
    });

    it("should be at_scene after arrival at scene", () => {
      // arrived_at_scene is at t=20 (baseTime + 10)
      const state = calculateAmbulanceState(events, "AMB001", 21, basePosition);
      expect(state.status).toBe("at_scene");
      expect(state.position).toEqual(origin);
    });

    it("should be en_route_to_hospital after departure from scene", () => {
      // departed_scene is at t=22 (baseTime + 12)
      const state = calculateAmbulanceState(events, "AMB001", 23, basePosition);
      expect(state.status).toBe("en_route_to_hospital");
      expect(state.progress).toBeGreaterThan(0);
    });

    it("should be at_hospital after arrival at hospital", () => {
      // arrived_at_hospital is at t=35 (baseTime + 25)
      const state = calculateAmbulanceState(events, "AMB001", 36, basePosition);
      expect(state.status).toBe("at_hospital");
      expect(state.position).toEqual(destination);
    });

    it("should be at_hospital after transfer completion", () => {
      // transfer_completed is at t=40 (baseTime + 30)
      const state = calculateAmbulanceState(events, "AMB001", 41, basePosition);
      expect(state.status).toBe("at_hospital");
      expect(state.position).toEqual(destination);
    });

    it("should be returning after ambulance_returning event", () => {
      // ambulance_returning is at t=42 (baseTime + 32)
      const state = calculateAmbulanceState(events, "AMB001", 45, basePosition);
      expect(state.status).toBe("returning");
      expect(state.progress).toBeGreaterThan(0);
      expect(state.progress).toBeLessThan(1);
    });

    it("should be idle after returned to base", () => {
      // ambulance_returned is at t=57 (baseTime + 47)
      const state = calculateAmbulanceState(events, "AMB001", 60, basePosition);
      expect(state.status).toBe("idle");
      expect(state.position).toEqual(basePosition);
    });
  });

  describe("Position interpolation", () => {
    it("should interpolate position during en_route_to_scene", () => {
      // Halfway through the 10-minute journey (t=10 to t=20)
      const state = calculateAmbulanceState(events, "AMB001", 15, basePosition);

      // Should be halfway between base and origin
      expect(state.position.lat).toBeCloseTo(
        (basePosition.lat + origin.lat) / 2,
        1,
      );
      expect(state.position.lng).toBeCloseTo(
        (basePosition.lng + origin.lng) / 2,
        1,
      );
    });

    it("should interpolate position during returning phase", () => {
      // ambulance_returning is at t=42, ambulance_returned is at t=57
      // At t=49.5 (halfway), should be halfway between destination and base
      const state = calculateAmbulanceState(
        events,
        "AMB001",
        49.5,
        basePosition,
      );

      expect(state.status).toBe("returning");
      expect(state.position.lat).toBeCloseTo(
        (destination.lat + basePosition.lat) / 2,
        1,
      );
      expect(state.position.lng).toBeCloseTo(
        (destination.lng + basePosition.lng) / 2,
        1,
      );
    });
  });

  describe("Multi-transfer handling", () => {
    it("should correctly track ambulance across consecutive transfers", () => {
      const transfer1 = createTransferLifecycleEvents(
        "transfer-001",
        "AMB001",
        10,
        { lat: 46.4, lng: -111.4 },
        { lat: 46.8, lng: -111.8 },
        basePosition,
      );

      const transfer2 = createTransferLifecycleEvents(
        "transfer-002",
        "AMB001",
        60, // starts after first transfer completes (t=57)
        { lat: 46.3, lng: -111.3 },
        { lat: 46.9, lng: -111.9 },
        basePosition,
      );

      const allEvents = [...transfer1, ...transfer2];

      // During first transfer
      const state1 = calculateAmbulanceState(
        allEvents,
        "AMB001",
        15,
        basePosition,
      );
      expect(state1.status).toBe("en_route_to_scene");

      // After first transfer, before second
      const state2 = calculateAmbulanceState(
        allEvents,
        "AMB001",
        58,
        basePosition,
      );
      expect(state2.status).toBe("idle");

      // During second transfer
      const state3 = calculateAmbulanceState(
        allEvents,
        "AMB001",
        65,
        basePosition,
      );
      expect(state3.status).toBe("en_route_to_scene");

      // At second hospital (after arrival at t=85)
      const state4 = calculateAmbulanceState(
        allEvents,
        "AMB001",
        88,
        basePosition,
      );
      expect(state4.status).toBe("at_hospital");
      expect(state4.position.lat).toBe(46.9); // Second destination
      expect(state4.position.lng).toBe(-111.9);
    });

    it("should use correct destination for each transfer", () => {
      const transfer1 = createTransferLifecycleEvents(
        "transfer-001",
        "AMB001",
        10,
        { lat: 46.4, lng: -111.4 },
        { lat: 46.8, lng: -111.8 }, // First destination
        basePosition,
      );

      const transfer2 = createTransferLifecycleEvents(
        "transfer-002",
        "AMB001",
        60,
        { lat: 46.3, lng: -111.3 },
        { lat: 46.9, lng: -111.9 }, // Second destination - different!
        basePosition,
      );

      const allEvents = [...transfer1, ...transfer2];

      // At hospital during first transfer
      const state1 = calculateAmbulanceState(
        allEvents,
        "AMB001",
        36,
        basePosition,
      );
      expect(state1.position.lat).toBe(46.8);

      // At hospital during second transfer
      const state2 = calculateAmbulanceState(
        allEvents,
        "AMB001",
        88,
        basePosition,
      );
      expect(state2.position.lat).toBe(46.9);
    });
  });

  describe("Missing events handling", () => {
    it("should handle missing ambulance_arrived_at_hospital", () => {
      const incompleteEvents: SimulationEvent[] = [
        {
          event_type: "ambulance_dispatched",
          timestamp: 10,
          transfer_id: "transfer-001",
          ambulance_id: "AMB001",
          origin_lat: 46.4,
          origin_lng: -111.4,
          destination_lat: 46.8,
          destination_lng: -111.8,
        },
        {
          event_type: "ambulance_arrived_at_scene",
          timestamp: 20,
          transfer_id: "transfer-001",
          ambulance_id: "AMB001",
        },
        {
          event_type: "ambulance_departed_scene",
          timestamp: 22,
          transfer_id: "transfer-001",
          ambulance_id: "AMB001",
        },
        {
          event_type: "transfer_completed",
          timestamp: 40,
          transfer_id: "transfer-001",
        },
      ];

      // After completion, should be at_hospital at destination
      const state = calculateAmbulanceState(
        incompleteEvents,
        "AMB001",
        45,
        basePosition,
      );
      expect(state.status).toBe("at_hospital");
      expect(state.position.lat).toBe(46.8);
      expect(state.position.lng).toBe(-111.8);
    });

    it("should handle missing returning events", () => {
      const incompleteEvents: SimulationEvent[] = [
        {
          event_type: "ambulance_dispatched",
          timestamp: 10,
          transfer_id: "transfer-001",
          ambulance_id: "AMB001",
          origin_lat: 46.4,
          origin_lng: -111.4,
          destination_lat: 46.8,
          destination_lng: -111.8,
        },
        {
          event_type: "ambulance_arrived_at_scene",
          timestamp: 20,
          transfer_id: "transfer-001",
          ambulance_id: "AMB001",
        },
        {
          event_type: "ambulance_departed_scene",
          timestamp: 22,
          transfer_id: "transfer-001",
          ambulance_id: "AMB001",
        },
        {
          event_type: "ambulance_arrived_at_hospital",
          timestamp: 35,
          transfer_id: "transfer-001",
          ambulance_id: "AMB001",
          destination_lat: 46.8,
          destination_lng: -111.8,
        },
        {
          event_type: "transfer_completed",
          timestamp: 40,
          transfer_id: "transfer-001",
        },
        // Missing: ambulance_returning and ambulance_returned
      ];

      // Without returning events, should stay at_hospital
      const state = calculateAmbulanceState(
        incompleteEvents,
        "AMB001",
        60,
        basePosition,
      );
      expect(state.status).toBe("at_hospital");
    });
  });

  describe("Event sequence for complete lifecycle", () => {
    it("should have all required events in correct order", () => {
      const sortedEvents = [...events].sort(
        (a, b) => a.timestamp - b.timestamp,
      );
      const eventTypes = sortedEvents.map((e) => e.event_type);

      expect(eventTypes).toEqual([
        "ambulance_dispatched",
        "ambulance_arrived_at_scene",
        "patient_loaded",
        "ambulance_departed_scene",
        "ambulance_arrived_at_hospital",
        "transfer_completed",
        "ambulance_returning",
        "ambulance_returned",
      ]);
    });

    it("should have continuous timestamps (no gaps)", () => {
      const sortedEvents = [...events].sort(
        (a, b) => a.timestamp - b.timestamp,
      );

      for (let i = 1; i < sortedEvents.length; i++) {
        expect(sortedEvents[i].timestamp).toBeGreaterThanOrEqual(
          sortedEvents[i - 1].timestamp,
        );
      }
    });
  });
});

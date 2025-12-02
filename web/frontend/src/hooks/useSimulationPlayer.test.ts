/**
 * @vitest-environment happy-dom
 *
 * Unit tests for useSimulationPlayer hook.
 *
 * IMPORTANT: These tests import and test the ACTUAL hook, not reimplementations.
 * Tests use @testing-library/react's renderHook to test the real production code.
 */

import { describe, it, expect } from "vitest";
import { renderHook, act } from "@testing-library/react";
import { useSimulationPlayer } from "./useSimulationPlayer";
import type { SimulationEvent, SimulationResults, Ambulance } from "../types";

// GeoJSON LineString type for route geometry
interface RouteGeometry {
  type: "LineString";
  coordinates: [number, number][]; // [lng, lat] pairs (GeoJSON standard)
}

// Helper to create route geometry that simulates road curves
function createRouteGeometry(
  start: { lat: number; lng: number },
  end: { lat: number; lng: number },
  waypoints: number = 5,
): RouteGeometry {
  const coords: [number, number][] = [];
  for (let i = 0; i <= waypoints; i++) {
    const t = i / waypoints;
    // Add lateral offset to simulate road curves
    const curveFactor = Math.sin(t * Math.PI) * 0.05;
    const lat = start.lat + (end.lat - start.lat) * t + curveFactor;
    const lng = start.lng + (end.lng - start.lng) * t + curveFactor;
    coords.push([lng, lat]); // GeoJSON is [lng, lat]
  }
  return { type: "LineString", coordinates: coords };
}

// Helper to create ambulance config
function createAmbulanceConfig(
  id: string,
  baseLat: number,
  baseLon: number,
  transportMode: string = "GROUND_ALS",
): Ambulance {
  return {
    id,
    base_lat: baseLat,
    base_lon: baseLon,
    transport_mode: transportMode,
    speed_mph: 60,
  };
}

// Helper to create simulation results with events
function createSimulationResults(events: SimulationEvent[]): SimulationResults {
  return {
    events,
    summary: {
      total_requests: 1,
      completed: 1,
      avg_wait_time: 10,
      avg_transport_time: 20,
    },
  };
}

// Helper to create transfer lifecycle events WITH route geometry
function createTransferEventsWithRoutes(
  transferId: string,
  ambulanceId: string,
  baseTime: number,
  origin: { lat: number; lng: number },
  destination: { lat: number; lng: number },
  baseLoc: { lat: number; lng: number },
): SimulationEvent[] {
  const routeToScene = createRouteGeometry(baseLoc, origin, 5);
  const routeToHospital = createRouteGeometry(origin, destination, 5);
  const routeToBase = createRouteGeometry(destination, baseLoc, 5);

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
      route_geometry: routeToScene,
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
      route_geometry: routeToHospital,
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
      wait_time: 10,
      total_time: 30,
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
      route_geometry: routeToBase,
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

// Helper to create transfer events WITHOUT route geometry
function createTransferEventsWithoutRoutes(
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
      wait_time: 10,
      total_time: 30,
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

describe("useSimulationPlayer hook", () => {
  const basePosition = { lat: 46.6, lng: -111.6 };
  const origin = { lat: 46.4, lng: -111.4 };
  const destination = { lat: 46.8, lng: -111.8 };

  const ambulanceConfig = [
    createAmbulanceConfig("AMB001", basePosition.lat, basePosition.lng),
  ];

  describe("Phase transitions", () => {
    it("should start with ambulance idle at base", () => {
      const events = createTransferEventsWithoutRoutes(
        "transfer-001",
        "AMB001",
        10,
        origin,
        destination,
        basePosition,
      );
      const simulationResults = createSimulationResults(events);

      const { result } = renderHook(() =>
        useSimulationPlayer(simulationResults, ambulanceConfig),
      );

      // At time 0 (before dispatch at t=10), ambulance should be idle
      const ambState = result.current.ambulances.get("AMB001");
      expect(ambState).toBeDefined();
      expect(ambState?.status).toBe("idle");
      expect(ambState?.position.lat).toBe(basePosition.lat);
      expect(ambState?.position.lng).toBe(basePosition.lng);
    });

    it("should transition to en_route_to_scene after dispatch", () => {
      const events = createTransferEventsWithoutRoutes(
        "transfer-001",
        "AMB001",
        10,
        origin,
        destination,
        basePosition,
      );
      const simulationResults = createSimulationResults(events);

      const { result } = renderHook(() =>
        useSimulationPlayer(simulationResults, ambulanceConfig),
      );

      // Seek to time 15 (during en_route_to_scene: dispatch at t=10, arrive at t=20)
      act(() => {
        result.current.seek(15);
      });

      const ambState = result.current.ambulances.get("AMB001");
      expect(ambState?.status).toBe("en_route_to_scene");
    });

    it("should transition to at_scene after arrival", () => {
      const events = createTransferEventsWithoutRoutes(
        "transfer-001",
        "AMB001",
        10,
        origin,
        destination,
        basePosition,
      );
      const simulationResults = createSimulationResults(events);

      const { result } = renderHook(() =>
        useSimulationPlayer(simulationResults, ambulanceConfig),
      );

      // Seek to time 21 (after arrived_at_scene at t=20)
      act(() => {
        result.current.seek(21);
      });

      const ambState = result.current.ambulances.get("AMB001");
      expect(ambState?.status).toBe("at_scene");
      expect(ambState?.position.lat).toBe(origin.lat);
      expect(ambState?.position.lng).toBe(origin.lng);
    });

    it("should transition to en_route_to_hospital after departure", () => {
      const events = createTransferEventsWithoutRoutes(
        "transfer-001",
        "AMB001",
        10,
        origin,
        destination,
        basePosition,
      );
      const simulationResults = createSimulationResults(events);

      const { result } = renderHook(() =>
        useSimulationPlayer(simulationResults, ambulanceConfig),
      );

      // Seek to time 23 (after departed_scene at t=22)
      act(() => {
        result.current.seek(23);
      });

      const ambState = result.current.ambulances.get("AMB001");
      expect(ambState?.status).toBe("en_route_to_hospital");
    });

    it("should transition to returning after completion", () => {
      const events = createTransferEventsWithoutRoutes(
        "transfer-001",
        "AMB001",
        10,
        origin,
        destination,
        basePosition,
      );
      const simulationResults = createSimulationResults(events);

      const { result } = renderHook(() =>
        useSimulationPlayer(simulationResults, ambulanceConfig),
      );

      // Seek to time 45 (during returning: started at t=42, ends at t=57)
      act(() => {
        result.current.seek(45);
      });

      const ambState = result.current.ambulances.get("AMB001");
      expect(ambState?.status).toBe("returning");
    });

    it("should return to idle after ambulance_returned", () => {
      const events = createTransferEventsWithoutRoutes(
        "transfer-001",
        "AMB001",
        10,
        origin,
        destination,
        basePosition,
      );
      const simulationResults = createSimulationResults(events);

      const { result } = renderHook(() =>
        useSimulationPlayer(simulationResults, ambulanceConfig),
      );

      // Seek to time 60 (after ambulance_returned at t=57)
      act(() => {
        result.current.seek(60);
      });

      const ambState = result.current.ambulances.get("AMB001");
      expect(ambState?.status).toBe("idle");
      expect(ambState?.position.lat).toBe(basePosition.lat);
      expect(ambState?.position.lng).toBe(basePosition.lng);
    });
  });

  describe("Route geometry handling", () => {
    describe("en_route_to_scene phase", () => {
      it("should use route geometry when provided", () => {
        const events = createTransferEventsWithRoutes(
          "transfer-001",
          "AMB001",
          10,
          origin,
          destination,
          basePosition,
        );
        const simulationResults = createSimulationResults(events);

        const { result } = renderHook(() =>
          useSimulationPlayer(simulationResults, ambulanceConfig),
        );

        // Seek to halfway through en_route_to_scene (t=10 to t=20, so t=15)
        act(() => {
          result.current.seek(15);
        });

        const ambState = result.current.ambulances.get("AMB001");
        expect(ambState?.status).toBe("en_route_to_scene");

        // Position should NOT be on straight line because route geometry has curves
        const linearLat = (basePosition.lat + origin.lat) / 2;
        const linearLng = (basePosition.lng + origin.lng) / 2;

        const latDiff = Math.abs(ambState!.position.lat - linearLat);
        const lngDiff = Math.abs(ambState!.position.lng - linearLng);

        // Position differs from linear interpolation (follows road)
        expect(latDiff > 0.01 || lngDiff > 0.01).toBe(true);

        // Path should be populated with route waypoints
        expect(ambState?.path).toBeDefined();
        expect(ambState?.path?.length).toBeGreaterThan(0);
      });

      it("should fall back to linear interpolation when no route geometry", () => {
        const events = createTransferEventsWithoutRoutes(
          "transfer-001",
          "AMB001",
          10,
          origin,
          destination,
          basePosition,
        );
        const simulationResults = createSimulationResults(events);

        const { result } = renderHook(() =>
          useSimulationPlayer(simulationResults, ambulanceConfig),
        );

        // Seek to halfway through en_route_to_scene
        act(() => {
          result.current.seek(15);
        });

        const ambState = result.current.ambulances.get("AMB001");
        expect(ambState?.status).toBe("en_route_to_scene");

        // Without route geometry, position should be on straight line
        const linearLat = (basePosition.lat + origin.lat) / 2;
        const linearLng = (basePosition.lng + origin.lng) / 2;

        expect(ambState?.position.lat).toBeCloseTo(linearLat, 1);
        expect(ambState?.position.lng).toBeCloseTo(linearLng, 1);
      });
    });

    describe("en_route_to_hospital phase", () => {
      it("should use route geometry when provided", () => {
        const events = createTransferEventsWithRoutes(
          "transfer-001",
          "AMB001",
          10,
          origin,
          destination,
          basePosition,
        );
        const simulationResults = createSimulationResults(events);

        const { result } = renderHook(() =>
          useSimulationPlayer(simulationResults, ambulanceConfig),
        );

        // Seek to during en_route_to_hospital (departed at t=22, arrived at t=35)
        act(() => {
          result.current.seek(28);
        });

        const ambState = result.current.ambulances.get("AMB001");
        expect(ambState?.status).toBe("en_route_to_hospital");

        // Check that path is populated (indicates route geometry was used)
        expect(ambState?.path).toBeDefined();
        expect(ambState?.path?.length).toBeGreaterThan(0);
      });
    });

    describe("returning phase", () => {
      it("should use route geometry when provided", () => {
        const events = createTransferEventsWithRoutes(
          "transfer-001",
          "AMB001",
          10,
          origin,
          destination,
          basePosition,
        );
        const simulationResults = createSimulationResults(events);

        const { result } = renderHook(() =>
          useSimulationPlayer(simulationResults, ambulanceConfig),
        );

        // Seek to during returning phase (started at t=42, ends at t=57)
        act(() => {
          result.current.seek(49);
        });

        const ambState = result.current.ambulances.get("AMB001");
        expect(ambState?.status).toBe("returning");

        // Check that path is populated (indicates route geometry was used)
        expect(ambState?.path).toBeDefined();
        expect(ambState?.path?.length).toBeGreaterThan(0);
      });
    });
  });

  describe("Playback controls", () => {
    it("should seek to specific time", () => {
      const events = createTransferEventsWithoutRoutes(
        "transfer-001",
        "AMB001",
        10,
        origin,
        destination,
        basePosition,
      );
      const simulationResults = createSimulationResults(events);

      const { result } = renderHook(() =>
        useSimulationPlayer(simulationResults, ambulanceConfig),
      );

      act(() => {
        result.current.seek(25);
      });

      expect(result.current.currentTime).toBe(25);
    });

    it("should update speed", () => {
      const events = createTransferEventsWithoutRoutes(
        "transfer-001",
        "AMB001",
        10,
        origin,
        destination,
        basePosition,
      );
      const simulationResults = createSimulationResults(events);

      const { result } = renderHook(() =>
        useSimulationPlayer(simulationResults, ambulanceConfig),
      );

      act(() => {
        result.current.setSpeed(2);
      });

      expect(result.current.speed).toBe(2);
    });

    it("should reset to beginning", () => {
      const events = createTransferEventsWithoutRoutes(
        "transfer-001",
        "AMB001",
        10,
        origin,
        destination,
        basePosition,
      );
      const simulationResults = createSimulationResults(events);

      const { result } = renderHook(() =>
        useSimulationPlayer(simulationResults, ambulanceConfig),
      );

      act(() => {
        result.current.seek(25);
      });

      expect(result.current.currentTime).toBe(25);

      act(() => {
        result.current.reset();
      });

      expect(result.current.currentTime).toBe(0);
    });
  });

  describe("Path for heading calculation", () => {
    it("should set path with start/end points during en_route_to_scene without route geometry", () => {
      const events = createTransferEventsWithoutRoutes(
        "transfer-001",
        "AMB001",
        10,
        origin,
        destination,
        basePosition,
      );
      const simulationResults = createSimulationResults(events);

      const { result } = renderHook(() =>
        useSimulationPlayer(simulationResults, ambulanceConfig),
      );

      // Seek to en_route_to_scene phase
      act(() => {
        result.current.seek(15);
      });

      const ambState = result.current.ambulances.get("AMB001");
      expect(ambState?.status).toBe("en_route_to_scene");
      // Path should have at least 2 points for heading calculation
      expect(ambState?.path).toBeDefined();
      expect(ambState?.path?.length).toBeGreaterThanOrEqual(2);
      // First point should be near base, last point should be near origin
      if (ambState?.path && ambState.path.length >= 2) {
        expect(ambState.path[0].lat).toBeCloseTo(basePosition.lat, 1);
        expect(ambState.path[ambState.path.length - 1].lat).toBeCloseTo(
          origin.lat,
          1,
        );
      }
    });

    it("should set path with start/end points during en_route_to_hospital without route geometry", () => {
      const events = createTransferEventsWithoutRoutes(
        "transfer-001",
        "AMB001",
        10,
        origin,
        destination,
        basePosition,
      );
      const simulationResults = createSimulationResults(events);

      const { result } = renderHook(() =>
        useSimulationPlayer(simulationResults, ambulanceConfig),
      );

      // Seek to en_route_to_hospital phase (after departed_scene at t=22, before arrived_at_hospital at t=35)
      act(() => {
        result.current.seek(28);
      });

      const ambState = result.current.ambulances.get("AMB001");
      expect(ambState?.status).toBe("en_route_to_hospital");
      // Path should have at least 2 points for heading calculation
      expect(ambState?.path).toBeDefined();
      expect(ambState?.path?.length).toBeGreaterThanOrEqual(2);
      // First point should be near origin (scene), last point should be near destination (hospital)
      if (ambState?.path && ambState.path.length >= 2) {
        expect(ambState.path[0].lat).toBeCloseTo(origin.lat, 1);
        expect(ambState.path[ambState.path.length - 1].lat).toBeCloseTo(
          destination.lat,
          1,
        );
      }
    });

    it("should set path with start/end points during returning without route geometry", () => {
      const events = createTransferEventsWithoutRoutes(
        "transfer-001",
        "AMB001",
        10,
        origin,
        destination,
        basePosition,
      );
      const simulationResults = createSimulationResults(events);

      const { result } = renderHook(() =>
        useSimulationPlayer(simulationResults, ambulanceConfig),
      );

      // Seek to returning phase
      act(() => {
        result.current.seek(45);
      });

      const ambState = result.current.ambulances.get("AMB001");
      expect(ambState?.status).toBe("returning");
      // Path should have at least 2 points for heading calculation
      expect(ambState?.path).toBeDefined();
      expect(ambState?.path?.length).toBeGreaterThanOrEqual(2);
      // First point should be near hospital (destination), last point should be near base
      if (ambState?.path && ambState.path.length >= 2) {
        expect(ambState.path[0].lat).toBeCloseTo(destination.lat, 1);
        expect(ambState.path[ambState.path.length - 1].lat).toBeCloseTo(
          basePosition.lat,
          1,
        );
      }
    });

    it("should enable correct heading calculation for westbound return journey", () => {
      // Test case: ambulance returning from east (hospital) to west (base)
      // If path is set correctly, heading should be westward (~270°)
      const eastHospital = { lat: 46.8, lng: -110.5 }; // east of base
      const westBase = { lat: 46.6, lng: -112.0 }; // west (base)

      const westAmbulance = [
        createAmbulanceConfig("AMB001", westBase.lat, westBase.lng),
      ];

      const events: SimulationEvent[] = [
        {
          event_type: "ambulance_dispatched",
          timestamp: 0,
          transfer_id: "transfer-001",
          ambulance_id: "AMB001",
          origin_lat: origin.lat,
          origin_lng: origin.lng,
          destination_lat: eastHospital.lat,
          destination_lng: eastHospital.lng,
        },
        {
          event_type: "ambulance_arrived_at_scene",
          timestamp: 10,
          transfer_id: "transfer-001",
          ambulance_id: "AMB001",
        },
        {
          event_type: "ambulance_departed_scene",
          timestamp: 12,
          transfer_id: "transfer-001",
          ambulance_id: "AMB001",
        },
        {
          event_type: "ambulance_arrived_at_hospital",
          timestamp: 25,
          transfer_id: "transfer-001",
          ambulance_id: "AMB001",
          destination_lat: eastHospital.lat,
          destination_lng: eastHospital.lng,
        },
        {
          event_type: "transfer_completed",
          timestamp: 30,
          transfer_id: "transfer-001",
        },
        {
          event_type: "ambulance_returning",
          timestamp: 32,
          transfer_id: "transfer-001",
          ambulance_id: "AMB001",
          origin_lat: eastHospital.lat,
          origin_lng: eastHospital.lng,
          destination_lat: westBase.lat,
          destination_lng: westBase.lng,
        },
        {
          event_type: "ambulance_returned",
          timestamp: 50,
          transfer_id: "transfer-001",
          ambulance_id: "AMB001",
          base_lat: westBase.lat,
          base_lng: westBase.lng,
        },
      ];

      const simulationResults = createSimulationResults(events);

      const { result } = renderHook(() =>
        useSimulationPlayer(simulationResults, westAmbulance),
      );

      // Seek to returning phase
      act(() => {
        result.current.seek(40);
      });

      const ambState = result.current.ambulances.get("AMB001");
      expect(ambState?.status).toBe("returning");

      // Path should be set for heading calculation
      expect(ambState?.path).toBeDefined();
      expect(ambState?.path?.length).toBeGreaterThanOrEqual(2);

      // Verify path goes from hospital (east) to base (west)
      if (ambState?.path && ambState.path.length >= 2) {
        const startLng = ambState.path[0].lng;
        const endLng = ambState.path[ambState.path.length - 1].lng;
        // Start should be east of end (startLng > endLng since negative values)
        expect(startLng).toBeGreaterThan(endLng);
      }
    });
  });

  describe("Vehicle type handling", () => {
    it("should normalize uppercase GROUND_ALS to lowercase ground_als", () => {
      const alsAmbulance = [
        createAmbulanceConfig(
          "AMB001",
          basePosition.lat,
          basePosition.lng,
          "GROUND_ALS",
        ),
      ];
      const events = createTransferEventsWithoutRoutes(
        "transfer-001",
        "AMB001",
        10,
        origin,
        destination,
        basePosition,
      );
      const simulationResults = createSimulationResults(events);

      const { result } = renderHook(() =>
        useSimulationPlayer(simulationResults, alsAmbulance),
      );

      const ambState = result.current.ambulances.get("AMB001");
      expect(ambState?.vehicle_type).toBe("ground_als");
    });

    it("should normalize uppercase AIR to lowercase air", () => {
      const airAmbulance = [
        createAmbulanceConfig(
          "AIR001",
          basePosition.lat,
          basePosition.lng,
          "AIR",
        ),
      ];
      const events = createTransferEventsWithoutRoutes(
        "transfer-001",
        "AIR001",
        10,
        origin,
        destination,
        basePosition,
      );
      const simulationResults = createSimulationResults(events);

      const { result } = renderHook(() =>
        useSimulationPlayer(simulationResults, airAmbulance),
      );

      const ambState = result.current.ambulances.get("AIR001");
      expect(ambState?.vehicle_type).toBe("air");
    });

    it("should normalize uppercase GROUND_BLS to lowercase ground_bls", () => {
      const blsAmbulance = [
        createAmbulanceConfig(
          "BLS001",
          basePosition.lat,
          basePosition.lng,
          "GROUND_BLS",
        ),
      ];
      const events = createTransferEventsWithoutRoutes(
        "transfer-001",
        "BLS001",
        10,
        origin,
        destination,
        basePosition,
      );
      const simulationResults = createSimulationResults(events);

      const { result } = renderHook(() =>
        useSimulationPlayer(simulationResults, blsAmbulance),
      );

      const ambState = result.current.ambulances.get("BLS001");
      expect(ambState?.vehicle_type).toBe("ground_bls");
    });

    it("should normalize uppercase GROUND_CCT to lowercase ground_cct", () => {
      const cctAmbulance = [
        createAmbulanceConfig(
          "CCT001",
          basePosition.lat,
          basePosition.lng,
          "GROUND_CCT",
        ),
      ];
      const events = createTransferEventsWithoutRoutes(
        "transfer-001",
        "CCT001",
        10,
        origin,
        destination,
        basePosition,
      );
      const simulationResults = createSimulationResults(events);

      const { result } = renderHook(() =>
        useSimulationPlayer(simulationResults, cctAmbulance),
      );

      const ambState = result.current.ambulances.get("CCT001");
      expect(ambState?.vehicle_type).toBe("ground_cct");
    });

    it("should preserve vehicle_type after seeking", () => {
      const airAmbulance = [
        createAmbulanceConfig(
          "AIR001",
          basePosition.lat,
          basePosition.lng,
          "AIR",
        ),
      ];
      const events = createTransferEventsWithoutRoutes(
        "transfer-001",
        "AIR001",
        10,
        origin,
        destination,
        basePosition,
      );
      const simulationResults = createSimulationResults(events);

      const { result } = renderHook(() =>
        useSimulationPlayer(simulationResults, airAmbulance),
      );

      // Seek to various times and verify vehicle_type is preserved
      act(() => {
        result.current.seek(15); // en_route_to_scene
      });
      expect(result.current.ambulances.get("AIR001")?.vehicle_type).toBe("air");

      act(() => {
        result.current.seek(25); // en_route_to_hospital
      });
      expect(result.current.ambulances.get("AIR001")?.vehicle_type).toBe("air");

      act(() => {
        result.current.seek(45); // returning
      });
      expect(result.current.ambulances.get("AIR001")?.vehicle_type).toBe("air");

      act(() => {
        result.current.seek(60); // idle after return
      });
      expect(result.current.ambulances.get("AIR001")?.vehicle_type).toBe("air");
    });

    it("should handle mixed fleet with different vehicle types", () => {
      const mixedFleet = [
        createAmbulanceConfig(
          "AIR001",
          basePosition.lat,
          basePosition.lng,
          "AIR",
        ),
        createAmbulanceConfig(
          "ALS001",
          basePosition.lat + 0.1,
          basePosition.lng,
          "GROUND_ALS",
        ),
        createAmbulanceConfig(
          "BLS001",
          basePosition.lat + 0.2,
          basePosition.lng,
          "GROUND_BLS",
        ),
        createAmbulanceConfig(
          "CCT001",
          basePosition.lat + 0.3,
          basePosition.lng,
          "GROUND_CCT",
        ),
      ];
      const simulationResults = createSimulationResults([]);

      const { result } = renderHook(() =>
        useSimulationPlayer(simulationResults, mixedFleet),
      );

      expect(result.current.ambulances.get("AIR001")?.vehicle_type).toBe("air");
      expect(result.current.ambulances.get("ALS001")?.vehicle_type).toBe(
        "ground_als",
      );
      expect(result.current.ambulances.get("BLS001")?.vehicle_type).toBe(
        "ground_bls",
      );
      expect(result.current.ambulances.get("CCT001")?.vehicle_type).toBe(
        "ground_cct",
      );
    });
  });

  describe("Metrics calculation", () => {
    it("should calculate averageTransportTime from transport_time field (not total_time)", () => {
      const events: SimulationEvent[] = [
        {
          event_type: "ambulance_dispatched",
          timestamp: 10,
          transfer_id: "transfer-001",
          ambulance_id: "AMB001",
          origin_lat: origin.lat,
          origin_lng: origin.lng,
          destination_lat: destination.lat,
          destination_lng: destination.lng,
        },
        {
          event_type: "transfer_completed",
          timestamp: 50,
          transfer_id: "transfer-001",
          wait_time: 5, // 5 hours wait
          transport_time: 2, // 2 hours transport (scene to hospital)
          total_time: 40, // 40 hours total (wait + scene + transport + handoff)
        },
      ];

      const simulationResults = createSimulationResults(events);

      const { result } = renderHook(() =>
        useSimulationPlayer(simulationResults, ambulanceConfig),
      );

      // Seek to after completion
      act(() => {
        result.current.seek(60);
      });

      // Should use transport_time (2), NOT total_time (40)
      expect(result.current.metrics.averageTransportTime).toBe(2);
      expect(result.current.metrics.averageWaitTime).toBe(5);
    });

    it("should build transportTimeSeries using transport_time values", () => {
      const events: SimulationEvent[] = [
        {
          event_type: "ambulance_dispatched",
          timestamp: 1,
          transfer_id: "transfer-001",
          ambulance_id: "AMB001",
        },
        {
          event_type: "transfer_completed",
          timestamp: 5,
          transfer_id: "transfer-001",
          wait_time: 1,
          transport_time: 3,
          total_time: 10,
        },
        {
          event_type: "ambulance_dispatched",
          timestamp: 6,
          transfer_id: "transfer-002",
          ambulance_id: "AMB001",
        },
        {
          event_type: "transfer_completed",
          timestamp: 10,
          transfer_id: "transfer-002",
          wait_time: 2,
          transport_time: 5,
          total_time: 15,
        },
      ];

      const simulationResults = createSimulationResults(events);

      const { result } = renderHook(() =>
        useSimulationPlayer(simulationResults, ambulanceConfig),
      );

      // Seek to after both completions
      act(() => {
        result.current.seek(15);
      });

      // Average transport should be (3+5)/2 = 4, not (10+15)/2 = 12.5
      expect(result.current.metrics.averageTransportTime).toBe(4);
      // Average wait should be (1+2)/2 = 1.5
      expect(result.current.metrics.averageWaitTime).toBe(1.5);
    });

    it("should handle events without transport_time field gracefully", () => {
      const events: SimulationEvent[] = [
        {
          event_type: "ambulance_dispatched",
          timestamp: 1,
          transfer_id: "transfer-001",
          ambulance_id: "AMB001",
        },
        {
          event_type: "transfer_completed",
          timestamp: 5,
          transfer_id: "transfer-001",
          wait_time: 1,
          // No transport_time field - should default to 0 in average calculation
          total_time: 10,
        },
      ];

      const simulationResults = createSimulationResults(events);

      const { result } = renderHook(() =>
        useSimulationPlayer(simulationResults, ambulanceConfig),
      );

      act(() => {
        result.current.seek(10);
      });

      // With no transport_time, average should be 0
      expect(result.current.metrics.averageTransportTime).toBe(0);
    });
  });

  describe("Air ambulance altitude", () => {
    // Helper to create air ambulance config
    function createAirAmbulanceConfig(
      id: string,
      baseLat: number,
      baseLon: number,
      transportMode: "air" | "air_fixed_wing" = "air",
    ): Ambulance {
      return {
        id,
        base_lat: baseLat,
        base_lon: baseLon,
        transport_mode: transportMode,
        speed_mph: transportMode === "air" ? 150 : 250,
      };
    }

    it("should show ground altitude (0) for idle air ambulance", () => {
      const airAmbConfig = [
        createAirAmbulanceConfig("HELI001", basePosition.lat, basePosition.lng),
      ];

      const events = createTransferEventsWithoutRoutes(
        "transfer-001",
        "HELI001",
        10,
        origin,
        destination,
        basePosition,
      );
      const simulationResults = createSimulationResults(events);

      const { result } = renderHook(() =>
        useSimulationPlayer(simulationResults, airAmbConfig),
      );

      // At time 0, helicopter should be idle on ground
      const ambState = result.current.ambulances.get("HELI001");
      expect(ambState?.status).toBe("idle");
      expect(ambState?.altitude_agl_feet).toBe(0);
      expect(ambState?.flight_phase).toBe("ground");
      expect(ambState?.is_airborne).toBe(false);
    });

    it("should show ground altitude (0) for ground ambulance", () => {
      const events = createTransferEventsWithoutRoutes(
        "transfer-001",
        "AMB001",
        10,
        origin,
        destination,
        basePosition,
      );
      const simulationResults = createSimulationResults(events);

      const { result } = renderHook(() =>
        useSimulationPlayer(simulationResults, ambulanceConfig),
      );

      // At any time, ground ambulance should always be at 0 altitude
      act(() => {
        result.current.seek(15);
      });

      const ambState = result.current.ambulances.get("AMB001");
      expect(ambState?.altitude_agl_feet).toBe(0);
      expect(ambState?.flight_phase).toBe("ground");
      expect(ambState?.is_airborne).toBe(false);
    });

    it("should show climbing altitude during early en_route phase for helicopter", () => {
      const airAmbConfig = [
        createAirAmbulanceConfig("HELI001", basePosition.lat, basePosition.lng),
      ];

      const events = createTransferEventsWithoutRoutes(
        "transfer-001",
        "HELI001",
        10, // dispatch at t=10
        origin,
        destination,
        basePosition,
      );
      events[1].timestamp = 30; // arrive at scene at t=30 (20 min flight)
      events[2].timestamp = 32;
      events[3].timestamp = 32;
      events[4].timestamp = 52;
      events[5].timestamp = 57;
      events[6].timestamp = 59;
      events[7].timestamp = 74;

      const simulationResults = createSimulationResults(events);

      const { result } = renderHook(() =>
        useSimulationPlayer(simulationResults, airAmbConfig),
      );

      // Early in flight (10% into the journey = climb phase)
      // Flight is from t=10 to t=30, so 10% = t=12
      act(() => {
        result.current.seek(11); // Just after dispatch - early climb
      });

      const ambState = result.current.ambulances.get("HELI001");
      expect(ambState?.status).toBe("en_route_to_scene");
      expect(ambState?.flight_phase).toBe("climb");
      expect(ambState?.is_airborne).toBe(true);
      // Should be below cruise altitude but above ground
      expect(ambState?.altitude_agl_feet).toBeGreaterThan(0);
      expect(ambState?.altitude_agl_feet).toBeLessThan(1500);
    });

    it("should show cruise altitude during mid en_route phase for helicopter", () => {
      const airAmbConfig = [
        createAirAmbulanceConfig("HELI001", basePosition.lat, basePosition.lng),
      ];

      const events = createTransferEventsWithoutRoutes(
        "transfer-001",
        "HELI001",
        10,
        origin,
        destination,
        basePosition,
      );
      events[1].timestamp = 30; // arrive at scene at t=30 (20 min flight)
      events[2].timestamp = 32;
      events[3].timestamp = 32;
      events[4].timestamp = 52;
      events[5].timestamp = 57;
      events[6].timestamp = 59;
      events[7].timestamp = 74;

      const simulationResults = createSimulationResults(events);

      const { result } = renderHook(() =>
        useSimulationPlayer(simulationResults, airAmbConfig),
      );

      // Mid flight (50% of the journey = cruise phase)
      // Flight is from t=10 to t=30, so 50% = t=20
      act(() => {
        result.current.seek(20);
      });

      const ambState = result.current.ambulances.get("HELI001");
      expect(ambState?.status).toBe("en_route_to_scene");
      expect(ambState?.flight_phase).toBe("cruise");
      expect(ambState?.is_airborne).toBe(true);
      // Should be at cruise altitude (1500 feet for helicopter)
      expect(ambState?.altitude_agl_feet).toBe(1500);
    });

    it("should show descending altitude during late en_route phase for helicopter", () => {
      const airAmbConfig = [
        createAirAmbulanceConfig("HELI001", basePosition.lat, basePosition.lng),
      ];

      const events = createTransferEventsWithoutRoutes(
        "transfer-001",
        "HELI001",
        10,
        origin,
        destination,
        basePosition,
      );
      events[1].timestamp = 30; // arrive at scene at t=30
      events[2].timestamp = 32;
      events[3].timestamp = 32;
      events[4].timestamp = 52;
      events[5].timestamp = 57;
      events[6].timestamp = 59;
      events[7].timestamp = 74;

      const simulationResults = createSimulationResults(events);

      const { result } = renderHook(() =>
        useSimulationPlayer(simulationResults, airAmbConfig),
      );

      // Late in flight (95% of the journey = descent phase)
      // Flight is from t=10 to t=30, so 95% = t=29
      act(() => {
        result.current.seek(29);
      });

      const ambState = result.current.ambulances.get("HELI001");
      expect(ambState?.status).toBe("en_route_to_scene");
      expect(ambState?.flight_phase).toBe("descent");
      expect(ambState?.is_airborne).toBe(true);
      // Should be below cruise altitude but above ground
      expect(ambState?.altitude_agl_feet).toBeGreaterThan(0);
      expect(ambState?.altitude_agl_feet).toBeLessThan(1500);
    });

    it("should use higher cruise altitude for fixed-wing aircraft", () => {
      const fixedWingConfig = [
        createAirAmbulanceConfig(
          "FIXED001",
          basePosition.lat,
          basePosition.lng,
          "air_fixed_wing",
        ),
      ];

      const events = createTransferEventsWithoutRoutes(
        "transfer-001",
        "FIXED001",
        10,
        origin,
        destination,
        basePosition,
      );
      events[1].timestamp = 30;
      events[2].timestamp = 32;
      events[3].timestamp = 32;
      events[4].timestamp = 52;
      events[5].timestamp = 57;
      events[6].timestamp = 59;
      events[7].timestamp = 74;

      const simulationResults = createSimulationResults(events);

      const { result } = renderHook(() =>
        useSimulationPlayer(simulationResults, fixedWingConfig),
      );

      // Mid flight = cruise altitude
      act(() => {
        result.current.seek(20);
      });

      const ambState = result.current.ambulances.get("FIXED001");
      expect(ambState?.flight_phase).toBe("cruise");
      // Fixed-wing should be at 8000 feet cruise altitude
      expect(ambState?.altitude_agl_feet).toBe(8000);
    });

    it("should show ground altitude at_scene for air ambulance", () => {
      const airAmbConfig = [
        createAirAmbulanceConfig("HELI001", basePosition.lat, basePosition.lng),
      ];

      const events = createTransferEventsWithoutRoutes(
        "transfer-001",
        "HELI001",
        10, // dispatch at t=10
        origin,
        destination,
        basePosition,
      );
      // Default events: arrival_at_scene at t=20, departed_scene at t=22

      const simulationResults = createSimulationResults(events);

      const { result } = renderHook(() =>
        useSimulationPlayer(simulationResults, airAmbConfig),
      );

      // At scene (between arrival at t=20 and departure at t=22)
      act(() => {
        result.current.seek(21);
      });

      const ambState = result.current.ambulances.get("HELI001");
      expect(ambState?.status).toBe("at_scene");
      expect(ambState?.altitude_agl_feet).toBe(0);
      expect(ambState?.flight_phase).toBe("ground");
      expect(ambState?.is_airborne).toBe(false);
    });
  });
});

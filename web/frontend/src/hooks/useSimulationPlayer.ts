import { useState, useEffect, useRef, useCallback } from "react";
import type {
  SimulationResults,
  SimulationEvent,
  AmbulanceState,
  SimulationMetrics,
  Position,
  TimeSeriesDataPoint,
  Ambulance,
  FlightPhase,
} from "../types";
import { interpolatePosition } from "../utils/mapUtils";

// Time compression: At 1x speed, 1 real second = 1 simulation minute = 1/60 simulation hours
// This makes ambulance movement observable without appearing to teleport
const SIM_HOURS_PER_REAL_SECOND = 1 / 60;

/**
 * Flight parameters for air ambulances
 * Used to calculate altitude based on progress through flight phases
 */
const FLIGHT_PARAMS = {
  air: {
    cruise_altitude_agl: 1500, // feet AGL for helicopters
    takeoff_duration_ratio: 0.1, // 10% of flight for climb
    landing_duration_ratio: 0.1, // 10% of flight for descent
    can_hover: true,
  },
  air_fixed_wing: {
    cruise_altitude_agl: 8000, // feet AGL for fixed-wing
    takeoff_duration_ratio: 0.15, // 15% of flight for climb
    landing_duration_ratio: 0.15, // 15% of flight for descent
    can_hover: false,
  },
};

/**
 * Calculate altitude and flight phase for air ambulances based on progress
 *
 * @param vehicleType - Type of vehicle
 * @param status - Current ambulance status
 * @param progress - Progress through current phase (0-1)
 * @returns Altitude in feet AGL and flight phase
 */
function calculateFlightAltitude(
  vehicleType: AmbulanceState["vehicle_type"],
  status: AmbulanceState["status"],
  progress: number,
): {
  altitude_agl_feet: number;
  flight_phase: FlightPhase;
  is_airborne: boolean;
} {
  // Non-air vehicles are always on ground
  if (vehicleType !== "air" && vehicleType !== "air_fixed_wing") {
    return { altitude_agl_feet: 0, flight_phase: "ground", is_airborne: false };
  }

  // Ground phases: idle, at_scene, at_hospital
  if (status === "idle" || status === "at_scene" || status === "at_hospital") {
    return { altitude_agl_feet: 0, flight_phase: "ground", is_airborne: false };
  }

  // Dispatched but not yet moving (startup phase)
  if (status === "dispatched") {
    return { altitude_agl_feet: 0, flight_phase: "ground", is_airborne: false };
  }

  // Get flight params for this aircraft type
  const params = FLIGHT_PARAMS[vehicleType];
  const cruiseAlt = params.cruise_altitude_agl;
  const takeoffRatio = params.takeoff_duration_ratio;
  const landingRatio = params.landing_duration_ratio;

  // In-flight phases: en_route_to_scene, en_route_to_hospital, returning
  if (
    status === "en_route_to_scene" ||
    status === "en_route_to_hospital" ||
    status === "returning"
  ) {
    // Clamp progress to 0-1
    const p = Math.max(0, Math.min(1, progress));

    if (p < takeoffRatio) {
      // Climbing phase (0% to takeoffRatio%)
      const climbProgress = p / takeoffRatio;
      return {
        altitude_agl_feet: cruiseAlt * climbProgress,
        flight_phase: "climb",
        is_airborne: true,
      };
    } else if (p > 1 - landingRatio) {
      // Descending phase ((1-landingRatio)% to 100%)
      const descentProgress = (p - (1 - landingRatio)) / landingRatio;
      return {
        altitude_agl_feet: cruiseAlt * (1 - descentProgress),
        flight_phase: "descent",
        is_airborne: true,
      };
    } else {
      // Cruising phase (steady altitude)
      return {
        altitude_agl_feet: cruiseAlt,
        flight_phase: "cruise",
        is_airborne: true,
      };
    }
  }

  // Default: on ground
  return { altitude_agl_feet: 0, flight_phase: "ground", is_airborne: false };
}

interface UseSimulationPlayerReturn {
  isPlaying: boolean;
  currentTime: number;
  totalDuration: number;
  speed: number;
  ambulances: Map<string, AmbulanceState>;
  metrics: SimulationMetrics;
  events: SimulationEvent[];
  play: () => void;
  pause: () => void;
  reset: () => void;
  setSpeed: (speed: number) => void;
  seek: (time: number) => void;
}

/**
 * Custom hook for managing simulation playback and animation
 * Handles event processing, ambulance position updates, and metrics calculation
 */
export function useSimulationPlayer(
  simulationResults: SimulationResults | null,
  ambulanceConfig: Ambulance[],
): UseSimulationPlayerReturn {
  const [isPlaying, setIsPlaying] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [speed, setSpeedState] = useState(10); // Default to 10 min/s
  const [ambulances, setAmbulances] = useState<Map<string, AmbulanceState>>(
    new Map(),
  );
  const [metrics, setMetrics] = useState<SimulationMetrics>({
    activeTransfers: 0,
    completedTransfers: 0,
    averageWaitTime: 0,
    averageTransportTime: 0,
    waitTimeSeries: [],
    transportTimeSeries: [],
    hospitalUtilization: new Map(),
  });

  const animationFrameRef = useRef<number>();
  const lastUpdateRef = useRef<number>(Date.now());
  const eventsRef = useRef<SimulationEvent[]>([]);
  const totalDurationRef = useRef<number>(168); // Default 168 hours (1 week)

  // Initialize ambulances from config
  useEffect(() => {
    if (!ambulanceConfig || ambulanceConfig.length === 0) return;

    const initialAmbulances = new Map<string, AmbulanceState>();
    ambulanceConfig.forEach((amb) => {
      // Normalize transport_mode to lowercase to match filter types
      const vehicleType = amb.transport_mode
        ?.toLowerCase()
        .replace("ground_", "ground_") as AmbulanceState["vehicle_type"];
      initialAmbulances.set(amb.id, {
        id: amb.id,
        position: { lat: amb.base_lat, lng: amb.base_lon },
        status: "idle",
        vehicle_type: vehicleType,
        progress: 0,
        path: [],
        service_type: amb.service_type,
        operator: amb.operator,
        // Air ambulance: idle at ground level
        altitude_agl_feet: 0,
        flight_phase: "ground",
        is_airborne: false,
      });
    });
    setAmbulances(initialAmbulances);
  }, [ambulanceConfig]);

  // Load and process simulation events
  useEffect(() => {
    if (!simulationResults) return;

    // Store sorted events
    const sortedEvents = [...simulationResults.events].sort(
      (a, b) => a.timestamp - b.timestamp,
    );
    eventsRef.current = sortedEvents;

    // Calculate total duration
    if (sortedEvents.length > 0) {
      const maxTime = Math.max(...sortedEvents.map((e) => e.timestamp));
      totalDurationRef.current = maxTime;
    }

    // Reset animation state
    setCurrentTime(0);
    setIsPlaying(false);
  }, [simulationResults]);

  // Calculate metrics based on events up to current time
  const calculateMetrics = useCallback((time: number): SimulationMetrics => {
    const relevantEvents = eventsRef.current.filter((e) => e.timestamp <= time);

    const completedTransfers = relevantEvents.filter(
      (e) => e.event_type === "transfer_completed",
    ).length;
    const activeDispatches = relevantEvents.filter(
      (e) => e.event_type === "ambulance_dispatched",
    ).length;
    const activeTransfers = activeDispatches - completedTransfers;

    // Calculate averages
    const completedWithTime = relevantEvents.filter(
      (e) => e.event_type === "transfer_completed" && e.wait_time !== undefined,
    );
    const avgWaitTime =
      completedWithTime.length > 0
        ? completedWithTime.reduce((sum, e) => sum + (e.wait_time || 0), 0) /
          completedWithTime.length
        : 0;

    const completedWithTransport = relevantEvents.filter(
      (e) =>
        e.event_type === "transfer_completed" && e.transport_time !== undefined,
    );
    const avgTransportTime =
      completedWithTransport.length > 0
        ? completedWithTransport.reduce(
            (sum, e) => sum + (e.transport_time || 0),
            0,
          ) / completedWithTransport.length
        : 0;

    // Build time series (sample every hour)
    const waitTimeSeries: TimeSeriesDataPoint[] = [];
    const transportTimeSeries: TimeSeriesDataPoint[] = [];

    for (let t = 0; t <= time; t += 1) {
      const eventsUpToT = eventsRef.current.filter(
        (e) => e.timestamp <= t && e.event_type === "transfer_completed",
      );
      if (eventsUpToT.length > 0) {
        const avgWait =
          eventsUpToT.reduce((sum, e) => sum + (e.wait_time || 0), 0) /
          eventsUpToT.length;
        const avgTransport =
          eventsUpToT.reduce((sum, e) => sum + (e.transport_time || 0), 0) /
          eventsUpToT.length;
        waitTimeSeries.push({ time: t, value: avgWait });
        transportTimeSeries.push({ time: t, value: avgTransport });
      }
    }

    // Hospital utilization (placeholder - would need hospital capacity data)
    const hospitalUtilization = new Map<string, number>();

    return {
      activeTransfers,
      completedTransfers,
      averageWaitTime: avgWaitTime,
      averageTransportTime: avgTransportTime,
      waitTimeSeries,
      transportTimeSeries,
      hospitalUtilization,
    };
  }, []);

  // Update ambulance positions based on current time
  const updateAmbulancePositions = useCallback(
    (time: number) => {
      if (!ambulanceConfig || ambulanceConfig.length === 0) return;

      const updatedAmbulances = new Map<string, AmbulanceState>();

      // For each ambulance, find its current state based on events
      ambulanceConfig.forEach((ambConfig) => {
        const ambEvents = eventsRef.current
          .filter((e) => e.ambulance_id === ambConfig.id && e.timestamp <= time)
          .sort((a, b) => a.timestamp - b.timestamp);

        const basePosition: Position = {
          lat: ambConfig.base_lat,
          lng: ambConfig.base_lon,
        };

        if (ambEvents.length === 0) {
          // Ambulance is idle at base
          const vehicleType =
            ambConfig.transport_mode?.toLowerCase() as AmbulanceState["vehicle_type"];
          updatedAmbulances.set(ambConfig.id, {
            id: ambConfig.id,
            position: basePosition,
            status: "idle",
            vehicle_type: vehicleType,
            progress: 0,
            path: [],
            service_type: ambConfig.service_type,
            operator: ambConfig.operator,
            // Air ambulance: idle at ground level
            altitude_agl_feet: 0,
            flight_phase: "ground",
            is_airborne: false,
          });
          return;
        }

        // Get the most recent event for this ambulance
        const lastEvent = ambEvents[ambEvents.length - 1];

        // Find key events for the current/most recent transfer
        let dispatchEvent: SimulationEvent | undefined;
        let arrivedAtSceneEvent: SimulationEvent | undefined;
        let departedSceneEvent: SimulationEvent | undefined;
        let arrivedAtHospitalEvent: SimulationEvent | undefined;
        let completionEvent: SimulationEvent | undefined;
        let returningEvent: SimulationEvent | undefined;
        let returnedEvent: SimulationEvent | undefined;

        // Find the most recent dispatch event
        for (let i = ambEvents.length - 1; i >= 0; i--) {
          if (ambEvents[i].event_type === "ambulance_dispatched") {
            dispatchEvent = ambEvents[i];
            break;
          }
        }

        if (dispatchEvent) {
          const transferId = dispatchEvent.transfer_id;

          // Find subsequent events for this transfer
          arrivedAtSceneEvent = eventsRef.current.find(
            (e) =>
              e.event_type === "ambulance_arrived_at_scene" &&
              e.transfer_id === transferId &&
              e.timestamp > dispatchEvent!.timestamp,
          );

          departedSceneEvent = eventsRef.current.find(
            (e) =>
              e.event_type === "ambulance_departed_scene" &&
              e.transfer_id === transferId &&
              e.timestamp > dispatchEvent!.timestamp,
          );

          arrivedAtHospitalEvent = eventsRef.current.find(
            (e) =>
              e.event_type === "ambulance_arrived_at_hospital" &&
              e.transfer_id === transferId &&
              e.timestamp > dispatchEvent!.timestamp,
          );

          completionEvent = eventsRef.current.find(
            (e) =>
              e.event_type === "transfer_completed" &&
              e.transfer_id === transferId &&
              e.timestamp > dispatchEvent!.timestamp,
          );

          returningEvent = eventsRef.current.find(
            (e) =>
              e.event_type === "ambulance_returning" &&
              e.transfer_id === transferId &&
              e.timestamp > dispatchEvent!.timestamp,
          );

          returnedEvent = eventsRef.current.find(
            (e) =>
              e.event_type === "ambulance_returned" &&
              e.transfer_id === transferId &&
              e.timestamp > dispatchEvent!.timestamp,
          );
        }

        // Determine status and position based on which phase we're in
        let status: AmbulanceState["status"] = "idle";
        let position: Position = basePosition;
        let progress = 0;
        let path: Position[] = [];

        if (dispatchEvent && time >= dispatchEvent.timestamp) {
          // Transfer is active - determine which phase

          // Get origin and destination coordinates
          const originLat = dispatchEvent.origin_lat;
          const originLng = dispatchEvent.origin_lng;
          const destLat = dispatchEvent.destination_lat;
          const destLng = dispatchEvent.destination_lng;

          const hasCoords =
            originLat != null &&
            originLng != null &&
            destLat != null &&
            destLng != null;

          if (returnedEvent && time >= returnedEvent.timestamp) {
            // PHASE 6: Ambulance has returned to base - truly idle
            status = "idle";
            position = basePosition;
            progress = 0;
          } else if (returningEvent && time >= returningEvent.timestamp) {
            // PHASE 5: Returning from hospital to base
            status = "returning";

            const phaseStart = returningEvent.timestamp;
            const phaseEnd = returnedEvent
              ? returnedEvent.timestamp
              : phaseStart + 30; // fallback 30 min
            progress = Math.min(
              1,
              (time - phaseStart) / (phaseEnd - phaseStart),
            );

            // Get return route coordinates from the returning event
            const returnOriginLat = returningEvent.origin_lat;
            const returnOriginLng = returningEvent.origin_lng;
            const returnDestLat = returningEvent.destination_lat;
            const returnDestLng = returningEvent.destination_lng;

            // Determine the start point for return journey (hospital location)
            // Try multiple sources: returning event coords, arrivedAtHospital, or dispatch destination
            let hospitalLat: number | undefined = returnOriginLat;
            let hospitalLng: number | undefined = returnOriginLng;
            if (hospitalLat == null || hospitalLng == null) {
              // Try arrivedAtHospital event coordinates
              if (arrivedAtHospitalEvent) {
                hospitalLat = arrivedAtHospitalEvent.destination_lat;
                hospitalLng = arrivedAtHospitalEvent.destination_lng;
              }
            }
            if (hospitalLat == null || hospitalLng == null) {
              // Fall back to dispatch destination
              hospitalLat = destLat;
              hospitalLng = destLng;
            }

            // Determine the end point (base location)
            let returnBaseLat: number | undefined = returnDestLat;
            let returnBaseLng: number | undefined = returnDestLng;
            if (returnBaseLat == null || returnBaseLng == null) {
              returnBaseLat = basePosition.lat;
              returnBaseLng = basePosition.lng;
            }

            const hasReturnCoords =
              hospitalLat != null &&
              hospitalLng != null &&
              returnBaseLat != null &&
              returnBaseLng != null;

            if (hasReturnCoords) {
              // Check for route geometry in the returning event
              const routeGeom = returningEvent.route_geometry;
              if (
                routeGeom &&
                typeof routeGeom === "object" &&
                "coordinates" in routeGeom
              ) {
                const coords = routeGeom.coordinates;
                if (coords && coords.length > 1) {
                  const targetIndex = Math.min(
                    Math.floor(progress * (coords.length - 1)),
                    coords.length - 2,
                  );
                  const segmentProgress =
                    progress * (coords.length - 1) - targetIndex;
                  const [lng1, lat1] = coords[targetIndex];
                  const [lng2, lat2] = coords[targetIndex + 1];
                  position = interpolatePosition(
                    { lat: lat1, lng: lng1 },
                    { lat: lat2, lng: lng2 },
                    segmentProgress,
                  );
                  path = coords.map(([lng, lat]) => ({ lat, lng }));
                } else {
                  // Linear interpolation hospital -> base
                  const hospitalPos = { lat: hospitalLat!, lng: hospitalLng! };
                  const basePos = { lat: returnBaseLat!, lng: returnBaseLng! };
                  position = interpolatePosition(
                    hospitalPos,
                    basePos,
                    progress,
                  );
                  path = [hospitalPos, basePos];
                }
              } else {
                // Linear interpolation hospital -> base
                const hospitalPos = { lat: hospitalLat!, lng: hospitalLng! };
                const basePos = { lat: returnBaseLat!, lng: returnBaseLng! };
                position = interpolatePosition(hospitalPos, basePos, progress);
                path = [hospitalPos, basePos];
              }
            } else {
              // Ultimate fallback: stay at base (shouldn't happen with proper events)
              position = basePosition;
            }
          } else if (completionEvent && time >= completionEvent.timestamp) {
            // PHASE 4b: Transfer complete, waiting for return (at hospital)
            // Note: PHASE 4a and 4b are intentionally separate for future differentiation
            // (e.g., different UI indicators for "handoff in progress" vs "ready to return")
            status = "at_hospital";
            if (hasCoords) {
              position = { lat: destLat!, lng: destLng! };
            }
            progress = 1;
          } else if (
            arrivedAtHospitalEvent &&
            time >= arrivedAtHospitalEvent.timestamp
          ) {
            // PHASE 4a: At hospital (handoff in progress)
            status = "at_hospital";
            if (hasCoords) {
              position = { lat: destLat!, lng: destLng! };
            }
            progress = 1;
          } else if (
            departedSceneEvent &&
            time >= departedSceneEvent.timestamp
          ) {
            // PHASE 3: Traveling from ORIGIN to DESTINATION (with patient)
            status = "en_route_to_hospital";

            const phaseStart = departedSceneEvent.timestamp;
            const phaseEnd = arrivedAtHospitalEvent
              ? arrivedAtHospitalEvent.timestamp
              : completionEvent
                ? completionEvent.timestamp
                : phaseStart + 60; // fallback 1 hour
            progress = Math.min(
              1,
              (time - phaseStart) / (phaseEnd - phaseStart),
            );

            if (hasCoords) {
              // Check for route geometry in the departed_scene event
              const routeGeom = departedSceneEvent.route_geometry;
              if (
                routeGeom &&
                typeof routeGeom === "object" &&
                "coordinates" in routeGeom
              ) {
                const coords = routeGeom.coordinates;
                if (coords && coords.length > 1) {
                  const targetIndex = Math.min(
                    Math.floor(progress * (coords.length - 1)),
                    coords.length - 2,
                  );
                  const segmentProgress =
                    progress * (coords.length - 1) - targetIndex;
                  const [lng1, lat1] = coords[targetIndex];
                  const [lng2, lat2] = coords[targetIndex + 1];
                  position = interpolatePosition(
                    { lat: lat1, lng: lng1 },
                    { lat: lat2, lng: lng2 },
                    segmentProgress,
                  );
                  path = coords.map(([lng, lat]) => ({ lat, lng }));
                } else {
                  const originPos = { lat: originLat!, lng: originLng! };
                  const destPos = { lat: destLat!, lng: destLng! };
                  position = interpolatePosition(originPos, destPos, progress);
                  path = [originPos, destPos];
                }
              } else {
                // Linear interpolation origin -> destination
                const originPos = { lat: originLat!, lng: originLng! };
                const destPos = { lat: destLat!, lng: destLng! };
                position = interpolatePosition(originPos, destPos, progress);
                path = [originPos, destPos];
              }
            }
          } else if (
            arrivedAtSceneEvent &&
            time >= arrivedAtSceneEvent.timestamp
          ) {
            // PHASE 2: AT SCENE - Loading patient
            status = "at_scene";
            progress = 1;
            if (hasCoords) {
              position = { lat: originLat!, lng: originLng! };
            }
          } else {
            // PHASE 1: Traveling from BASE to ORIGIN (to pick up patient)
            status = "en_route_to_scene";

            const phaseStart = dispatchEvent.timestamp;
            const phaseEnd = arrivedAtSceneEvent
              ? arrivedAtSceneEvent.timestamp
              : phaseStart + 30; // fallback 30 min
            progress = Math.min(
              1,
              (time - phaseStart) / (phaseEnd - phaseStart),
            );

            if (hasCoords) {
              // Check for route geometry in the dispatch event
              const routeGeom = dispatchEvent.route_geometry;
              const coords =
                routeGeom &&
                typeof routeGeom === "object" &&
                "coordinates" in routeGeom
                  ? routeGeom.coordinates
                  : null;

              if (coords && coords.length > 1) {
                // Interpolate along route geometry
                const targetIndex = Math.min(
                  Math.floor(progress * (coords.length - 1)),
                  coords.length - 2,
                );
                const segmentProgress =
                  progress * (coords.length - 1) - targetIndex;
                const [lng1, lat1] = coords[targetIndex];
                const [lng2, lat2] = coords[targetIndex + 1];
                position = interpolatePosition(
                  { lat: lat1, lng: lng1 },
                  { lat: lat2, lng: lng2 },
                  segmentProgress,
                );
                path = coords.map(([lng, lat]) => ({ lat, lng }));
              } else {
                // Fallback: linear interpolation base -> origin
                const scenePos = { lat: originLat!, lng: originLng! };
                position = interpolatePosition(
                  basePosition,
                  scenePos,
                  progress,
                );
                path = [basePosition, scenePos];
              }
            }
          }
        }

        // Preserve vehicle_type from config (normalized to lowercase)
        const vehicleType =
          ambConfig.transport_mode?.toLowerCase() as AmbulanceState["vehicle_type"];

        // Calculate altitude for air ambulances
        const { altitude_agl_feet, flight_phase, is_airborne } =
          calculateFlightAltitude(vehicleType, status, progress);

        updatedAmbulances.set(ambConfig.id, {
          id: ambConfig.id,
          position,
          status,
          vehicle_type: vehicleType,
          progress,
          path,
          currentTransferId: lastEvent.transfer_id,
          service_type: ambConfig.service_type,
          operator: ambConfig.operator,
          // Air ambulance altitude tracking
          altitude_agl_feet,
          flight_phase,
          is_airborne,
        });
      });

      setAmbulances(updatedAmbulances);
    },
    [ambulanceConfig],
  );

  // Animation loop - use refs to avoid recreating the loop when dependencies change
  const speedRef = useRef(speed);
  const updateAmbulancePositionsRef = useRef(updateAmbulancePositions);
  const calculateMetricsRef = useRef(calculateMetrics);

  // Keep refs in sync
  speedRef.current = speed;
  updateAmbulancePositionsRef.current = updateAmbulancePositions;
  calculateMetricsRef.current = calculateMetrics;

  // Throttle state updates to ~30fps to avoid "maximum update depth" warning
  const MIN_STATE_UPDATE_INTERVAL = 33; // ms (~30fps)
  const lastStateUpdateRef = useRef<number>(0);
  const currentTimeRef = useRef<number>(0);

  // Start/stop animation loop - only depends on isPlaying
  // currentTimeRef is synced in play/seek/reset before isPlaying becomes true
  useEffect(() => {
    if (isPlaying) {
      lastUpdateRef.current = Date.now();
      lastStateUpdateRef.current = Date.now();

      const loop = () => {
        const now = Date.now();
        const delta = (now - lastUpdateRef.current) / 1000; // seconds
        const simTimeDelta =
          delta * speedRef.current * SIM_HOURS_PER_REAL_SECOND; // scaled by playback speed

        lastUpdateRef.current = now;

        // Update internal time ref (always, for accurate simulation)
        currentTimeRef.current += simTimeDelta;

        // Check if we've reached the end
        if (currentTimeRef.current >= totalDurationRef.current) {
          currentTimeRef.current = totalDurationRef.current;
          setCurrentTime(totalDurationRef.current);
          setIsPlaying(false);
          return; // Stop the loop
        }

        // Throttle React state updates to reduce re-renders
        const timeSinceStateUpdate = now - lastStateUpdateRef.current;
        if (timeSinceStateUpdate >= MIN_STATE_UPDATE_INTERVAL) {
          lastStateUpdateRef.current = now;

          // Batch all state updates together
          const newTime = currentTimeRef.current;
          setCurrentTime(newTime);
          updateAmbulancePositionsRef.current(newTime);
          const newMetrics = calculateMetricsRef.current(newTime);
          setMetrics(newMetrics);
        }

        animationFrameRef.current = requestAnimationFrame(loop);
      };

      animationFrameRef.current = requestAnimationFrame(loop);

      return () => {
        if (animationFrameRef.current) {
          cancelAnimationFrame(animationFrameRef.current);
        }
      };
    }
  }, [isPlaying]);

  // Control functions
  const play = useCallback(() => {
    if (currentTime >= totalDurationRef.current) {
      setCurrentTime(0);
      currentTimeRef.current = 0; // Keep ref in sync
    } else {
      currentTimeRef.current = currentTime; // Sync ref with current state
    }
    setIsPlaying(true);
  }, [currentTime]);

  const pause = useCallback(() => {
    setIsPlaying(false);
  }, []);

  const reset = useCallback(() => {
    setIsPlaying(false);
    setCurrentTime(0);
    currentTimeRef.current = 0; // Keep ref in sync for next play
    updateAmbulancePositions(0);
    setMetrics(calculateMetrics(0));
  }, [updateAmbulancePositions, calculateMetrics]);

  const setSpeed = useCallback((newSpeed: number) => {
    setSpeedState(newSpeed);
  }, []);

  const seek = useCallback(
    (time: number) => {
      const clampedTime = Math.max(0, Math.min(time, totalDurationRef.current));
      setCurrentTime(clampedTime);
      currentTimeRef.current = clampedTime; // Keep ref in sync for next play
      updateAmbulancePositions(clampedTime);
      setMetrics(calculateMetrics(clampedTime));
    },
    [updateAmbulancePositions, calculateMetrics],
  );

  return {
    isPlaying,
    currentTime,
    totalDuration: totalDurationRef.current,
    speed,
    ambulances,
    metrics,
    events: eventsRef.current,
    play,
    pause,
    reset,
    setSpeed,
    seek,
  };
}

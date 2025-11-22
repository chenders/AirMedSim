import { useState, useEffect, useRef, useCallback } from "react";
import type {
  SimulationResults,
  SimulationEvent,
  AmbulanceState,
  SimulationMetrics,
  Position,
  TimeSeriesDataPoint,
  Ambulance,
} from "../types";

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
  const [speed, setSpeedState] = useState(1);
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
      initialAmbulances.set(amb.id, {
        id: amb.id,
        position: { lat: amb.base_lat, lng: amb.base_lon },
        status: "idle",
        vehicle_type: amb.transport_mode as AmbulanceState["vehicle_type"],
        progress: 0,
        path: [],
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
        e.event_type === "transfer_completed" && e.total_time !== undefined,
    );
    const avgTransportTime =
      completedWithTransport.length > 0
        ? completedWithTransport.reduce(
            (sum, e) => sum + (e.total_time || 0),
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
          eventsUpToT.reduce((sum, e) => sum + (e.total_time || 0), 0) /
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

        if (ambEvents.length === 0) {
          // Ambulance is idle at base
          updatedAmbulances.set(ambConfig.id, {
            id: ambConfig.id,
            position: { lat: ambConfig.base_lat, lng: ambConfig.base_lon },
            status: "idle",
            progress: 0,
            path: [],
          });
          return;
        }

        // Get the most recent event for this ambulance
        const lastEvent = ambEvents[ambEvents.length - 1];

        // Find the next event after current time (if any) - reserved for predictive positioning
        // const nextEvent = eventsRef.current.find(
        //   (e) => e.ambulance_id === ambConfig.id && e.timestamp > time,
        // );

        // Determine status and position based on events
        let status: AmbulanceState["status"] = "idle";
        let position: Position = {
          lat: ambConfig.base_lat,
          lng: ambConfig.base_lon,
        };
        let progress = 0;
        let path: Position[] = [];

        // Find the most recent dispatch event (may not be the lastEvent)
        // Use reverse iteration since findLast() isn't available in all browsers
        let dispatchEvent: SimulationEvent | undefined;
        for (let i = ambEvents.length - 1; i >= 0; i--) {
          if (ambEvents[i].event_type === "ambulance_dispatched") {
            dispatchEvent = ambEvents[i];
            break;
          }
        }

        if (dispatchEvent) {
          // Find the completion event for this transfer
          const completionEvent = eventsRef.current.find(
            (e) =>
              e.event_type === "transfer_completed" &&
              e.transfer_id === dispatchEvent.transfer_id &&
              e.timestamp > dispatchEvent.timestamp,
          );

          // Check if we're currently in transit (after dispatch, before/during completion)
          if (
            time >= dispatchEvent.timestamp &&
            (!completionEvent || time < completionEvent.timestamp)
          ) {
            // Ambulance is en route
            status = "en_route_to_hospital";

            const endTime = completionEvent
              ? completionEvent.timestamp
              : dispatchEvent.timestamp + 60;
            progress =
              (time - dispatchEvent.timestamp) /
              (endTime - dispatchEvent.timestamp);

            // If we have coordinates, interpolate position along the route
            if (
              dispatchEvent.origin_lat &&
              dispatchEvent.origin_lng &&
              dispatchEvent.destination_lat &&
              dispatchEvent.destination_lng
            ) {
              const originLat = dispatchEvent.origin_lat;
              const originLng = dispatchEvent.origin_lng;
              const destLat = dispatchEvent.destination_lat;
              const destLng = dispatchEvent.destination_lng;

              // Check if we have route geometry (actual road path)
              if (
                dispatchEvent.route_geometry &&
                typeof dispatchEvent.route_geometry === "object" &&
                "coordinates" in dispatchEvent.route_geometry
              ) {
                // Use route geometry for realistic road-following animation
                const coords = dispatchEvent.route_geometry.coordinates;
                if (coords && coords.length > 1) {
                  // Find position along the route based on progress
                  const targetIndex = Math.min(
                    Math.floor(progress * (coords.length - 1)),
                    coords.length - 2,
                  );
                  const segmentProgress =
                    progress * (coords.length - 1) - targetIndex;

                  const [lng1, lat1] = coords[targetIndex];
                  const [lng2, lat2] = coords[targetIndex + 1];

                  position = {
                    lat: lat1 + (lat2 - lat1) * segmentProgress,
                    lng: lng1 + (lng2 - lng1) * segmentProgress,
                  };

                  // Store the full path for potential polyline visualization
                  path = coords.map(([lng, lat]) => ({ lat, lng }));
                } else {
                  // Fallback to linear if coords are invalid
                  position = {
                    lat: originLat + (destLat - originLat) * progress,
                    lng: originLng + (destLng - originLng) * progress,
                  };
                }
              } else {
                // Linear interpolation between origin and destination (fallback)
                position = {
                  lat: originLat + (destLat - originLat) * progress,
                  lng: originLng + (destLng - originLng) * progress,
                };
              }
            } else {
              // Fallback: keep at base if coordinates not available
              console.warn(
                `[${ambConfig.id}] No coordinates in dispatch event`,
                dispatchEvent,
              );
              position = { lat: ambConfig.base_lat, lng: ambConfig.base_lon };
            }
          }
        }

        updatedAmbulances.set(ambConfig.id, {
          id: ambConfig.id,
          position,
          status,
          progress,
          path,
          currentTransferId: lastEvent.transfer_id,
        });
      });

      setAmbulances(updatedAmbulances);
    },
    [ambulanceConfig],
  );

  // Animation loop
  const animate = useCallback(() => {
    const now = Date.now();
    const delta = (now - lastUpdateRef.current) / 1000; // seconds
    const simTimeDelta = delta * speed; // scaled by playback speed

    setCurrentTime((prevTime) => {
      const newTime = prevTime + simTimeDelta;

      // Stop at end
      if (newTime >= totalDurationRef.current) {
        setIsPlaying(false);
        return totalDurationRef.current;
      }

      // Update ambulance positions
      updateAmbulancePositions(newTime);

      // Update metrics
      const newMetrics = calculateMetrics(newTime);
      setMetrics(newMetrics);

      return newTime;
    });

    lastUpdateRef.current = now;
  }, [speed, updateAmbulancePositions, calculateMetrics]);

  // Start/stop animation loop
  useEffect(() => {
    if (isPlaying) {
      lastUpdateRef.current = Date.now();

      const loop = () => {
        animate();
        animationFrameRef.current = requestAnimationFrame(loop);
      };

      animationFrameRef.current = requestAnimationFrame(loop);

      return () => {
        if (animationFrameRef.current) {
          cancelAnimationFrame(animationFrameRef.current);
        }
      };
    }
  }, [isPlaying, animate]);

  // Control functions
  const play = useCallback(() => {
    if (currentTime >= totalDurationRef.current) {
      setCurrentTime(0);
    }
    setIsPlaying(true);
  }, [currentTime]);

  const pause = useCallback(() => {
    setIsPlaying(false);
  }, []);

  const reset = useCallback(() => {
    setIsPlaying(false);
    setCurrentTime(0);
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

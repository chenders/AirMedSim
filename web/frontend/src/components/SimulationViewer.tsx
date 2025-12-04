import { GoogleMap, MarkerF, InfoWindow } from "@react-google-maps/api";
import { useState, useRef, useEffect, useMemo } from "react";
import { Link } from "react-router-dom";
import { PlaybackControls } from "./PlaybackControls";
import { MetricsDashboard } from "./MetricsDashboard";
import { AnimatedAmbulance } from "./AnimatedAmbulance";
import { TransfersPanel } from "./TransfersPanel";
import { ResizablePanel } from "./ResizablePanel";
import { AmbulanceFilter, type AmbulanceType } from "./AmbulanceFilter";
import { MapLegend } from "./MapLegend";
import { useSimulationPlayer } from "../hooks/useSimulationPlayer";
import type { Hospital, SimulationResults, Ambulance } from "../types";
import { darkMapStyles } from "../constants/mapStyles";
import { getHospitalColor } from "../constants/colors";
import { createMarkerIcon } from "../utils/mapUtils";

interface SimulationViewerProps {
  results: SimulationResults;
  hospitals: Hospital[];
  ambulances: Ambulance[];
}

type PlaybackMode = "normal" | "yakety";

// Fallback center if no data available
const FALLBACK_CENTER = { lat: 46.8797, lng: -110.3626 };
const DEFAULT_ZOOM = 7;

/**
 * Calculate the geographic center of a set of hospitals
 */
function calculateMapCenter(hospitals: Hospital[]): {
  lat: number;
  lng: number;
} {
  if (!hospitals || hospitals.length === 0) {
    return FALLBACK_CENTER;
  }

  const sum = hospitals.reduce(
    (acc, h) => ({
      lat: acc.lat + h.latitude,
      lng: acc.lng + h.longitude,
    }),
    { lat: 0, lng: 0 },
  );

  return {
    lat: sum.lat / hospitals.length,
    lng: sum.lng / hospitals.length,
  };
}

/**
 * Calculate appropriate zoom level based on geographic spread
 * Thresholds calibrated for Google Maps at mid-latitudes (~40°N)
 */
function calculateZoom(hospitals: Hospital[]): number {
  if (!hospitals || hospitals.length < 2) {
    return DEFAULT_ZOOM;
  }

  const lats = hospitals.map((h) => h.latitude);
  const lngs = hospitals.map((h) => h.longitude);

  const latSpread = Math.max(...lats) - Math.min(...lats);
  const lngSpread = Math.max(...lngs) - Math.min(...lngs);
  const maxSpread = Math.max(latSpread, lngSpread);

  // Calibrated thresholds for appropriate zoom levels
  // At ~40°N latitude: 1° ≈ 69 miles lat, 53 miles lng
  if (maxSpread > 8) return 5; // ~500+ miles
  if (maxSpread > 4) return 6; // ~250-500 miles
  if (maxSpread > 2) return 7; // ~125-250 miles
  if (maxSpread > 1) return 8; // ~60-125 miles
  if (maxSpread > 0.6) return 9; // ~40-60 miles
  if (maxSpread > 0.3) return 10; // ~20-40 miles
  if (maxSpread > 0.15) return 11; // ~10-20 miles
  if (maxSpread > 0.07) return 12; // ~5-10 miles
  return 13; // <5 miles
}

const mapOptions: google.maps.MapOptions = {
  disableDefaultUI: true,
  zoomControl: true,
  styles: darkMapStyles,
};

const containerStyle = {
  width: "100%",
  height: "100%",
};

/**
 * SimulationViewer is the main container for simulation playback
 * Combines the map, playback controls, metrics dashboard, and animated ambulances
 */
export function SimulationViewer({
  results,
  hospitals,
  ambulances,
}: SimulationViewerProps) {
  const [selectedHospital, setSelectedHospital] = useState<Hospital | null>(
    null,
  );

  // Calculate dynamic map center and zoom based on hospital locations
  const mapCenter = useMemo(() => calculateMapCenter(hospitals), [hospitals]);
  const mapZoom = useMemo(() => calculateZoom(hospitals), [hospitals]);

  // Map ref for programmatic control
  const mapRef = useRef<google.maps.Map | null>(null);
  const [mapLoaded, setMapLoaded] = useState(false);

  // Pan to center when hospitals change OR when map loads
  // (GoogleMap only uses center prop for initial render, ignores changes after)
  useEffect(() => {
    if (mapLoaded && mapRef.current && hospitals.length > 0) {
      mapRef.current.panTo(mapCenter);
      mapRef.current.setZoom(mapZoom);
    }
  }, [mapLoaded, mapCenter, mapZoom, hospitals.length]);

  // Playback mode state
  const [playbackMode, setPlaybackMode] = useState<PlaybackMode>("normal");
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const transfersPanelRef = useRef<HTMLDivElement | null>(null);
  const hasScrolledToTransfers = useRef(false);
  const [highlightTransfers, setHighlightTransfers] = useState(false);

  // Ambulance type filter state - all types visible by default
  const [visibleAmbulanceTypes, setVisibleAmbulanceTypes] = useState<
    Set<AmbulanceType>
  >(
    new Set([
      "ground_bls",
      "ground_als",
      "ground_cct",
      "air",
      "air_fixed_wing",
    ]),
  );

  const toggleAmbulanceType = (type: AmbulanceType) => {
    setVisibleAmbulanceTypes((prev) => {
      const next = new Set(prev);
      if (next.has(type)) {
        next.delete(type);
      } else {
        next.add(type);
      }
      return next;
    });
  };

  const {
    isPlaying,
    currentTime,
    totalDuration,
    speed,
    ambulances: ambulanceStates,
    metrics,
    events,
    play,
    pause,
    reset,
    setSpeed,
    seek,
  } = useSimulationPlayer(results, ambulances);

  // Sync audio playback with simulation state in Yakety mode
  useEffect(() => {
    const audio = audioRef.current;
    if (!audio || playbackMode !== "yakety") return;

    if (isPlaying) {
      audio.play().catch(() => {
        // Browser may block autoplay - user interaction required
      });
    } else {
      audio.pause();
    }
  }, [isPlaying, playbackMode]);

  // Reset audio when simulation resets (currentTime goes to 0)
  useEffect(() => {
    const audio = audioRef.current;
    if (!audio || playbackMode !== "yakety") return;

    if (currentTime === 0) {
      audio.currentTime = 0;
    }
  }, [currentTime, playbackMode]);

  // Stop audio when switching away from Yakety mode
  useEffect(() => {
    const audio = audioRef.current;
    if (!audio) return;

    if (playbackMode !== "yakety") {
      audio.pause();
      audio.currentTime = 0;
    }
  }, [playbackMode]);

  // Scroll to transfers panel when playing and at least 2 transfers are active
  useEffect(() => {
    if (
      !isPlaying ||
      hasScrolledToTransfers.current ||
      !transfersPanelRef.current
    ) {
      return;
    }

    const panelElement = transfersPanelRef.current;
    const transferCards = panelElement.querySelectorAll(
      '[data-testid="transfer-card"]',
    );

    // Wait until we have at least 2 transfers before scrolling
    if (transferCards.length < 2) {
      return;
    }

    hasScrolledToTransfers.current = true;
    const cardHeight = transferCards[0]?.clientHeight || 100;

    // Store timeout IDs for cleanup
    let timer2: ReturnType<typeof setTimeout>;

    // Wait 0.5s so user can see the transfer appear before scrolling
    // Always scroll since dynamic content (metrics graphs) can push transfers out of view
    const timer1 = setTimeout(() => {
      // Check ref is still valid after timeout
      if (!transfersPanelRef.current) return;

      // Scroll to show transfers panel with offset to peek at second card
      transfersPanelRef.current.scrollIntoView({
        behavior: "smooth",
        block: "start",
      });

      // After scrolling into view, adjust to show peek of second card and trigger highlight
      timer2 = setTimeout(() => {
        // Check ref is still valid after timeout
        if (!transfersPanelRef.current) return;

        const scrollContainer =
          transfersPanelRef.current.closest(".overflow-y-auto");
        if (scrollContainer) {
          // Add a small offset so user sees there's more content
          scrollContainer.scrollTop = Math.max(
            0,
            scrollContainer.scrollTop - cardHeight * 0.25,
          );
        }
        // Trigger attention animation - TransfersPanel handles timing internally (2500ms)
        setHighlightTransfers(true);
      }, 500);
    }, 500);

    // Cleanup timeouts on unmount or effect re-run
    return () => {
      clearTimeout(timer1);
      clearTimeout(timer2);
    };
  }, [isPlaying, events, currentTime]);

  // Reset scroll flag when simulation is reset
  useEffect(() => {
    if (currentTime === 0) {
      hasScrolledToTransfers.current = false;
    }
  }, [currentTime]);

  return (
    <div
      className="relative w-full h-screen flex flex-col bg-gray-900"
      data-testid="simulation-viewer"
    >
      <header
        className="bg-gradient-to-r from-gray-800 to-gray-900 text-white px-3 md:px-6 py-2 shadow-lg border-b border-gray-700"
        data-testid="simulation-header"
      >
        <div className="flex items-center justify-between">
          <Link
            to="/"
            className="text-base md:text-lg font-bold hover:text-primary-400 transition-colors"
          >
            🚑 <span className="hidden sm:inline">AirMedSim</span>
          </Link>
          <div className="flex items-center gap-2">
            <label
              htmlFor="mode-select"
              className="text-xs md:text-sm text-gray-300"
            >
              Mode:
            </label>
            <select
              id="mode-select"
              value={playbackMode}
              onChange={(e) => setPlaybackMode(e.target.value as PlaybackMode)}
              className="px-2 py-1.5 md:py-1 rounded border border-gray-500 bg-gray-600 text-white text-sm font-medium cursor-pointer hover:bg-gray-500 focus:outline-none focus:border-gray-400 min-h-[44px] md:min-h-0"
              data-testid="mode-select"
            >
              <option value="normal">Normal</option>
              <option value="yakety">Yakety</option>
            </select>
          </div>
        </div>
        {/* Hidden audio element for Yakety mode */}
        <audio
          ref={audioRef}
          src="/audio/yakety.mp3"
          loop
          aria-label="Yakety Sax background music for playback mode"
        />
      </header>

      <div className="flex-1 overflow-hidden">
        <ResizablePanel
          defaultRightWidth={400}
          minRightWidth={300}
          maxRightWidth={800}
          storageKey="simulation-viewer"
        >
          <div className="overflow-hidden bg-gray-950 h-full">
            <GoogleMap
              mapContainerStyle={containerStyle}
              center={mapCenter}
              zoom={mapZoom}
              options={mapOptions}
              onLoad={(map) => {
                mapRef.current = map;
                setMapLoaded(true);
              }}
            >
              {/* Hospital markers */}
              {hospitals.map((hospital) => {
                const color = getHospitalColor(hospital.type);
                const icon = createMarkerIcon(color);
                return (
                  <MarkerF
                    key={hospital.id}
                    position={{
                      lat: hospital.latitude,
                      lng: hospital.longitude,
                    }}
                    onClick={() => setSelectedHospital(hospital)}
                    title={hospital.name}
                    icon={icon}
                  />
                );
              })}

              {/* Animated ambulance markers (filtered by type) */}
              {Array.from(ambulanceStates.values())
                .filter((ambulanceState) => {
                  const type = ambulanceState.vehicle_type || "ground_als";
                  return visibleAmbulanceTypes.has(type as AmbulanceType);
                })
                .map((ambulanceState) => (
                  <AnimatedAmbulance
                    key={ambulanceState.id}
                    ambulanceState={ambulanceState}
                  />
                ))}

              {/* Hospital info window */}
              {selectedHospital && (
                <InfoWindow
                  position={{
                    lat: selectedHospital.latitude,
                    lng: selectedHospital.longitude,
                  }}
                  onCloseClick={() => setSelectedHospital(null)}
                >
                  <div className="p-2 max-w-[300px] bg-gray-800 text-gray-100">
                    <h3 className="m-0 mb-3 text-gray-100 text-lg font-semibold">
                      {selectedHospital.name}
                    </h3>
                    <p className="my-2 text-gray-300 text-sm leading-relaxed">
                      <strong className="text-gray-200">City:</strong>{" "}
                      {selectedHospital.city || "Unknown"}
                    </p>
                    <p className="my-2 text-gray-300 text-sm leading-relaxed">
                      <strong className="text-gray-200">Type:</strong>{" "}
                      {selectedHospital.type}
                    </p>
                    <p className="my-2 text-gray-300 text-sm leading-relaxed">
                      <strong className="text-gray-200">Beds:</strong>{" "}
                      {selectedHospital.total_beds}
                    </p>
                    <p className="my-2 text-gray-300 text-sm leading-relaxed">
                      <strong className="text-gray-200">
                        Emergency Services:
                      </strong>{" "}
                      {selectedHospital.has_emergency ? "Yes" : "No"}
                    </p>
                    {selectedHospital.rating && (
                      <p className="my-2 text-gray-300 text-sm leading-relaxed">
                        <strong className="text-gray-200">Rating:</strong>{" "}
                        {selectedHospital.rating} / 5
                      </p>
                    )}
                  </div>
                </InfoWindow>
              )}
            </GoogleMap>
          </div>

          <div className="flex flex-col h-full overflow-hidden">
            <div className="flex-1 overflow-y-auto p-3 md:p-4 bg-gray-800 [&::-webkit-scrollbar]:w-2 [&::-webkit-scrollbar-track]:bg-gray-800 [&::-webkit-scrollbar-track]:rounded [&::-webkit-scrollbar-thumb]:bg-gray-600 [&::-webkit-scrollbar-thumb]:rounded [&::-webkit-scrollbar-thumb:hover]:bg-gray-500">
              <div className="flex flex-col gap-1.5">
                <PlaybackControls
                  isPlaying={isPlaying}
                  currentTime={currentTime}
                  totalDuration={totalDuration}
                  speed={speed}
                  onPlay={play}
                  onPause={pause}
                  onReset={reset}
                  onSpeedChange={setSpeed}
                  onSeek={seek}
                />

                <MapLegend />

                <AmbulanceFilter
                  visibleTypes={visibleAmbulanceTypes}
                  onToggle={toggleAmbulanceType}
                  defaultExpanded={false}
                />

                <MetricsDashboard metrics={metrics} currentTime={currentTime} />

                <div ref={transfersPanelRef}>
                  <TransfersPanel
                    events={events}
                    currentTime={currentTime}
                    highlightActive={highlightTransfers}
                    ambulances={ambulanceStates}
                  />
                </div>
              </div>
            </div>
          </div>
        </ResizablePanel>
      </div>
    </div>
  );
}

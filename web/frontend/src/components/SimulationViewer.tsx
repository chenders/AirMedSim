import { GoogleMap, MarkerF, InfoWindow } from "@react-google-maps/api";
import { useState, useRef, useEffect } from "react";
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

interface SimulationViewerProps {
  results: SimulationResults;
  hospitals: Hospital[];
  ambulances: Ambulance[];
}

type PlaybackMode = "normal" | "yakety";

const MONTANA_CENTER = { lat: 46.8797, lng: -110.3626 };
const DEFAULT_ZOOM = 7;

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
 * Determine marker color based on hospital type
 */
function getHospitalColor(hospital: Hospital): string {
  if (hospital.type === "Acute Care Hospitals") {
    return "#ef4444"; // Red for major hospitals
  } else if (hospital.type === "Critical Access Hospitals") {
    return "#3b82f6"; // Blue for rural hospitals
  } else if (hospital.type.includes("Veterans")) {
    return "#10b981"; // Green for VA
  } else {
    return "#8b5cf6"; // Purple for other
  }
}

/**
 * Create a custom marker icon (colored circle with white border)
 */
function createMarkerIcon(color: string): google.maps.Icon {
  return {
    url: `data:image/svg+xml;charset=UTF-8,${encodeURIComponent(`
      <svg width="20" height="20" xmlns="http://www.w3.org/2000/svg">
        <circle cx="10" cy="10" r="8" fill="${color}" stroke="white" stroke-width="2"/>
      </svg>
    `)}`,
    scaledSize: new google.maps.Size(20, 20),
    anchor: new google.maps.Point(10, 10),
  };
}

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
    if (!isPlaying || hasScrolledToTransfers.current || !transfersPanelRef.current) {
      return;
    }

    const panelElement = transfersPanelRef.current;
    const transferCards = panelElement.querySelectorAll('[data-testid="transfer-card"]');

    // Wait until we have at least 2 transfers before scrolling
    if (transferCards.length < 2) {
      return;
    }

    hasScrolledToTransfers.current = true;
    const cardHeight = transferCards[0]?.clientHeight || 100;

    // Check if at least one transfer is already visible in the viewport
    const firstCard = transferCards[0];
    const isTransferVisible = firstCard && (() => {
      const rect = firstCard.getBoundingClientRect();
      const scrollContainer = panelElement.closest('.overflow-y-auto');
      if (!scrollContainer) return false;
      const containerRect = scrollContainer.getBoundingClientRect();
      // Check if the card is at least partially visible within the scroll container
      return rect.top < containerRect.bottom && rect.bottom > containerRect.top;
    })();

    // Wait 0.5s so user can see the transfer appear before scrolling
    setTimeout(() => {
      // Only scroll if transfers aren't already visible
      if (!isTransferVisible) {
        // Scroll to show transfers panel with offset to peek at second card
        panelElement.scrollIntoView({ behavior: "smooth", block: "start" });

        // After scrolling into view, adjust to show peek of second card and trigger highlight
        setTimeout(() => {
          const scrollContainer = panelElement.closest('.overflow-y-auto');
          if (scrollContainer) {
            // Add a small offset so user sees there's more content
            scrollContainer.scrollTop = Math.max(0, scrollContainer.scrollTop - cardHeight * 0.25);
          }
          // Trigger attention animation after scroll completes
          setHighlightTransfers(true);
          setTimeout(() => setHighlightTransfers(false), 100);
        }, 500);
      } else {
        // Transfers already visible, just trigger attention animation
        setHighlightTransfers(true);
        setTimeout(() => setHighlightTransfers(false), 100);
      }
    }, 500);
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
        className="bg-gradient-to-r from-gray-800 to-gray-900 text-white px-6 py-2 shadow-lg border-b border-gray-700"
        data-testid="simulation-header"
      >
        <div className="flex items-center justify-between">
          <Link
            to="/"
            className="text-lg font-bold hover:text-primary-400 transition-colors"
          >
            🚑 AirMedSim
          </Link>
          <div className="flex items-center gap-2">
            <label htmlFor="mode-select" className="text-sm text-gray-300">
              Mode:
            </label>
            <select
              id="mode-select"
              value={playbackMode}
              onChange={(e) => setPlaybackMode(e.target.value as PlaybackMode)}
              className="px-2 py-1 rounded border border-gray-500 bg-gray-600 text-white text-sm font-medium cursor-pointer hover:bg-gray-500 focus:outline-none focus:border-gray-400"
              data-testid="mode-select"
            >
              <option value="normal">Normal</option>
              <option value="yakety">Yakety</option>
            </select>
          </div>
        </div>
        {/* Hidden audio element for Yakety mode */}
        <audio ref={audioRef} src="/audio/yakety.mp3" loop />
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
              center={MONTANA_CENTER}
              zoom={DEFAULT_ZOOM}
              options={mapOptions}
            >
              {/* Hospital markers */}
              {hospitals.map((hospital) => {
                const color = getHospitalColor(hospital);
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
            <div className="flex-1 overflow-y-auto p-6 md:p-3 bg-gray-800 [&::-webkit-scrollbar]:w-2 [&::-webkit-scrollbar-track]:bg-gray-800 [&::-webkit-scrollbar-track]:rounded [&::-webkit-scrollbar-thumb]:bg-gray-600 [&::-webkit-scrollbar-thumb]:rounded [&::-webkit-scrollbar-thumb:hover]:bg-gray-500">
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

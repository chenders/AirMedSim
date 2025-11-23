import {
  Map,
  AdvancedMarker,
  InfoWindow,
  APIProvider,
  useMap,
} from "@vis.gl/react-google-maps";
import { useState, useEffect } from "react";
import { PlaybackControls } from "./PlaybackControls";
import { MetricsDashboard } from "./MetricsDashboard";
import { AnimatedAmbulance } from "./AnimatedAmbulance";
import { EventsPanel } from "./EventsPanel";
import { ResizablePanel } from "./ResizablePanel";
import { useSimulationPlayer } from "../hooks/useSimulationPlayer";
import type {
  Hospital,
  SimulationResults,
  Ambulance,
  AmbulanceState,
} from "../types";

interface SimulationViewerProps {
  results: SimulationResults;
  hospitals: Hospital[];
  ambulances: Ambulance[];
  onClose?: () => void;
}

const MONTANA_CENTER = { lat: 46.8797, lng: -110.3626 };
const DEFAULT_ZOOM = 7;

// Dark theme styles for Google Maps
const darkMapStyles = [
  { elementType: "geometry", stylers: [{ color: "#242f3e" }] },
  { elementType: "labels.text.stroke", stylers: [{ color: "#242f3e" }] },
  { elementType: "labels.text.fill", stylers: [{ color: "#746855" }] },
  {
    featureType: "administrative.locality",
    elementType: "labels.text.fill",
    stylers: [{ color: "#d59563" }],
  },
  {
    featureType: "poi",
    elementType: "labels.text.fill",
    stylers: [{ color: "#d59563" }],
  },
  {
    featureType: "poi.park",
    elementType: "geometry",
    stylers: [{ color: "#263c3f" }],
  },
  {
    featureType: "poi.park",
    elementType: "labels.text.fill",
    stylers: [{ color: "#6b9a76" }],
  },
  {
    featureType: "road",
    elementType: "geometry",
    stylers: [{ color: "#38414e" }],
  },
  {
    featureType: "road",
    elementType: "geometry.stroke",
    stylers: [{ color: "#212a37" }],
  },
  {
    featureType: "road",
    elementType: "labels.text.fill",
    stylers: [{ color: "#9ca5b3" }],
  },
  {
    featureType: "road.highway",
    elementType: "geometry",
    stylers: [{ color: "#746855" }],
  },
  {
    featureType: "road.highway",
    elementType: "geometry.stroke",
    stylers: [{ color: "#1f2835" }],
  },
  {
    featureType: "road.highway",
    elementType: "labels.text.fill",
    stylers: [{ color: "#f3d19c" }],
  },
  {
    featureType: "transit",
    elementType: "geometry",
    stylers: [{ color: "#2f3948" }],
  },
  {
    featureType: "transit.station",
    elementType: "labels.text.fill",
    stylers: [{ color: "#d59563" }],
  },
  {
    featureType: "water",
    elementType: "geometry",
    stylers: [{ color: "#17263c" }],
  },
  {
    featureType: "water",
    elementType: "labels.text.fill",
    stylers: [{ color: "#515c6d" }],
  },
  {
    featureType: "water",
    elementType: "labels.text.stroke",
    stylers: [{ color: "#17263c" }],
  },
];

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
 * Inner component to apply dark theme using useMap hook
 */
function DarkMapContent({
  hospitals,
  selectedHospital,
  setSelectedHospital,
  ambulanceStates,
}: {
  hospitals: Hospital[];
  selectedHospital: Hospital | null;
  setSelectedHospital: (hospital: Hospital | null) => void;
  ambulanceStates: Map<string, AmbulanceState>;
}) {
  const map = useMap();

  // Apply dark theme when map is ready
  useEffect(() => {
    if (map) {
      // Apply dark styles immediately
      map.setOptions({
        styles: darkMapStyles,
      });

      // Also apply after a delay to override any cloud-based styles
      const timeoutId = setTimeout(() => {
        map.setOptions({
          styles: darkMapStyles,
        });
      }, 100);

      return () => clearTimeout(timeoutId);
    }
  }, [map]);

  return (
    <>
      {/* Hospital markers */}
      {hospitals.map((hospital) => {
        const color = getHospitalColor(hospital);
        return (
          <AdvancedMarker
            key={hospital.id}
            position={{
              lat: hospital.latitude,
              lng: hospital.longitude,
            }}
            onClick={() => setSelectedHospital(hospital)}
            title={hospital.name}
          >
            <div
              style={{
                width: "16px",
                height: "16px",
                borderRadius: "50%",
                backgroundColor: color,
                border: "2px solid white",
                cursor: "pointer",
              }}
            />
          </AdvancedMarker>
        );
      })}

      {/* Animated ambulance markers */}
      {Array.from(ambulanceStates.values()).map((ambulanceState) => (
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
              <strong className="text-gray-200">Emergency Services:</strong>{" "}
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
    </>
  );
}

/**
 * SimulationViewer is the main container for simulation playback
 * Combines the map, playback controls, metrics dashboard, and animated ambulances
 */
export function SimulationViewer({
  results,
  hospitals,
  ambulances,
  onClose,
}: SimulationViewerProps) {
  const [selectedHospital, setSelectedHospital] = useState<Hospital | null>(
    null,
  );
  const apiKey = import.meta.env.VITE_GOOGLE_MAPS_API_KEY;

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

  if (!apiKey) {
    return (
      <div className="p-8 text-center bg-yellow-50 border border-yellow-400 rounded-lg m-8">
        <p className="my-2 text-yellow-800">
          Error: Google Maps API key not configured.
        </p>
        <p className="my-2 text-yellow-800">
          Please add VITE_GOOGLE_MAPS_API_KEY to your .env.local file.
        </p>
      </div>
    );
  }

  return (
    <APIProvider apiKey={apiKey}>
      <div
        className="relative w-full h-screen flex flex-col bg-gray-900"
        data-testid="simulation-viewer"
      >
        {onClose && (
          <button
            className="absolute top-4 right-4 z-[1000] w-10 h-10 rounded-full border-none bg-gray-800/90 text-white text-2xl cursor-pointer flex items-center justify-center transition-all duration-200 ease-in-out shadow-lg hover:bg-gray-700 hover:scale-110 md:w-9 md:h-9 md:text-xl md:top-3 md:right-3 border border-gray-600"
            onClick={onClose}
            title="Close simulation"
            data-testid="close-simulation-button"
          >
            ✕
          </button>
        )}

        <div
          className="bg-gradient-to-r from-gray-800 to-gray-900 text-white px-8 py-6 shadow-lg border-b border-gray-700 md:px-4 md:py-4"
          data-testid="simulation-header"
        >
          <h2 className="m-0 mb-2 text-[1.75rem] md:text-2xl">
            Simulation Playback
          </h2>
          <p
            className="m-0 text-[0.95rem] opacity-90 md:text-sm"
            data-testid="simulation-summary"
          >
            {results.summary.total_requests} requests |{" "}
            {results.summary.completed} completed
          </p>
        </div>

        <div className="flex-1 overflow-hidden">
          <ResizablePanel
            defaultRightWidth={400}
            minRightWidth={300}
            maxRightWidth={800}
            storageKey="simulation-viewer"
          >
            <div className="overflow-hidden bg-gray-950 h-full">
              <Map
                defaultCenter={MONTANA_CENTER}
                defaultZoom={DEFAULT_ZOOM}
                disableDefaultUI={false}
                zoomControl={true}
                streetViewControl={false}
                mapTypeControl={false}
                fullscreenControl={true}
                style={{ width: "100%", height: "100%" }}
              >
                <DarkMapContent
                  hospitals={hospitals}
                  selectedHospital={selectedHospital}
                  setSelectedHospital={setSelectedHospital}
                  ambulanceStates={ambulanceStates}
                />
              </Map>
            </div>

            <div className="flex flex-col h-full overflow-hidden">
              <div className="flex-1 overflow-y-auto p-6 md:p-3 bg-gray-800 [&::-webkit-scrollbar]:w-2 [&::-webkit-scrollbar-track]:bg-gray-800 [&::-webkit-scrollbar-track]:rounded [&::-webkit-scrollbar-thumb]:bg-gray-600 [&::-webkit-scrollbar-thumb]:rounded [&::-webkit-scrollbar-thumb:hover]:bg-gray-500">
                <div className="flex flex-col gap-6">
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

                  <MetricsDashboard
                    metrics={metrics}
                    currentTime={currentTime}
                  />

                  <EventsPanel events={events} currentTime={currentTime} />
                </div>
              </div>
            </div>
          </ResizablePanel>
        </div>
      </div>
    </APIProvider>
  );
}

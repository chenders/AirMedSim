/**
 * Main map component displaying Montana hospital network
 */

import {
  Map as GoogleMap,
  AdvancedMarker,
  InfoWindow,
  useMap,
} from "@vis.gl/react-google-maps";
import { useState, useEffect } from "react";
import type { Hospital } from "../types";

interface MapProps {
  hospitals: Hospital[];
  center?: { lat: number; lng: number };
  zoom?: number;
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
 * Component to apply dark theme to Google Maps
 * Must be rendered as a child of GoogleMap to access map instance via useMap()
 */
function DarkMapApplier() {
  const map = useMap();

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

  return null; // This component doesn't render anything, just applies styles
}

export function Map({
  hospitals,
  center = MONTANA_CENTER,
  zoom = DEFAULT_ZOOM,
}: MapProps) {
  const [selectedHospital, setSelectedHospital] = useState<Hospital | null>(
    null,
  );

  return (
    <>
      <GoogleMap
        defaultCenter={center}
        defaultZoom={zoom}
        disableDefaultUI={false}
        zoomControl={true}
        streetViewControl={false}
        mapTypeControl={false}
        fullscreenControl={true}
        style={{ width: "100%", height: "100%" }}
      >
        <DarkMapApplier />

        {hospitals.map((hospital) => {
          const color = getHospitalColor(hospital);
          return (
            <AdvancedMarker
              key={hospital.id}
              position={{ lat: hospital.latitude, lng: hospital.longitude }}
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
      </GoogleMap>
    </>
  );
}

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

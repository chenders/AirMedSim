/**
 * Main map component displaying Montana hospital network
 */

import {
  Map as GoogleMap,
  AdvancedMarker,
  InfoWindow,
  useMap,
} from "@vis.gl/react-google-maps";
import { useState } from "react";
import type { Hospital } from "../types";

interface MapProps {
  hospitals: Hospital[];
  center?: { lat: number; lng: number };
  zoom?: number;
}

const MONTANA_CENTER = { lat: 46.8797, lng: -110.3626 };
const DEFAULT_ZOOM = 7;

export function Map({
  hospitals,
  center = MONTANA_CENTER,
  zoom = DEFAULT_ZOOM,
}: MapProps) {
  const [selectedHospital, setSelectedHospital] = useState<Hospital | null>(
    null,
  );
  const _map = useMap(); // Reserved for future map manipulation

  return (
    <>
      <GoogleMap
        defaultCenter={center}
        defaultZoom={zoom}
        mapId="montana-hospital-map"
        disableDefaultUI={false}
        zoomControl={true}
        streetViewControl={false}
        mapTypeControl={false}
        fullscreenControl={true}
        style={{ width: "100%", height: "100%" }}
      >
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
            <div className="hospital-info">
              <h3>{selectedHospital.name}</h3>
              <p>
                <strong>City:</strong> {selectedHospital.city || "Unknown"}
              </p>
              <p>
                <strong>Type:</strong> {selectedHospital.type}
              </p>
              <p>
                <strong>Beds:</strong> {selectedHospital.total_beds}
              </p>
              <p>
                <strong>Emergency Services:</strong>{" "}
                {selectedHospital.has_emergency ? "Yes" : "No"}
              </p>
              {selectedHospital.rating && (
                <p>
                  <strong>Rating:</strong> {selectedHospital.rating} / 5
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

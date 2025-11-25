/**
 * Main map component displaying Montana hospital network
 */

import { GoogleMap, MarkerF, InfoWindow } from "@react-google-maps/api";
import { useState } from "react";
import type { Hospital } from "../types";
import { darkMapStyles } from "../constants/mapStyles";

interface MapProps {
  hospitals: Hospital[];
  center?: { lat: number; lng: number };
  zoom?: number;
}

const MONTANA_CENTER = { lat: 46.8797, lng: -110.3626 };
const DEFAULT_ZOOM = 7;

const mapOptions: google.maps.MapOptions = {
  disableDefaultUI: false,
  zoomControl: true,
  streetViewControl: false,
  mapTypeControl: false,
  fullscreenControl: true,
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

export function Map({
  hospitals,
  center = MONTANA_CENTER,
  zoom = DEFAULT_ZOOM,
}: MapProps) {
  const [selectedHospital, setSelectedHospital] = useState<Hospital | null>(
    null,
  );

  console.log(`Rendering ${hospitals.length} hospital markers`);

  return (
    <GoogleMap
      mapContainerStyle={containerStyle}
      center={center}
      zoom={zoom}
      options={mapOptions}
    >
      {hospitals.map((hospital) => {
        const color = getHospitalColor(hospital);
        const icon = createMarkerIcon(color);

        console.log(
          `Creating marker for ${hospital.name} at (${hospital.latitude}, ${hospital.longitude})`,
        );

        return (
          <MarkerF
            key={hospital.id}
            position={{ lat: hospital.latitude, lng: hospital.longitude }}
            onClick={() => setSelectedHospital(hospital)}
            title={hospital.name}
            icon={icon}
          />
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
  );
}

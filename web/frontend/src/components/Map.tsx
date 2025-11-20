/**
 * Main map component displaying Montana hospital network
 */

import { APIProvider, Map as GoogleMap, AdvancedMarker, InfoWindow, Pin } from '@vis.gl/react-google-maps';
import { useState } from 'react';
import { Hospital } from '../types';

interface MapProps {
  hospitals: Hospital[];
  center?: { lat: number; lng: number };
  zoom?: number;
}

const MONTANA_CENTER = { lat: 46.8797, lng: -110.3626 };
const DEFAULT_ZOOM = 7;

export function Map({ hospitals, center = MONTANA_CENTER, zoom = DEFAULT_ZOOM }: MapProps) {
  const [selectedHospital, setSelectedHospital] = useState<Hospital | null>(null);
  const apiKey = import.meta.env.VITE_GOOGLE_MAPS_API_KEY;

  if (!apiKey) {
    return (
      <div className="map-error">
        <p>Error: Google Maps API key not configured.</p>
        <p>Please add VITE_GOOGLE_MAPS_API_KEY to your .env.local file.</p>
      </div>
    );
  }

  return (
    <APIProvider apiKey={apiKey}>
      <GoogleMap
        mapId="airmedsim-map"
        defaultCenter={center}
        defaultZoom={zoom}
        gestureHandling="greedy"
        disableDefaultUI={false}
        style={{ width: '100%', height: '100%' }}
      >
        {hospitals.map((hospital) => (
          <AdvancedMarker
            key={hospital.id}
            position={{ lat: hospital.latitude, lng: hospital.longitude }}
            onClick={() => setSelectedHospital(hospital)}
          >
            <Pin
              background={getHospitalColor(hospital)}
              borderColor="#fff"
              glyphColor="#fff"
            />
          </AdvancedMarker>
        ))}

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
              <p><strong>City:</strong> {selectedHospital.city || 'Unknown'}</p>
              <p><strong>Type:</strong> {selectedHospital.type}</p>
              <p><strong>Beds:</strong> {selectedHospital.total_beds}</p>
              <p>
                <strong>Emergency Services:</strong>{' '}
                {selectedHospital.has_emergency ? 'Yes' : 'No'}
              </p>
              {selectedHospital.rating && (
                <p><strong>Rating:</strong> {selectedHospital.rating} / 5</p>
              )}
            </div>
          </InfoWindow>
        )}
      </GoogleMap>
    </APIProvider>
  );
}

/**
 * Determine marker color based on hospital type
 */
function getHospitalColor(hospital: Hospital): string {
  if (hospital.type === 'Acute Care Hospitals') {
    return '#ef4444'; // Red for major hospitals
  } else if (hospital.type === 'Critical Access Hospitals') {
    return '#3b82f6'; // Blue for rural hospitals
  } else if (hospital.type.includes('Veterans')) {
    return '#10b981'; // Green for VA
  } else {
    return '#8b5cf6'; // Purple for other
  }
}

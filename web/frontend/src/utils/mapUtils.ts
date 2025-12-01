/**
 * Map-related utility functions for Google Maps integration
 */

/**
 * Create a custom circular marker icon for Google Maps
 * @param color - The fill color for the marker circle
 * @returns A google.maps.Icon object for use with MarkerF
 */
export function createMarkerIcon(color: string): google.maps.Icon {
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

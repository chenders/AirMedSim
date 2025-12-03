/**
 * Hospital-related type definitions
 */

export interface Hospital {
  id: string;
  name: string;
  latitude: number;
  longitude: number;
  city?: string;
  type: string;
  total_beds: number;
  has_emergency: boolean;
  rating?: number | null;
}

/**
 * React hooks for Rural Healthcare data
 */

import { useState, useEffect, useCallback } from "react";
import type { Polygon, LineString } from "geojson";
import { apiClient } from "../services/api";

// Types for rural healthcare data
export interface RuralHospital {
  cms_id: string;
  name: string;
  address: string | null;
  city: string;
  state: string;
  zip_code: string | null;
  county: string | null;
  phone: string | null;
  type: string;
  ownership: string | null;
  has_emergency: boolean;
  rating: number | null;
  total_beds: number;
  trauma_level: string | null;
  latitude: number;
  longitude: number;
}

export interface IHSFacility {
  cms_id: string;
  name: string;
  city: string;
  state: string;
  type: string;
  has_emergency: boolean;
  total_beds: number;
  latitude: number;
  longitude: number;
}

export interface CoverageGap {
  latitude: number;
  longitude: number;
  nearest_hospital_id: string;
  nearest_hospital_name: string;
  distance_to_nearest_miles: number;
}

export interface TypeDistribution {
  type: string;
  count: number;
  total_beds: number;
  avg_beds: number;
}

export interface OwnershipDistribution {
  ownership: string;
  count: number;
  total_beds: number;
  avg_beds: number;
}

export interface StateSummary {
  state: string;
  total_hospitals: number;
  total_beds: number;
  cah_count: number;
  ihs_count: number;
  with_emergency: number;
  avg_beds: number;
}

export interface CoverageStats {
  total_hospitals: number;
  coverage_radius_miles: number;
  hospitals_by_trauma_level: {
    I: number;
    II: number;
    III: number;
  };
  with_emergency: number;
  avg_beds: number;
}

export interface NearbyHospital {
  cms_id: string;
  name: string;
  city: string;
  state: string;
  type: string;
  has_emergency: boolean;
  total_beds: number;
  latitude: number;
  longitude: number;
  distance_miles: number;
}

// Generic hook result type
interface UseDataResult<T> {
  data: T | null;
  isLoading: boolean;
  error: Error | null;
  refetch: () => void;
}

/**
 * Hook for fetching rural hospitals with optional filters
 */
export function useRuralHospitals(params?: {
  type?: string;
  state?: string;
  has_emergency?: boolean;
}): UseDataResult<{ total: number; hospitals: RuralHospital[] }> {
  const [data, setData] = useState<{
    total: number;
    hospitals: RuralHospital[];
  } | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<Error | null>(null);

  const fetchData = useCallback(async () => {
    try {
      setIsLoading(true);
      const result = await apiClient.getRuralHospitals(params);
      setData(result);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err : new Error("Unknown error"));
    } finally {
      setIsLoading(false);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [params?.type, params?.state, params?.has_emergency]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  return { data, isLoading, error, refetch: fetchData };
}

/**
 * Hook for IHS facilities data
 */
export function useIHSFacilities(): UseDataResult<{
  total_hospitals: number;
  total_health_centers: number;
  hospitals: IHSFacility[];
  health_centers: IHSFacility[];
}> {
  const [data, setData] = useState<{
    total_hospitals: number;
    total_health_centers: number;
    hospitals: IHSFacility[];
    health_centers: IHSFacility[];
  } | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<Error | null>(null);

  const fetchData = useCallback(async () => {
    try {
      setIsLoading(true);
      const result = await apiClient.getIHSFacilities();
      setData(result);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err : new Error("Unknown error"));
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  return { data, isLoading, error, refetch: fetchData };
}

// Type for hospitals that are not IHS or Critical Access (rural)
export interface OtherHospital {
  cms_id: string;
  name: string;
  address: string | null;
  city: string;
  state: string;
  zip_code: string | null;
  county: string | null;
  phone: string | null;
  type: string;
  ownership: string | null;
  has_emergency: boolean;
  rating: number | null;
  total_beds: number;
  trauma_level: string | null;
  latitude: number;
  longitude: number;
}

/**
 * Hook for "other" hospitals (not IHS, not Critical Access/rural)
 * Returns acute care, VA, psychiatric, children's hospitals, etc.
 */
export function useOtherHospitals(params?: {
  state?: string;
  has_emergency?: boolean;
}): UseDataResult<{ total: number; hospitals: OtherHospital[] }> {
  const [data, setData] = useState<{
    total: number;
    hospitals: OtherHospital[];
  } | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<Error | null>(null);

  const fetchData = useCallback(async () => {
    try {
      setIsLoading(true);
      const result = await apiClient.getOtherHospitals(params);
      setData(result);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err : new Error("Unknown error"));
    } finally {
      setIsLoading(false);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [params?.state, params?.has_emergency]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  return { data, isLoading, error, refetch: fetchData };
}

/**
 * Hook for coverage gaps analysis
 */
export function useCoverageGaps(
  state: string,
  radiusMiles: number = 50,
  gridSizeMiles: number = 20,
): UseDataResult<{
  state: string;
  coverage_radius_miles: number;
  grid_size_miles: number;
  total_gaps: number;
  avg_distance_to_nearest_miles: number;
  max_distance_to_nearest_miles: number;
  gaps: CoverageGap[];
}> {
  const [data, setData] = useState<{
    state: string;
    coverage_radius_miles: number;
    grid_size_miles: number;
    total_gaps: number;
    avg_distance_to_nearest_miles: number;
    max_distance_to_nearest_miles: number;
    gaps: CoverageGap[];
  } | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<Error | null>(null);

  const fetchData = useCallback(async () => {
    if (!state) {
      setData(null);
      setIsLoading(false);
      return;
    }
    try {
      setIsLoading(true);
      const result = await apiClient.getCoverageGaps({
        state,
        radius_miles: radiusMiles,
        grid_size_miles: gridSizeMiles,
      });
      setData(result);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err : new Error("Unknown error"));
    } finally {
      setIsLoading(false);
    }
  }, [state, radiusMiles, gridSizeMiles]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  return { data, isLoading, error, refetch: fetchData };
}

/**
 * Hook for coverage statistics
 */
export function useCoverageStats(
  state?: string,
): UseDataResult<CoverageStats> {
  const [data, setData] = useState<CoverageStats | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<Error | null>(null);

  const fetchData = useCallback(async () => {
    try {
      setIsLoading(true);
      const result = await apiClient.getCoverageStats(state);
      setData(result);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err : new Error("Unknown error"));
    } finally {
      setIsLoading(false);
    }
  }, [state]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  return { data, isLoading, error, refetch: fetchData };
}

/**
 * Hook for hospital type distribution
 */
export function useHospitalTypeDistribution(state?: string): UseDataResult<{
  state: string;
  distribution: TypeDistribution[];
}> {
  const [data, setData] = useState<{
    state: string;
    distribution: TypeDistribution[];
  } | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<Error | null>(null);

  const fetchData = useCallback(async () => {
    try {
      setIsLoading(true);
      const result = await apiClient.getHospitalTypeDistribution(state);
      setData(result);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err : new Error("Unknown error"));
    } finally {
      setIsLoading(false);
    }
  }, [state]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  return { data, isLoading, error, refetch: fetchData };
}

/**
 * Hook for hospital ownership distribution
 */
export function useHospitalOwnershipDistribution(
  state?: string,
): UseDataResult<{
  state: string;
  distribution: OwnershipDistribution[];
}> {
  const [data, setData] = useState<{
    state: string;
    distribution: OwnershipDistribution[];
  } | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<Error | null>(null);

  const fetchData = useCallback(async () => {
    try {
      setIsLoading(true);
      const result = await apiClient.getHospitalOwnershipDistribution(state);
      setData(result);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err : new Error("Unknown error"));
    } finally {
      setIsLoading(false);
    }
  }, [state]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  return { data, isLoading, error, refetch: fetchData };
}

/**
 * Hook for state-by-state summary
 */
export function useStateSummary(): UseDataResult<{
  states: StateSummary[];
}> {
  const [data, setData] = useState<{ states: StateSummary[] } | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<Error | null>(null);

  const fetchData = useCallback(async () => {
    try {
      setIsLoading(true);
      const result = await apiClient.getStateSummary();
      setData(result);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err : new Error("Unknown error"));
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  return { data, isLoading, error, refetch: fetchData };
}

/**
 * Hook for nearby hospitals
 */
export function useNearbyHospitals(
  lat: number,
  lon: number,
  radiusMiles: number = 50,
  type?: string,
): UseDataResult<{
  center: { latitude: number; longitude: number };
  radius_miles: number;
  total: number;
  hospitals: NearbyHospital[];
}> {
  const [data, setData] = useState<{
    center: { latitude: number; longitude: number };
    radius_miles: number;
    total: number;
    hospitals: NearbyHospital[];
  } | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<Error | null>(null);

  const fetchData = useCallback(async () => {
    if (!lat || !lon) {
      setData(null);
      setIsLoading(false);
      return;
    }
    try {
      setIsLoading(true);
      const result = await apiClient.getNearbyHospitals({
        lat,
        lon,
        radius_miles: radiusMiles,
        type,
      });
      setData(result);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err : new Error("Unknown error"));
    } finally {
      setIsLoading(false);
    }
  }, [lat, lon, radiusMiles, type]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  return { data, isLoading, error, refetch: fetchData };
}

// =====================================================================
// Air Ambulance Integration Hooks
// =====================================================================

export interface AirAmbulanceBase {
  latitude: number;
  longitude: number;
  city: string | null;
  state: string | null;
  aircraft: string[];
  operators: string[];
  total_aircraft: number;
}

export interface AirAmbulanceAircraft {
  n_number: string;
  aircraft_type: string | null;
  make: string | null;
  model: string | null;
  cruise_speed_kts: number | null;
  range_nm: number | null;
  city: string | null;
  state: string | null;
  operator: string | null;
  hospitals_served: string | null;
  camts_accredited: boolean;
  base_lat: number | null;
  base_lon: number | null;
  flight_count: number;
}

export interface AirCoverageGap {
  latitude: number;
  longitude: number;
  nearest_hospital_id: string;
  nearest_hospital_name: string;
  distance_to_nearest_miles: number;
  air_reachable: boolean;
  nearest_air_base: {
    n_number: string;
    operator: string;
    distance_nm: number;
    response_time_min: number;
  } | null;
  air_response_time_min: number | null;
}

/**
 * Hook for air ambulance bases data
 */
export function useAirAmbulanceBases(params?: {
  state?: string;
  operator?: string;
}): UseDataResult<{
  total_aircraft: number;
  aircraft_with_coordinates: number;
  total_bases: number;
  avg_range_nm: number;
  avg_cruise_speed_kts: number;
  bases: AirAmbulanceBase[];
  aircraft: AirAmbulanceAircraft[];
}> {
  const [data, setData] = useState<{
    total_aircraft: number;
    aircraft_with_coordinates: number;
    total_bases: number;
    avg_range_nm: number;
    avg_cruise_speed_kts: number;
    bases: AirAmbulanceBase[];
    aircraft: AirAmbulanceAircraft[];
  } | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<Error | null>(null);

  const fetchData = useCallback(async () => {
    try {
      setIsLoading(true);
      const result = await apiClient.getAirAmbulanceBases(params);
      setData(result);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err : new Error("Unknown error"));
    } finally {
      setIsLoading(false);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [params?.state, params?.operator]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  return { data, isLoading, error, refetch: fetchData };
}

/**
 * Hook for air coverage analysis
 */
export function useAirCoverageAnalysis(
  state: string,
  maxResponseMinutes: number = 60,
): UseDataResult<{
  state: string;
  max_response_minutes: number;
  total_coverage_gaps: number;
  gaps_reachable_by_air: number;
  gaps_unreachable: number;
  coverage_improvement_pct: number;
  air_bases_in_range: number;
  gaps: AirCoverageGap[];
  air_bases: Array<{
    n_number: string;
    cruise_speed_kts: number;
    range_nm: number | null;
    operator: string;
    latitude: number;
    longitude: number;
  }>;
}> {
  const [data, setData] = useState<{
    state: string;
    max_response_minutes: number;
    total_coverage_gaps: number;
    gaps_reachable_by_air: number;
    gaps_unreachable: number;
    coverage_improvement_pct: number;
    air_bases_in_range: number;
    gaps: AirCoverageGap[];
    air_bases: Array<{
      n_number: string;
      cruise_speed_kts: number;
      range_nm: number | null;
      operator: string;
      latitude: number;
      longitude: number;
    }>;
  } | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<Error | null>(null);

  const fetchData = useCallback(async () => {
    if (!state) {
      setData(null);
      setIsLoading(false);
      return;
    }
    try {
      setIsLoading(true);
      const result = await apiClient.getAirCoverageAnalysis({
        state,
        max_response_minutes: maxResponseMinutes,
      });
      setData(result);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err : new Error("Unknown error"));
    } finally {
      setIsLoading(false);
    }
  }, [state, maxResponseMinutes]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  return { data, isLoading, error, refetch: fetchData };
}

/**
 * Hook for air ambulance fleet summary
 */
export function useAirAmbulanceFleetSummary(): UseDataResult<{
  summary: {
    total_aircraft: number;
    with_flight_data?: number;
    with_fr24_data?: number;
    unique_operators?: number;
    unique_states?: number;
    coverage_pct?: number;
    total_flights?: number;
  };
  by_operator?: Array<{
    operator: string;
    aircraft_count: number;
    with_data: number;
    coverage_pct: number;
    flights: number;
  }>;
  by_state?: Array<{
    state: string;
    aircraft_count: number;
    with_data: number;
    coverage_pct: number;
    flights: number;
  }>;
}> {
  const [data, setData] = useState<{
    summary: {
      total_aircraft: number;
      with_flight_data?: number;
      with_fr24_data?: number;
      unique_operators?: number;
      unique_states?: number;
      coverage_pct?: number;
      total_flights?: number;
    };
    by_operator?: Array<{
      operator: string;
      aircraft_count: number;
      with_data: number;
      coverage_pct: number;
      flights: number;
    }>;
    by_state?: Array<{
      state: string;
      aircraft_count: number;
      with_data: number;
      coverage_pct: number;
      flights: number;
    }>;
  } | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<Error | null>(null);

  const fetchData = useCallback(async () => {
    try {
      setIsLoading(true);
      const result = await apiClient.getAirAmbulanceFleetSummary();
      setData(result);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err : new Error("Unknown error"));
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  return { data, isLoading, error, refetch: fetchData };
}

// Types for actual coverage data
export interface CoveragePolygon {
  operator: string;
  position_count: number;
  polygon: Polygon;
}

export interface CoverageLocation {
  latitude: number;
  longitude: number;
  flight_count: number;
  is_origin: boolean;
  is_destination: boolean;
  location_type: "origin" | "destination" | "both";
}

export interface FlightRoute {
  flight_id: number;
  n_number: string;
  departure_time: string | null;
  route: LineString;
}

export interface ActualCoverageData {
  coverage_polygons: CoveragePolygon[];
  locations_by_operator: Record<string, CoverageLocation[]>;
  operator_summaries: Array<{
    operator: string;
    total_flights: number;
    aircraft_count: number;
    has_polygon: boolean;
    location_count: number;
  }>;
  flight_routes: FlightRoute[];
  total_operators_with_coverage: number;
  total_routes: number;
  data_source: string;
}

/**
 * Hook for actual coverage data based on real flight positions
 * Returns coverage polygons, origin/destination points, and flight routes
 */
export function useAirAmbulanceActualCoverage(params?: {
  operator?: string;
  state?: string;
}): UseDataResult<ActualCoverageData> {
  const [data, setData] = useState<ActualCoverageData | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<Error | null>(null);

  const fetchData = useCallback(async () => {
    try {
      setIsLoading(true);
      const result = await apiClient.getAirAmbulanceActualCoverage(params);
      setData(result);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err : new Error("Unknown error"));
    } finally {
      setIsLoading(false);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [params?.operator, params?.state]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  return { data, isLoading, error, refetch: fetchData };
}

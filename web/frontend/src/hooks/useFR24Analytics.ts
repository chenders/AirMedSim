/**
 * React hooks for FR24 analytics data
 */

import { useState, useEffect } from "react";
import { apiClient } from "../services/api";

// Types for the API responses
export interface FleetSummary {
  total_aircraft: number;
  with_fr24_data: number;
  coverage_pct: number;
  total_flights: number;
  total_discoveries: number;
  total_positions: number;
  pending_downloads: number;
}

export interface OperatorCoverage {
  operator: string;
  aircraft_count: number;
  with_data: number;
  coverage_pct: number;
  flights: number;
}

export interface StateCoverage {
  state: string;
  aircraft_count: number;
  with_data: number;
  coverage_pct: number;
  flights: number;
}

export interface DistributionBucket {
  bucket: string;
  count: number;
}

export interface DurationStats {
  mean: number;
  median: number;
  std_dev: number;
  p10: number;
  p25: number;
  p75: number;
  p90: number;
  min: number;
  max: number;
  count: number;
  distribution: DistributionBucket[];
}

export interface SpeedStats {
  mean: number;
  median: number;
  p10: number;
  p90: number;
  max: number;
  count: number;
  distribution: DistributionBucket[];
}

export interface AltitudeStats {
  mean: number;
  median: number;
  p10: number;
  p90: number;
  max: number;
  count: number;
  distribution: DistributionBucket[];
}

export interface HourlyDistribution {
  hour: number;
  flights: number;
  percentage: number;
}

export interface DailyDistribution {
  day: number;
  day_name: string;
  flights: number;
  percentage: number;
}

export interface FlightPatterns {
  duration: DurationStats;
  speed: SpeedStats;
  altitude: AltitudeStats;
  hourly_distribution: HourlyDistribution[];
  daily_distribution: DailyDistribution[];
}

export interface MonthlyVolume {
  month: string;
  flights: number;
  tracks: number;
}

export interface ActiveAircraft {
  n_number: string;
  operator: string;
  flights: number;
  positions: number;
}

export interface CalibrationParams {
  flight_duration: {
    distribution: string;
    mean_minutes: number;
    median_minutes: number;
    std_dev_minutes: number;
    min_minutes: number;
    max_minutes: number;
  };
  flight_speed: {
    cruise_speed_kts: number;
    min_speed_kts: number;
    max_speed_kts: number;
    takeoff_landing_speed_kts: number;
  };
  altitude: {
    cruise_altitude_ft: number;
    min_altitude_ft: number;
    max_altitude_ft: number;
    climb_rate_fpm: number;
    descent_rate_fpm: number;
  };
  operations: {
    peak_hours_utc: number[];
    off_peak_multiplier: number;
    weekend_multiplier: number;
  };
  utilization: {
    avg_flights_per_day: number;
    max_flights_per_day: number;
    sample_size: number;
    aircraft_count: number;
    date_range_days: number;
  };
}

// Generic hook result type
interface UseDataResult<T> {
  data: T | null;
  isLoading: boolean;
  error: Error | null;
}

// Hook for fleet summary
export function useFleetSummary(): UseDataResult<FleetSummary> {
  const [data, setData] = useState<FleetSummary | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<Error | null>(null);

  useEffect(() => {
    async function fetchData() {
      try {
        setIsLoading(true);
        const result = await apiClient.getFR24FleetSummary();
        setData(result);
        setError(null);
      } catch (err) {
        setError(err instanceof Error ? err : new Error("Unknown error"));
      } finally {
        setIsLoading(false);
      }
    }
    fetchData();
  }, []);

  return { data, isLoading, error };
}

// Hook for coverage by operator
export function useCoverageByOperator(): UseDataResult<OperatorCoverage[]> {
  const [data, setData] = useState<OperatorCoverage[] | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<Error | null>(null);

  useEffect(() => {
    async function fetchData() {
      try {
        setIsLoading(true);
        const result = await apiClient.getFR24CoverageByOperator();
        setData(result);
        setError(null);
      } catch (err) {
        setError(err instanceof Error ? err : new Error("Unknown error"));
      } finally {
        setIsLoading(false);
      }
    }
    fetchData();
  }, []);

  return { data, isLoading, error };
}

// Hook for coverage by state
export function useCoverageByState(): UseDataResult<StateCoverage[]> {
  const [data, setData] = useState<StateCoverage[] | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<Error | null>(null);

  useEffect(() => {
    async function fetchData() {
      try {
        setIsLoading(true);
        const result = await apiClient.getFR24CoverageByState();
        setData(result);
        setError(null);
      } catch (err) {
        setError(err instanceof Error ? err : new Error("Unknown error"));
      } finally {
        setIsLoading(false);
      }
    }
    fetchData();
  }, []);

  return { data, isLoading, error };
}

// Hook for flight patterns
export function useFlightPatterns(): UseDataResult<FlightPatterns> {
  const [data, setData] = useState<FlightPatterns | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<Error | null>(null);

  useEffect(() => {
    async function fetchData() {
      try {
        setIsLoading(true);
        const result = await apiClient.getFR24FlightPatterns();
        setData(result);
        setError(null);
      } catch (err) {
        setError(err instanceof Error ? err : new Error("Unknown error"));
      } finally {
        setIsLoading(false);
      }
    }
    fetchData();
  }, []);

  return { data, isLoading, error };
}

// Hook for calibration params
export function useCalibrationParams(): UseDataResult<CalibrationParams> {
  const [data, setData] = useState<CalibrationParams | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<Error | null>(null);

  useEffect(() => {
    async function fetchData() {
      try {
        setIsLoading(true);
        const result = await apiClient.getFR24CalibrationParams();
        setData(result);
        setError(null);
      } catch (err) {
        setError(err instanceof Error ? err : new Error("Unknown error"));
      } finally {
        setIsLoading(false);
      }
    }
    fetchData();
  }, []);

  return { data, isLoading, error };
}

// Hook for monthly volume
export function useMonthlyVolume(): UseDataResult<MonthlyVolume[]> {
  const [data, setData] = useState<MonthlyVolume[] | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<Error | null>(null);

  useEffect(() => {
    async function fetchData() {
      try {
        setIsLoading(true);
        const result = await apiClient.getFR24MonthlyVolume();
        setData(result);
        setError(null);
      } catch (err) {
        setError(err instanceof Error ? err : new Error("Unknown error"));
      } finally {
        setIsLoading(false);
      }
    }
    fetchData();
  }, []);

  return { data, isLoading, error };
}

// Hook for active aircraft
export function useActiveAircraft(
  limit: number = 10,
): UseDataResult<ActiveAircraft[]> {
  const [data, setData] = useState<ActiveAircraft[] | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<Error | null>(null);

  useEffect(() => {
    async function fetchData() {
      try {
        setIsLoading(true);
        const result = await apiClient.getFR24ActiveAircraft(limit);
        setData(result);
        setError(null);
      } catch (err) {
        setError(err instanceof Error ? err : new Error("Unknown error"));
      } finally {
        setIsLoading(false);
      }
    }
    fetchData();
  }, [limit]);

  return { data, isLoading, error };
}

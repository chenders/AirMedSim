/**
 * Air Ambulance Tab - FR24 air ambulance fleet and coverage visualization
 */

import { useState, useCallback, useEffect, useRef, useMemo } from "react";
import { GoogleMap, MarkerF, CircleF, InfoWindow, Autocomplete, PolygonF, PolylineF } from "@react-google-maps/api";
import {
  useAirAmbulanceBases,
  useAirAmbulanceFleetSummary,
  useAirAmbulanceActualCoverage,
  useIHSFacilities,
  useRuralHospitals,
  useOtherHospitals,
  type AirAmbulanceBase,
  type AirAmbulanceAircraft,
  type IHSFacility,
  type RuralHospital,
  type OtherHospital,
} from "../../hooks/useRuralHealthcare";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Cell,
} from "recharts";

const mapContainerStyle = {
  width: "100%",
  height: "100%",
};

// Center on continental US
const defaultCenter = { lat: 39.8283, lng: -98.5795 };
const defaultZoom = 4;

// Color palette for different operators - colorblind-friendly with good contrast
const OPERATOR_COLORS = [
  "#06b6d4", // cyan (Air Evac Lifeteam)
  "#f59e0b", // amber
  "#10b981", // emerald
  "#8b5cf6", // violet
  "#ef4444", // red
  "#ec4899", // pink
  "#3b82f6", // blue
  "#84cc16", // lime
  "#f97316", // orange
  "#14b8a6", // teal
  "#a855f7", // purple
  "#eab308", // yellow
];

// Get a consistent color for an operator based on their name
function getOperatorColor(operator: string, operatorIndex: Map<string, number>): string {
  if (!operator) return OPERATOR_COLORS[0];
  let idx = operatorIndex.get(operator);
  if (idx === undefined) {
    idx = operatorIndex.size % OPERATOR_COLORS.length;
    operatorIndex.set(operator, idx);
  }
  return OPERATOR_COLORS[idx];
}

const mapOptions: google.maps.MapOptions = {
  disableDefaultUI: true,
  zoomControl: true,
  mapTypeControl: false,
  scaleControl: true,
  streetViewControl: false,
  rotateControl: false,
  fullscreenControl: false,
  styles: [
    {
      elementType: "geometry",
      stylers: [{ color: "#1d2c4d" }],
    },
    {
      elementType: "labels.text.fill",
      stylers: [{ color: "#8ec3b9" }],
    },
    {
      elementType: "labels.text.stroke",
      stylers: [{ color: "#1a3646" }],
    },
    {
      featureType: "administrative.country",
      elementType: "geometry.stroke",
      stylers: [{ color: "#4b6878" }],
    },
    {
      featureType: "administrative.province",
      elementType: "geometry.stroke",
      stylers: [{ color: "#4b6878" }],
    },
    {
      featureType: "road",
      elementType: "geometry",
      stylers: [{ color: "#304a7d" }],
    },
    {
      featureType: "road",
      elementType: "geometry.stroke",
      stylers: [{ color: "#255763" }],
    },
    {
      featureType: "water",
      elementType: "geometry",
      stylers: [{ color: "#0e1626" }],
    },
  ],
};

function StatCard({
  label,
  value,
  subValue,
  color = "primary",
}: {
  label: string;
  value: string | number;
  subValue?: string;
  color?: "primary" | "cyan" | "green" | "amber";
}) {
  const colorClasses = {
    primary: "text-primary-400",
    cyan: "text-cyan-400",
    green: "text-green-400",
    amber: "text-amber-400",
  };
  return (
    <div className="bg-gray-800 rounded-lg px-3 py-2 border border-gray-700">
      <p className="text-[10px] text-gray-400 leading-tight">{label}</p>
      <p className={`text-lg font-bold ${colorClasses[color]}`}>
        {typeof value === "number" ? value.toLocaleString() : value}
      </p>
      {subValue && <p className="text-[10px] text-gray-500 leading-tight">{subValue}</p>}
    </div>
  );
}

// Overlay facility type filter options (IHS, Rural, and Other hospitals shown on top of air ambulance data)
type OverlayFacilityType = "ihs" | "rural" | "hospitals";
const ALL_OVERLAY_TYPES: OverlayFacilityType[] = ["ihs", "rural", "hospitals"];

// Coverage visualization mode
type CoverageMode = "theoretical" | "actual";

export function AirAmbulanceTab() {
  const [selectedState, setSelectedState] = useState<string>("");
  const [selectedOperator, setSelectedOperator] = useState<string>("");
  const [selectedBase, setSelectedBase] = useState<AirAmbulanceBase | null>(null);
  const [showCoverageCircles, setShowCoverageCircles] = useState(true);
  const [coverageMode, setCoverageMode] = useState<CoverageMode>("theoretical");
  // Overlay facility type filters (IHS and Rural hospitals) - all shown by default
  const [visibleFacilityTypes, setVisibleFacilityTypes] = useState<Set<OverlayFacilityType>>(
    new Set(ALL_OVERLAY_TYPES)
  );
  const [selectedIHSFacility, setSelectedIHSFacility] = useState<IHSFacility | null>(null);
  const [selectedRuralHospital, setSelectedRuralHospital] = useState<RuralHospital | null>(null);
  const [selectedOtherHospital, setSelectedOtherHospital] = useState<OtherHospital | null>(null);
  const [mapBounds, setMapBounds] = useState<google.maps.LatLngBounds | null>(null);
  const [isZoomedIn, setIsZoomedIn] = useState(false);
  const mapRef = useRef<google.maps.Map | null>(null);
  const autocompleteRef = useRef<google.maps.places.Autocomplete | null>(null);

  // Toggle an overlay facility type filter
  const toggleFacilityType = useCallback((type: OverlayFacilityType) => {
    setVisibleFacilityTypes((prev) => {
      const next = new Set(prev);
      if (next.has(type)) {
        next.delete(type);
      } else {
        next.add(type);
      }
      return next;
    });
  }, []);

  const { data: basesData, isLoading: loadingBases, error: basesError } = useAirAmbulanceBases({
    state: selectedState || undefined,
    operator: selectedOperator || undefined,
  });
  const { data: fleetSummary, isLoading: loadingSummary } = useAirAmbulanceFleetSummary();

  // Fetch IHS facilities when toggle is enabled
  const { data: ihsData } = useIHSFacilities();

  // Fetch rural hospitals (Critical Access and small rural) when toggle is enabled
  const { data: ruralData } = useRuralHospitals({ has_emergency: true });

  // Fetch other hospitals (acute care, VA, psychiatric, etc.) when toggle is enabled
  const { data: otherHospitalsData } = useOtherHospitals({ has_emergency: true });

  // Fetch actual coverage data (polygons, locations, routes) when in actual mode
  const { data: actualCoverage, isLoading: loadingActualCoverage } = useAirAmbulanceActualCoverage(
    coverageMode === "actual"
      ? { operator: selectedOperator || undefined, state: selectedState || undefined }
      : undefined
  );

  const isLoading = loadingBases || loadingSummary || (coverageMode === "actual" && loadingActualCoverage);

  // Build a consistent color index for operators based on fleet size (largest first)
  const operatorColorIndex = useMemo(() => {
    const index = new Map<string, number>();
    if (fleetSummary?.by_operator) {
      fleetSummary.by_operator.forEach((op, i) => {
        index.set(op.operator, i % OPERATOR_COLORS.length);
      });
    }
    return index;
  }, [fleetSummary?.by_operator]);

  // Store map reference when loaded and set initial view
  const onMapLoad = useCallback((map: google.maps.Map) => {
    mapRef.current = map;
    // Set initial center and zoom only once on load
    map.setCenter(defaultCenter);
    map.setZoom(defaultZoom);
  }, []);

  // Reset map and all filters to default state
  const handleReset = useCallback(() => {
    // Reset map view
    if (mapRef.current) {
      mapRef.current.setCenter(defaultCenter);
      mapRef.current.setZoom(defaultZoom);
    }
    // Reset all filters and selections
    setSelectedState("");
    setSelectedOperator("");
    setSelectedBase(null);
    setSelectedIHSFacility(null);
    setSelectedRuralHospital(null);
    setSelectedOtherHospital(null);
    // Reset toggles to defaults
    setShowCoverageCircles(true);
    setCoverageMode("theoretical");
    setVisibleFacilityTypes(new Set(ALL_OVERLAY_TYPES));
    // Reset zoom tracking
    setMapBounds(null);
    setIsZoomedIn(false);
    // Clear search input
    const searchInput = document.querySelector('[data-testid="location-search"]') as HTMLInputElement;
    if (searchInput) {
      searchInput.value = "";
    }
  }, []);

  // Track map bounds when user pans/zooms (debounced to prevent excessive updates)
  const boundsUpdateTimeout = useRef<ReturnType<typeof setTimeout> | null>(null);
  const onMapIdle = useCallback(() => {
    // Clear any pending update
    if (boundsUpdateTimeout.current) {
      clearTimeout(boundsUpdateTimeout.current);
    }
    // Debounce the bounds update
    boundsUpdateTimeout.current = setTimeout(() => {
      if (mapRef.current) {
        const bounds = mapRef.current.getBounds();
        const zoom = mapRef.current.getZoom();
        setMapBounds(bounds || null);
        // Consider "zoomed in" if zoom level is 7 or higher (regional view)
        setIsZoomedIn((zoom || 0) >= 7);
      }
    }, 300);
  }, []);

  // Helper: Calculate distance between two lat/lng points in nautical miles
  const getDistanceNm = useCallback((lat1: number, lng1: number, lat2: number, lng2: number): number => {
    const R = 3440.065; // Earth's radius in nautical miles
    const dLat = (lat2 - lat1) * Math.PI / 180;
    const dLng = (lng2 - lng1) * Math.PI / 180;
    const a = Math.sin(dLat / 2) * Math.sin(dLat / 2) +
      Math.cos(lat1 * Math.PI / 180) * Math.cos(lat2 * Math.PI / 180) *
      Math.sin(dLng / 2) * Math.sin(dLng / 2);
    const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
    return R * c;
  }, []);

  // Filter bases whose coverage circles overlap with the visible map area
  const visibleBases = useMemo(() => {
    if (!basesData?.bases || !mapBounds || !isZoomedIn) {
      return basesData?.bases || [];
    }

    // Get the center of the visible map
    const center = mapBounds.getCenter();
    const centerLat = center.lat();
    const centerLng = center.lng();

    // Get the bounds corner to calculate visible area radius (distance from center to corner)
    const ne = mapBounds.getNorthEast();
    const visibleRadiusNm = getDistanceNm(centerLat, centerLng, ne.lat(), ne.lng());

    // Coverage radius in nm (use average range)
    const coverageRadiusNm = basesData.avg_range_nm || 250;

    // A base is "visible" if its coverage circle overlaps the visible area
    // This happens when: distance(base, center) < coverageRadius + visibleRadius
    return basesData.bases.filter((base) => {
      // First check if base is directly in bounds (quick check)
      if (mapBounds.contains({ lat: base.latitude, lng: base.longitude })) {
        return true;
      }
      // Otherwise check if coverage circle overlaps visible area
      const distanceToCenter = getDistanceNm(base.latitude, base.longitude, centerLat, centerLng);
      return distanceToCenter < (coverageRadiusNm + visibleRadiusNm);
    });
  }, [basesData?.bases, basesData?.avg_range_nm, mapBounds, isZoomedIn, getDistanceNm]);

  // Filter aircraft to those at bases with coverage overlapping visible area
  const visibleAircraft = useMemo(() => {
    if (!basesData?.aircraft || !mapBounds || !isZoomedIn) {
      return basesData?.aircraft || [];
    }
    // Get the locations of visible bases
    const visibleLocations = new Set(
      visibleBases.map((b) => `${b.latitude.toFixed(4)},${b.longitude.toFixed(4)}`)
    );
    return basesData.aircraft.filter((aircraft) => {
      if (!aircraft.base_lat || !aircraft.base_lon) return false;
      const key = `${aircraft.base_lat.toFixed(4)},${aircraft.base_lon.toFixed(4)}`;
      return visibleLocations.has(key);
    });
  }, [basesData?.aircraft, mapBounds, isZoomedIn, visibleBases]);

  // Computed stats based on visible data when zoomed in
  const displayStats = useMemo(() => {
    // When not zoomed in, show all data
    if (!isZoomedIn) {
      return {
        totalAircraft: basesData?.total_aircraft || 0,
        withFlightData: basesData?.aircraft_with_coordinates || 0,
        totalBases: basesData?.total_bases || 0,
        avgRange: basesData?.avg_range_nm || 0,
        avgSpeed: basesData?.avg_cruise_speed_kts || 0,
        isFiltered: false,
      };
    }

    // When zoomed in, show filtered stats (even if 0)
    const totalAircraft = visibleAircraft.length;
    const withFlightData = visibleAircraft.filter((a) => a.base_lat && a.base_lon).length;
    const ranges = visibleAircraft.filter((a) => a.range_nm).map((a) => a.range_nm!);
    const speeds = visibleAircraft.filter((a) => a.cruise_speed_kts).map((a) => a.cruise_speed_kts!);
    const avgRange = ranges.length > 0 ? Math.round(ranges.reduce((a, b) => a + b, 0) / ranges.length) : 0;
    const avgSpeed = speeds.length > 0 ? Math.round(speeds.reduce((a, b) => a + b, 0) / speeds.length) : 0;

    return {
      totalAircraft,
      withFlightData,
      totalBases: visibleBases.length,
      avgRange,
      avgSpeed,
      isFiltered: true,
    };
  }, [isZoomedIn, visibleBases, visibleAircraft, basesData]);

  // Store autocomplete reference
  const onAutocompleteLoad = useCallback((autocomplete: google.maps.places.Autocomplete) => {
    autocompleteRef.current = autocomplete;
  }, []);

  // Handle place selection from autocomplete
  const onPlaceChanged = useCallback(() => {
    if (autocompleteRef.current && mapRef.current) {
      const place = autocompleteRef.current.getPlace();
      if (place.geometry?.location) {
        mapRef.current.setCenter(place.geometry.location);
        mapRef.current.setZoom(10);
      } else if (place.geometry?.viewport) {
        mapRef.current.fitBounds(place.geometry.viewport);
      }
    }
  }, []);

  // Auto-zoom to fit bases when filter changes
  useEffect(() => {
    // Skip if no map or no filter applied
    if (!mapRef.current) {
      return;
    }

    // If no filter applied, reset to default view
    if (!selectedState && !selectedOperator) {
      mapRef.current.setCenter(defaultCenter);
      mapRef.current.setZoom(defaultZoom);
      return;
    }

    // Wait for data to load with the new filter
    if (!basesData?.bases || basesData.bases.length === 0) {
      return;
    }

    // Small delay to ensure markers are rendered
    const timeoutId = setTimeout(() => {
      if (!mapRef.current) return;

      // Calculate bounds from all visible bases
      const bounds = new google.maps.LatLngBounds();
      basesData.bases.forEach((base) => {
        bounds.extend({ lat: base.latitude, lng: base.longitude });
      });

      // Fit map to bounds with some padding
      mapRef.current.fitBounds(bounds, { top: 50, right: 50, bottom: 50, left: 50 });

      // If only one base, zoom out a bit so it's not too close
      if (basesData.bases.length === 1) {
        google.maps.event.addListenerOnce(mapRef.current, "idle", () => {
          if (mapRef.current && mapRef.current.getZoom()! > 10) {
            mapRef.current.setZoom(10);
          }
        });
      }
    }, 150);

    return () => clearTimeout(timeoutId);
  }, [selectedState, selectedOperator, basesData?.bases]);

  // Get unfiltered data for the states dropdown (always shows all states)
  const { data: allBasesData } = useAirAmbulanceBases({});

  // Get state-filtered data for the operators dropdown (when a state is selected)
  const { data: stateFilteredData } = useAirAmbulanceBases({
    state: selectedState || undefined,
  });

  // States dropdown: Always show all states regardless of operator selection
  const uniqueStates = allBasesData?.aircraft
    ? [...new Set(allBasesData.aircraft.map((a) => a.state).filter(Boolean))]
    : [];

  // Operators dropdown: Filter by state if one is selected, otherwise show all
  const uniqueOperators = selectedState
    ? stateFilteredData?.aircraft
      ? [...new Set(stateFilteredData.aircraft.map((a) => a.operator).filter(Boolean))]
      : []
    : allBasesData?.aircraft
      ? [...new Set(allBasesData.aircraft.map((a) => a.operator).filter(Boolean))]
      : [];

  // Clear operator selection if it's no longer valid for the selected state
  useEffect(() => {
    if (selectedState && selectedOperator && !uniqueOperators.includes(selectedOperator)) {
      setSelectedOperator("");
    }
  }, [selectedState, selectedOperator, uniqueOperators]);

  // Prepare chart data for operator distribution with matching colors
  // Use filtered data when state/operator is selected OR when zoomed in
  const operatorChartData = useMemo(() => {
    // Determine which aircraft list to use
    const aircraftToUse = isZoomedIn && visibleAircraft.length > 0
      ? visibleAircraft
      : (selectedState || selectedOperator)
        ? basesData?.aircraft
        : null;

    if (aircraftToUse) {
      // Aggregate from filtered/visible aircraft data
      const operatorCounts = new Map<string, { aircraft: number; flights: number }>();
      aircraftToUse.forEach((aircraft) => {
        const op = aircraft.operator || "Unknown";
        const existing = operatorCounts.get(op) || { aircraft: 0, flights: 0 };
        operatorCounts.set(op, {
          aircraft: existing.aircraft + 1,
          flights: existing.flights + (aircraft.flight_count || 0),
        });
      });
      // Sort by aircraft count and take top 10
      return Array.from(operatorCounts.entries())
        .sort((a, b) => b[1].aircraft - a[1].aircraft)
        .slice(0, 10)
        .map(([operator, data], index) => ({
          name: operator.length > 15 ? operator.substring(0, 15) + "..." : operator,
          fullName: operator,
          aircraft: data.aircraft,
          flights: data.flights,
          color: OPERATOR_COLORS[index % OPERATOR_COLORS.length],
        }));
    }
    // Use global summary when no filter and not zoomed in
    return fleetSummary?.by_operator?.slice(0, 10).map((op, index) => ({
      name: op.operator.length > 15 ? op.operator.substring(0, 15) + "..." : op.operator,
      fullName: op.operator,
      aircraft: op.aircraft_count,
      flights: op.flights,
      color: OPERATOR_COLORS[index % OPERATOR_COLORS.length],
    })) || [];
  }, [selectedState, selectedOperator, basesData?.aircraft, fleetSummary?.by_operator, isZoomedIn, visibleAircraft]);

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-gray-400">Loading air ambulance data...</div>
      </div>
    );
  }

  if (basesError) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-red-400">
          Failed to load air ambulance data: {basesError.message}
        </div>
      </div>
    );
  }

  // Calculate coverage radius in meters (convert nm to meters, using avg range)
  const avgRangeMeters = (basesData?.avg_range_nm || 250) * 1852;

  return (
    <div className="space-y-4 pb-8" data-testid="air-ambulance-tab">
      {/* Summary Stats */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-2">
        <StatCard
          label={displayStats.isFiltered ? "Aircraft in View" : "Total Aircraft"}
          value={displayStats.totalAircraft}
          color="primary"
        />
        <StatCard
          label="With Flight Data"
          value={displayStats.withFlightData}
          subValue={`${displayStats.totalAircraft ? Math.round((displayStats.withFlightData / displayStats.totalAircraft) * 100) : 0}% tracked`}
          color="cyan"
        />
        <StatCard
          label={displayStats.isFiltered ? "Bases in View" : "Unique Bases"}
          value={displayStats.totalBases}
          color="green"
        />
        <StatCard
          label="Avg Range"
          value={`${displayStats.avgRange} nm`}
          subValue={`~${Math.round(displayStats.avgRange * 1.15)} miles`}
          color="amber"
        />
        <StatCard
          label="Avg Speed"
          value={`${displayStats.avgSpeed} kts`}
          subValue={`~${Math.round(displayStats.avgSpeed * 1.15)} mph`}
          color="primary"
        />
      </div>

      {/* Filters */}
      <div className="flex flex-wrap items-center gap-4">
        <div className="flex items-center gap-2">
          <label className="text-sm text-gray-400">State:</label>
          <select
            value={selectedState}
            onChange={(e) => setSelectedState(e.target.value)}
            className="px-3 py-2 bg-gray-700 text-gray-100 rounded-lg border border-gray-600 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
            data-testid="state-filter"
          >
            <option value="">All States</option>
            {uniqueStates.sort().map((state) => (
              <option key={state} value={state || ""}>
                {state}
              </option>
            ))}
          </select>
        </div>
        <div className="flex items-center gap-2">
          <label className="text-sm text-gray-400">Operator:</label>
          <select
            value={selectedOperator}
            onChange={(e) => setSelectedOperator(e.target.value)}
            className="px-3 py-2 bg-gray-700 text-gray-100 rounded-lg border border-gray-600 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
            data-testid="operator-filter"
          >
            <option value="">All Operators</option>
            {uniqueOperators.sort().map((op) => (
              <option key={op} value={op || ""}>
                {op}
              </option>
            ))}
          </select>
        </div>
        {/* Healthcare Facility Overlay Checkboxes */}
        <label className="flex items-center gap-2 text-sm text-gray-400 cursor-pointer">
          <input
            type="checkbox"
            checked={visibleFacilityTypes.has("ihs")}
            onChange={() => toggleFacilityType("ihs")}
            className="rounded border-gray-600 bg-gray-700 text-purple-500 focus:ring-purple-500"
            data-testid="filter-ihs"
          />
          <span className="flex items-center gap-1">
            <span className="w-2 h-2 rounded-full bg-purple-400"></span>
            IHS Facilities
          </span>
        </label>
        <label className="flex items-center gap-2 text-sm text-gray-400 cursor-pointer">
          <input
            type="checkbox"
            checked={visibleFacilityTypes.has("rural")}
            onChange={() => toggleFacilityType("rural")}
            className="rounded border-gray-600 bg-gray-700 text-red-500 focus:ring-red-500"
            data-testid="filter-rural"
          />
          <span className="flex items-center gap-1">
            <span className="w-2 h-2 rounded-full bg-red-400"></span>
            Rural Hospitals
          </span>
        </label>

        {/* Other Hospitals checkbox */}
        <label className="flex items-center gap-2 text-sm text-gray-400 cursor-pointer">
          <input
            type="checkbox"
            checked={visibleFacilityTypes.has("hospitals")}
            onChange={() => toggleFacilityType("hospitals")}
            className="rounded border-gray-600 bg-gray-700 text-blue-500 focus:ring-blue-500"
            data-testid="filter-hospitals"
          />
          <span className="flex items-center gap-1">
            <span className="w-2 h-2 rounded-full bg-blue-400"></span>
            Other Hospitals
          </span>
        </label>

        {/* Coverage Mode Toggle */}
        <div className="flex items-center gap-2">
          <span className="text-sm text-gray-400">Coverage:</span>
          <div className="flex rounded-lg overflow-hidden border border-gray-600">
            <button
              onClick={() => setCoverageMode("theoretical")}
              className={`px-3 py-1 text-xs font-medium transition-colors ${
                coverageMode === "theoretical"
                  ? "bg-primary-600 text-white"
                  : "bg-gray-700 text-gray-400 hover:text-white"
              }`}
              data-testid="coverage-mode-theoretical"
              title="Show theoretical range based on aircraft specifications"
            >
              Theoretical
            </button>
            <button
              onClick={() => setCoverageMode("actual")}
              className={`px-3 py-1 text-xs font-medium transition-colors ${
                coverageMode === "actual"
                  ? "bg-green-600 text-white"
                  : "bg-gray-700 text-gray-400 hover:text-white"
              }`}
              data-testid="coverage-mode-actual"
              title="Show actual coverage based on FR24 flight data"
            >
              Actual
            </button>
          </div>
        </div>

        {/* Coverage Circles Toggle (only in theoretical mode) */}
        {coverageMode === "theoretical" && (
          <label className="flex items-center gap-2 text-sm text-gray-400 cursor-pointer">
            <input
              type="checkbox"
              checked={showCoverageCircles}
              onChange={(e) => setShowCoverageCircles(e.target.checked)}
              className="rounded border-gray-600 bg-gray-700 text-primary-500 focus:ring-primary-500"
              data-testid="coverage-circles-checkbox"
            />
            Coverage Circles
          </label>
        )}

        {/* Reset Button */}
        <button
          onClick={handleReset}
          className="px-3 py-1.5 bg-gray-700 hover:bg-gray-600 text-gray-300 rounded-lg border border-gray-600 text-sm transition-colors flex items-center gap-1.5"
          data-testid="reset-map-button"
          title="Reset map to US view and clear all filters"
        >
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
          </svg>
          Reset
        </button>
      </div>

      {/* Map and Stats */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Map */}
        <div className="lg:col-span-2 bg-gray-800 rounded-lg border border-gray-700 overflow-hidden h-[500px] relative">
          {/* Location Search - positioned over map */}
          <div className="absolute top-2 right-2 z-10">
            <Autocomplete
              onLoad={onAutocompleteLoad}
              onPlaceChanged={onPlaceChanged}
              options={{
                componentRestrictions: { country: "us" },
                types: ["geocode"],
              }}
            >
              <input
                type="text"
                placeholder="Search..."
                className="w-44 px-3 py-1.5 bg-white text-gray-900 rounded shadow-md text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 placeholder-gray-500"
                data-testid="location-search"
              />
            </Autocomplete>
          </div>
          <GoogleMap
            mapContainerStyle={mapContainerStyle}
            options={mapOptions}
            onLoad={onMapLoad}
            onIdle={onMapIdle}
          >
            {/* THEORETICAL MODE: Coverage circles based on aircraft range specs */}
            {coverageMode === "theoretical" && showCoverageCircles &&
              basesData?.bases.map((base, index) => {
                const primaryOperator = base.operators[0] || "";
                const color = getOperatorColor(primaryOperator, operatorColorIndex);
                return (
                  <CircleF
                    key={`circle-${base.latitude}-${base.longitude}-${index}`}
                    center={{ lat: base.latitude, lng: base.longitude }}
                    radius={avgRangeMeters}
                    options={{
                      fillColor: color,
                      fillOpacity: 0.1,
                      strokeColor: color,
                      strokeOpacity: 0.3,
                      strokeWeight: 1,
                      clickable: false,
                    }}
                  />
                );
              })}

            {/* ACTUAL MODE: Coverage polygons based on real flight data */}
            {coverageMode === "actual" &&
              actualCoverage?.coverage_polygons.map((coverage, index) => {
                const color = getOperatorColor(coverage.operator, operatorColorIndex);
                // Convert GeoJSON polygon coordinates to Google Maps path
                const coordinates = coverage.polygon?.coordinates?.[0];
                if (!coordinates) return null;
                const path = coordinates.map((coord: number[]) => ({
                  lat: coord[1],
                  lng: coord[0],
                }));
                return (
                  <PolygonF
                    key={`polygon-${coverage.operator}-${index}`}
                    paths={path}
                    options={{
                      fillColor: color,
                      fillOpacity: 0.15,
                      strokeColor: color,
                      strokeOpacity: 0.6,
                      strokeWeight: 2,
                      clickable: false,
                    }}
                  />
                );
              })}

            {/* ACTUAL MODE: Flight routes (only when filtering by operator) */}
            {coverageMode === "actual" && selectedOperator &&
              actualCoverage?.flight_routes.slice(0, 100).map((flight, index) => {
                const color = getOperatorColor(selectedOperator, operatorColorIndex);
                // Convert GeoJSON LineString coordinates to Google Maps path
                const coordinates = flight.route?.coordinates;
                if (!coordinates) return null;
                const path = coordinates.map((coord: number[]) => ({
                  lat: coord[1],
                  lng: coord[0],
                }));
                return (
                  <PolylineF
                    key={`route-${flight.flight_id}-${index}`}
                    path={path}
                    options={{
                      strokeColor: color,
                      strokeOpacity: 0.4,
                      strokeWeight: 1.5,
                      clickable: false,
                    }}
                  />
                );
              })}

            {/* ACTUAL MODE: Origin/Destination points */}
            {coverageMode === "actual" &&
              Object.entries(actualCoverage?.locations_by_operator || {}).flatMap(
                ([operator, locations]) => {
                  const color = getOperatorColor(operator, operatorColorIndex);
                  return locations.slice(0, 50).map((loc, index) => (
                    <MarkerF
                      key={`loc-${operator}-${index}`}
                      position={{ lat: loc.latitude, lng: loc.longitude }}
                      icon={{
                        path: google.maps.SymbolPath.CIRCLE,
                        fillColor: loc.location_type === "both" ? "#22c55e" : color,
                        fillOpacity: Math.min(0.4 + (loc.flight_count / 20), 0.9),
                        strokeColor: "#ffffff",
                        strokeWeight: 1,
                        scale: Math.min(4 + Math.log2(loc.flight_count + 1) * 2, 10),
                      }}
                      title={`${operator}: ${loc.flight_count} flights (${loc.location_type})`}
                    />
                  ));
                }
              )}

            {/* Air Ambulance Base markers - using MarkerF (functional component) for reliable rendering */}
            {basesData?.bases.map((base, index) => {
                const primaryOperator = base.operators[0] || "";
                const color = getOperatorColor(primaryOperator, operatorColorIndex);
                return (
                  <MarkerF
                    key={`base-${index}`}
                    position={{ lat: base.latitude, lng: base.longitude }}
                    onClick={() => setSelectedBase(base)}
                    icon={{
                      path: "M12 2C8.13 2 5 5.13 5 9c0 5.25 7 13 7 13s7-7.75 7-13c0-3.87-3.13-7-7-7zm0 9.5c-1.38 0-2.5-1.12-2.5-2.5s1.12-2.5 2.5-2.5 2.5 1.12 2.5 2.5-1.12 2.5-2.5 2.5z",
                      fillColor: color,
                      fillOpacity: 1,
                      strokeColor: "#ffffff",
                      strokeWeight: 1,
                      scale: 1.5,
                      anchor: new google.maps.Point(12, 22),
                    }}
                  />
                );
              })}


            {/* Info window for selected base */}
            {selectedBase && (
              <InfoWindow
                position={{ lat: selectedBase.latitude, lng: selectedBase.longitude }}
                onCloseClick={() => setSelectedBase(null)}
              >
                <div className="p-2 max-w-xs">
                  <h4 className="font-semibold text-cyan-700 mb-1">
                    {selectedBase.city || "Unknown"}, {selectedBase.state || "Unknown"}
                  </h4>
                  <p className="text-xs text-gray-600 mb-2">
                    {selectedBase.total_aircraft} aircraft at this base
                  </p>
                  <div className="text-xs text-gray-500">
                    <p className="font-medium">Operators:</p>
                    <ul className="list-disc list-inside">
                      {selectedBase.operators.slice(0, 5).map((op, i) => (
                        <li key={i}>{op}</li>
                      ))}
                      {selectedBase.operators.length > 5 && (
                        <li>+{selectedBase.operators.length - 5} more</li>
                      )}
                    </ul>
                  </div>
                  <div className="text-xs text-gray-500 mt-2">
                    <p className="font-medium">Aircraft:</p>
                    <p>{selectedBase.aircraft.slice(0, 5).join(", ")}</p>
                    {selectedBase.aircraft.length > 5 && (
                      <p>+{selectedBase.aircraft.length - 5} more</p>
                    )}
                  </div>
                </div>
              </InfoWindow>
            )}

            {/* IHS Hospital markers (purple) */}
            {visibleFacilityTypes.has("ihs") &&
              ihsData?.hospitals.map((facility) => (
                <MarkerF
                  key={`ihs-hosp-${facility.cms_id}`}
                  position={{ lat: facility.latitude, lng: facility.longitude }}
                  onClick={() => {
                    setSelectedIHSFacility(facility);
                    setSelectedRuralHospital(null);
                    setSelectedBase(null);
                  }}
                  icon={{
                    path: google.maps.SymbolPath.CIRCLE,
                    fillColor: "#8b5cf6",
                    fillOpacity: 1,
                    strokeColor: "#ffffff",
                    strokeWeight: 2,
                    scale: 8,
                  }}
                />
              ))}

            {/* IHS Health Center markers (purple, smaller) */}
            {visibleFacilityTypes.has("ihs") &&
              ihsData?.health_centers.map((facility) => (
                <MarkerF
                  key={`ihs-hc-${facility.cms_id}`}
                  position={{ lat: facility.latitude, lng: facility.longitude }}
                  onClick={() => {
                    setSelectedIHSFacility(facility);
                    setSelectedRuralHospital(null);
                    setSelectedBase(null);
                  }}
                  icon={{
                    path: google.maps.SymbolPath.CIRCLE,
                    fillColor: "#a78bfa",
                    fillOpacity: 1,
                    strokeColor: "#ffffff",
                    strokeWeight: 1,
                    scale: 5,
                  }}
                />
              ))}

            {/* IHS Facility info window */}
            {selectedIHSFacility && (
              <InfoWindow
                position={{
                  lat: selectedIHSFacility.latitude,
                  lng: selectedIHSFacility.longitude,
                }}
                onCloseClick={() => setSelectedIHSFacility(null)}
              >
                <div className="p-2 max-w-xs">
                  <h4 className="font-semibold text-purple-700 mb-1">
                    {selectedIHSFacility.name}
                  </h4>
                  <p className="text-xs text-gray-600 mb-1">
                    {selectedIHSFacility.city}, {selectedIHSFacility.state}
                  </p>
                  <p className="text-xs text-purple-600 font-medium">
                    {selectedIHSFacility.type}
                  </p>
                  {selectedIHSFacility.total_beds > 0 && (
                    <p className="text-xs text-gray-600 mt-1">
                      <span className="font-medium">{selectedIHSFacility.total_beds}</span> beds
                    </p>
                  )}
                  {selectedIHSFacility.has_emergency && (
                    <span className="mt-1 inline-block px-2 py-0.5 bg-green-100 text-green-700 rounded text-xs">
                      Emergency Services
                    </span>
                  )}
                </div>
              </InfoWindow>
            )}

            {/* Rural Hospital markers (red/orange) */}
            {visibleFacilityTypes.has("rural") &&
              ruralData?.hospitals
                .filter((h) => !h.type.toLowerCase().includes("ihs")) // Exclude IHS to avoid duplicates
                .map((hospital) => (
                  <MarkerF
                    key={`rural-${hospital.cms_id}`}
                    position={{ lat: hospital.latitude, lng: hospital.longitude }}
                    onClick={() => {
                      setSelectedRuralHospital(hospital);
                      setSelectedIHSFacility(null);
                      setSelectedBase(null);
                    }}
                    icon={{
                      path: google.maps.SymbolPath.CIRCLE,
                      fillColor: hospital.type.toLowerCase().includes("critical access")
                        ? "#ef4444" // red for Critical Access
                        : "#f97316", // orange for other rural
                      fillOpacity: 1,
                      strokeColor: "#ffffff",
                      strokeWeight: 1,
                      scale: 6,
                    }}
                  />
                ))}

            {/* Rural Hospital info window */}
            {selectedRuralHospital && (
              <InfoWindow
                position={{
                  lat: selectedRuralHospital.latitude,
                  lng: selectedRuralHospital.longitude,
                }}
                onCloseClick={() => setSelectedRuralHospital(null)}
              >
                <div className="p-2 max-w-xs">
                  <h4 className="font-semibold text-red-700 mb-1">
                    {selectedRuralHospital.name}
                  </h4>
                  <p className="text-xs text-gray-600 mb-1">
                    {selectedRuralHospital.city}, {selectedRuralHospital.state}
                  </p>
                  <p className="text-xs text-red-600 font-medium">
                    {selectedRuralHospital.type}
                  </p>
                  <p className="text-xs text-gray-600 mt-1">
                    <span className="font-medium">{selectedRuralHospital.total_beds}</span> beds
                  </p>
                  {selectedRuralHospital.has_emergency && (
                    <span className="mt-1 inline-block px-2 py-0.5 bg-green-100 text-green-700 rounded text-xs">
                      Emergency Services
                    </span>
                  )}
                </div>
              </InfoWindow>
            )}

            {/* Other Hospital markers (blue) */}
            {visibleFacilityTypes.has("hospitals") &&
              otherHospitalsData?.hospitals.map((hospital) => (
                <MarkerF
                  key={`other-${hospital.cms_id}`}
                  position={{ lat: hospital.latitude, lng: hospital.longitude }}
                  onClick={() => {
                    setSelectedOtherHospital(hospital);
                    setSelectedRuralHospital(null);
                    setSelectedIHSFacility(null);
                    setSelectedBase(null);
                  }}
                  icon={{
                    path: google.maps.SymbolPath.CIRCLE,
                    fillColor: "#3b82f6", // blue
                    fillOpacity: 1,
                    strokeColor: "#ffffff",
                    strokeWeight: 1,
                    scale: 6,
                  }}
                />
              ))}

            {/* Other Hospital info window */}
            {selectedOtherHospital && (
              <InfoWindow
                position={{
                  lat: selectedOtherHospital.latitude,
                  lng: selectedOtherHospital.longitude,
                }}
                onCloseClick={() => setSelectedOtherHospital(null)}
              >
                <div className="p-2 max-w-xs">
                  <h4 className="font-semibold text-blue-700 mb-1">
                    {selectedOtherHospital.name}
                  </h4>
                  <p className="text-xs text-gray-600 mb-1">
                    {selectedOtherHospital.city}, {selectedOtherHospital.state}
                  </p>
                  <p className="text-xs text-blue-600 font-medium">
                    {selectedOtherHospital.type}
                  </p>
                  <p className="text-xs text-gray-600 mt-1">
                    <span className="font-medium">{selectedOtherHospital.total_beds}</span> beds
                  </p>
                  {selectedOtherHospital.trauma_level && (
                    <p className="text-xs text-orange-600 mt-1">
                      Trauma Level: {selectedOtherHospital.trauma_level}
                    </p>
                  )}
                  {selectedOtherHospital.has_emergency && (
                    <span className="mt-1 inline-block px-2 py-0.5 bg-green-100 text-green-700 rounded text-xs">
                      Emergency Services
                    </span>
                  )}
                </div>
              </InfoWindow>
            )}
          </GoogleMap>
        </div>

        {/* Operator Distribution Chart */}
        <div className="bg-gray-800 rounded-lg border border-gray-700 p-4">
          <h3 className="text-lg font-semibold text-gray-100 mb-4">
            Top Operators{selectedState ? ` in ${selectedState}` : isZoomedIn && visibleBases.length > 0 ? " in View" : ""} by Fleet Size
            {(selectedState || selectedOperator || (isZoomedIn && visibleBases.length > 0)) ? (
              <span className="text-sm font-normal text-gray-400 ml-2">
                ({visibleBases.length > 0 && isZoomedIn ? `${visibleBases.length} bases` : "filtered"})
              </span>
            ) : null}
          </h3>
          <div className="h-[420px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={operatorChartData}
                layout="vertical"
                margin={{ left: 10, right: 10 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                <XAxis type="number" stroke="#9ca3af" fontSize={11} />
                <YAxis
                  type="category"
                  dataKey="name"
                  stroke="#9ca3af"
                  fontSize={10}
                  width={100}
                />
                <Tooltip
                  cursor={false}
                  contentStyle={{
                    backgroundColor: "#1f2937",
                    border: "1px solid #374151",
                    borderRadius: "0.5rem",
                    color: "#f3f4f6",
                  }}
                  labelStyle={{ color: "#f3f4f6" }}
                  itemStyle={{ color: "#d1d5db" }}
                  formatter={(value: number, name: string) => [
                    value,
                    name === "aircraft" ? "Aircraft" : "Flights",
                  ]}
                />
                <Bar
                  dataKey="aircraft"
                  radius={[0, 4, 4, 0]}
                  onClick={(data) => {
                    // Use the fullName property from chart data
                    if (data.fullName) {
                      setSelectedOperator(data.fullName);
                    }
                  }}
                  style={{ cursor: "pointer" }}
                >
                  {operatorChartData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Aircraft Table */}
      <div className="bg-gray-800 rounded-lg p-4 border border-gray-700">
        <h3 className="text-lg font-semibold text-gray-100 mb-4">
          Air Ambulance Fleet
          {basesData?.aircraft && (
            <span className="text-sm font-normal text-gray-400 ml-2">
              ({basesData.aircraft.length} aircraft)
            </span>
          )}
        </h3>
        <div className="overflow-x-auto max-h-96">
          <table className="w-full text-sm">
            <thead className="sticky top-0 bg-gray-800">
              <tr className="text-gray-400 border-b border-gray-700">
                <th className="text-left py-2 px-2">N-Number</th>
                <th className="text-left py-2 px-2">Type</th>
                <th className="text-left py-2 px-2">Operator</th>
                <th className="text-left py-2 px-2">Base</th>
                <th className="text-right py-2 px-2">Speed (kts)</th>
                <th className="text-right py-2 px-2">Range (nm)</th>
                <th className="text-right py-2 px-2">Flights</th>
              </tr>
            </thead>
            <tbody>
              {basesData?.aircraft
                .filter((a) => a.flight_count > 0 || a.base_lat)
                .slice(0, 100)
                .map((aircraft: AirAmbulanceAircraft) => (
                  <tr
                    key={aircraft.n_number}
                    className="border-b border-gray-700/50 hover:bg-gray-700/30"
                  >
                    <td className="py-2 px-2 text-cyan-400 font-medium">
                      {aircraft.n_number}
                    </td>
                    <td className="py-2 px-2 text-gray-300 max-w-[150px] truncate">
                      {aircraft.make} {aircraft.model}
                    </td>
                    <td className="py-2 px-2 text-gray-300 max-w-[150px] truncate">
                      {aircraft.operator || "-"}
                    </td>
                    <td className="py-2 px-2 text-gray-400">
                      {aircraft.city && aircraft.state
                        ? `${aircraft.city}, ${aircraft.state}`
                        : "-"}
                    </td>
                    <td className="py-2 px-2 text-right text-gray-300">
                      {aircraft.cruise_speed_kts || "-"}
                    </td>
                    <td className="py-2 px-2 text-right text-gray-300">
                      {aircraft.range_nm || "-"}
                    </td>
                    <td className="py-2 px-2 text-right">
                      {aircraft.flight_count > 0 ? (
                        <span className="text-green-400">{aircraft.flight_count}</span>
                      ) : (
                        <span className="text-gray-500">0</span>
                      )}
                    </td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Info Section */}
      <div className="bg-gray-800 rounded-lg p-4 border border-gray-700">
        <h3 className="text-lg font-semibold text-gray-100 mb-3">
          About Air Ambulance Data
        </h3>
        <p className="text-sm text-gray-400 leading-relaxed">
          This data is sourced from FlightRadar24 (FR24) flight tracking combined with
          a comprehensive air ambulance fleet database. Base locations are derived from
          the first GPS position of tracked flights, representing the most common
          departure points for each aircraft.
        </p>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mt-4">
          <div className="text-sm">
            <h4 className="text-cyan-400 font-medium mb-2">Coverage Circles</h4>
            <p className="text-gray-400">
              Circles show the approximate operational range based on average aircraft
              specifications (~{basesData?.avg_range_nm || 250} nm).
            </p>
          </div>
          <div className="text-sm">
            <h4 className="text-green-400 font-medium mb-2">Flight Data</h4>
            <p className="text-gray-400">
              Aircraft with flight data have been tracked via ADS-B transponders and
              have recorded flight positions in the database.
            </p>
          </div>
          <div className="text-sm">
            <h4 className="text-amber-400 font-medium mb-2">Response Time</h4>
            <p className="text-gray-400">
              At {basesData?.avg_cruise_speed_kts || 120} kts cruise speed, helicopters
              can cover ~{Math.round(((basesData?.avg_cruise_speed_kts || 120) * 60) / 60)} nm
              in 60 minutes (plus ~10 min startup).
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}

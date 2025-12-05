#!/usr/bin/env python3
"""
Generate simulation configuration for any county/region using public data sources.

This script automatically creates a YAML configuration file using:
- CMS Hospital Compare data (hospital locations, types, emergency services)
- Census Bureau data (population, area for demand estimation)
- Heuristics for EMS fleet sizing based on population and urbanization

Usage:
    python scripts/generate_region_config.py "Montgomery County" PA
    python scripts/generate_region_config.py "Maricopa County" AZ --output config/maricopa.yaml
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import argparse
import logging
import platform
import shutil
import subprocess
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd
import requests
import yaml

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)


@dataclass
class RegionCharacteristics:
    """Characteristics of a region that influence simulation parameters."""

    name: str
    state: str
    state_code: str
    population: int
    area_sq_miles: float
    population_density: float  # people per square mile
    urbanization: str  # "urban", "suburban", "rural"
    center_lat: float
    center_lon: float


@dataclass
class EMSFleetEstimate:
    """Estimated EMS fleet for a region."""

    ground_als: int  # Advanced Life Support
    ground_bls: int  # Basic Life Support
    ground_cct: int  # Critical Care Transport
    air_helicopters: int
    air_fixed_wing: int


class CensusDataLoader:
    """Load population and geographic data from Census Bureau."""

    # Census API endpoints
    POPULATION_API = "https://api.census.gov/data/2020/dec/pl"
    GEOCODER_API = (
        "https://geocoding.geo.census.gov/geocoder/geographies/onelineaddress"
    )

    def get_county_data(
        self, county_name: str, state_code: str
    ) -> Optional[Dict[str, Any]]:
        """
        Get county population and geographic data.

        Args:
            county_name: County name (e.g., "Montgomery County")
            state_code: Two-letter state code (e.g., "PA")

        Returns:
            Dictionary with population, area, and geographic info
        """
        # State FIPS codes
        state_fips = self._get_state_fips(state_code)
        if not state_fips:
            logger.warning(f"Unknown state code: {state_code}")
            return None

        try:
            # Query Census API for county data
            # Using 2020 Decennial Census Population
            params = {
                "get": "NAME,P1_001N",  # NAME and Total Population
                "for": "county:*",
                "in": f"state:{state_fips}",
            }

            response = requests.get(self.POPULATION_API, params=params, timeout=30)
            response.raise_for_status()
            data = response.json()

            # Parse response
            headers = data[0]
            rows = data[1:]

            # Find matching county
            name_idx = headers.index("NAME")
            pop_idx = headers.index("P1_001N")
            county_fips_idx = headers.index("county")

            # Clean county name for matching
            search_name = county_name.lower().replace(" county", "").strip()

            for row in rows:
                row_name = row[name_idx].lower()
                if search_name in row_name:
                    population = int(row[pop_idx])
                    county_fips = row[county_fips_idx]

                    # Get area from Census TIGER data (estimate based on population density)
                    # Real implementation would query TIGER/Line shapefiles
                    area = self._estimate_county_area(
                        state_code, county_name, population
                    )

                    return {
                        "name": row[name_idx],
                        "population": population,
                        "state_fips": state_fips,
                        "county_fips": county_fips,
                        "area_sq_miles": area,
                    }

            logger.warning(f"County '{county_name}' not found in {state_code}")
            return None

        except requests.RequestException as e:
            logger.error(f"Census API error: {e}")
            return None

    def _estimate_county_area(
        self, state_code: str, county_name: str, population: int
    ) -> float:
        """
        Estimate county area based on known data or typical values.

        This is a fallback - ideally use TIGER/Line data for accurate areas.
        """
        # Known county areas (sq miles)
        known_areas = {
            ("PA", "montgomery"): 483,
            ("PA", "philadelphia"): 134,
            ("PA", "allegheny"): 730,
            ("PA", "bucks"): 608,
            ("PA", "delaware"): 184,
            ("PA", "chester"): 756,
            ("AZ", "maricopa"): 9224,
            ("AZ", "pima"): 9189,
            ("AZ", "coconino"): 18661,
            ("AZ", "navajo"): 9953,
            ("MT", "yellowstone"): 2635,
            ("MT", "missoula"): 2618,
            ("MT", "gallatin"): 2632,
            ("TX", "harris"): 1777,
            ("TX", "dallas"): 880,
            ("CA", "los angeles"): 4751,
            ("NY", "new york"): 23,  # Manhattan
            ("NY", "kings"): 71,  # Brooklyn
        }

        key = (state_code.upper(), county_name.lower().replace(" county", "").strip())
        if key in known_areas:
            return known_areas[key]

        # Estimate based on population (rough heuristic)
        # US median county is ~620 sq miles
        # Dense urban counties are smaller, rural are larger
        if population > 1000000:
            return 500  # Large urban
        elif population > 500000:
            return 600  # Suburban
        elif population > 100000:
            return 800  # Mixed
        else:
            return 1500  # Rural

    def _get_state_fips(self, state_code: str) -> Optional[str]:
        """Get FIPS code for a state."""
        fips_codes = {
            "AL": "01",
            "AK": "02",
            "AZ": "04",
            "AR": "05",
            "CA": "06",
            "CO": "08",
            "CT": "09",
            "DE": "10",
            "FL": "12",
            "GA": "13",
            "HI": "15",
            "ID": "16",
            "IL": "17",
            "IN": "18",
            "IA": "19",
            "KS": "20",
            "KY": "21",
            "LA": "22",
            "ME": "23",
            "MD": "24",
            "MA": "25",
            "MI": "26",
            "MN": "27",
            "MS": "28",
            "MO": "29",
            "MT": "30",
            "NE": "31",
            "NV": "32",
            "NH": "33",
            "NJ": "34",
            "NM": "35",
            "NY": "36",
            "NC": "37",
            "ND": "38",
            "OH": "39",
            "OK": "40",
            "OR": "41",
            "PA": "42",
            "RI": "44",
            "SC": "45",
            "SD": "46",
            "TN": "47",
            "TX": "48",
            "UT": "49",
            "VT": "50",
            "VA": "51",
            "WA": "53",
            "WV": "54",
            "WI": "55",
            "WY": "56",
            "DC": "11",
        }
        return fips_codes.get(state_code.upper())

    def geocode_location(self, address: str) -> Optional[Tuple[float, float]]:
        """
        Geocode an address using Census Geocoder.

        Args:
            address: Full address string

        Returns:
            (latitude, longitude) tuple or None
        """
        try:
            params = {
                "address": address,
                "benchmark": "Public_AR_Current",
                "vintage": "Current_Current",
                "format": "json",
            }
            response = requests.get(self.GEOCODER_API, params=params, timeout=30)
            response.raise_for_status()
            data = response.json()

            matches = data.get("result", {}).get("addressMatches", [])
            if matches:
                coords = matches[0]["coordinates"]
                return (coords["y"], coords["x"])  # lat, lon

        except requests.RequestException as e:
            logger.debug(f"Geocoding error: {e}")

        return None


class CMSHospitalLoader:
    """Load hospital data from CMS."""

    CMS_API_URL = "https://data.cms.gov/provider-data/api/1/datastore/query/xubh-q36u/0"

    def __init__(self, cache_dir: Path):
        self.cache_dir = cache_dir
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def load_state_hospitals(
        self, state_code: str, county_filter: Optional[str] = None
    ) -> pd.DataFrame:
        """
        Load hospitals for a state, optionally filtered by county.

        Args:
            state_code: Two-letter state code
            county_filter: Optional county name to filter

        Returns:
            DataFrame with hospital data
        """
        cache_file = self.cache_dir / f"cms_hospitals_{state_code}.csv"

        # Check cache
        if cache_file.exists():
            logger.info(f"Loading cached hospital data for {state_code}")
            df = pd.read_csv(cache_file)
        else:
            logger.info(f"Downloading hospital data for {state_code}...")
            df = self._download_hospitals(state_code)
            if not df.empty:
                df.to_csv(cache_file, index=False)

        if df.empty:
            return df

        # Filter by county if specified
        if county_filter:
            # Extract just the county name (remove " County", state suffixes, etc.)
            county_search = county_filter.lower()
            # Remove common suffixes
            for suffix in [" county", " parish", " borough"]:
                county_search = county_search.replace(suffix, "")
            # Remove state name if present (e.g., "Montgomery County, Pennsylvania")
            if "," in county_search:
                county_search = county_search.split(",")[0]
            county_search = county_search.strip()

            if "countyparish" in df.columns:
                # Use exact match (case-insensitive) rather than contains
                df = df[
                    df["countyparish"].fillna("").str.lower().str.strip()
                    == county_search
                ]

        return df

    def _download_hospitals(self, state_code: str) -> pd.DataFrame:
        """Download hospital data from CMS API."""
        try:
            params = {
                "conditions": [{"property": "state", "value": state_code.upper()}],
                "limit": 1000,
                "offset": 0,
            }

            response = requests.post(self.CMS_API_URL, json=params, timeout=30)
            response.raise_for_status()
            data = response.json()
            results = data.get("results", [])

            if not results:
                logger.warning(f"No hospitals found for state: {state_code}")
                return pd.DataFrame()

            return pd.DataFrame(results)

        except requests.RequestException as e:
            logger.error(f"CMS API error: {e}")
            return pd.DataFrame()

    def geocode_hospitals(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add coordinates to hospitals using Nominatim geocoding."""
        from geopy.geocoders import Nominatim
        from geopy.exc import GeocoderTimedOut, GeocoderServiceError

        geocoder = Nominatim(user_agent="airmedsim_generator")

        for idx, row in df.iterrows():
            if pd.isna(df.at[idx, "latitude"]):
                address_parts = [
                    row.get("address", ""),
                    row.get("citytown", ""),
                    row.get("state", ""),
                    str(row.get("zip_code", "")),
                ]
                full_address = ", ".join(filter(None, address_parts))

                try:
                    location = geocoder.geocode(full_address, timeout=10)
                    if location:
                        df.at[idx, "latitude"] = location.latitude
                        df.at[idx, "longitude"] = location.longitude
                        logger.debug(f"Geocoded: {row.get('facility_name', 'Unknown')}")
                    time.sleep(1.1)  # Rate limiting
                except (GeocoderTimedOut, GeocoderServiceError) as e:
                    logger.debug(f"Geocoding failed: {e}")

        return df


class EMSFleetEstimator:
    """Estimate EMS fleet size based on region characteristics."""

    def estimate_fleet(self, region: RegionCharacteristics) -> EMSFleetEstimate:
        """
        Estimate EMS fleet based on population and urbanization.

        Uses industry standards:
        - NFPA: 1 ALS unit per 10,000-15,000 population (urban)
        - Rural: 1 ALS unit per 20,000-30,000 population
        - BLS typically 2-3x ALS in suburban areas
        - CCT: 1 per 100,000+ population
        - Air: Based on service area and population
        """
        pop = region.population
        area = region.area_sq_miles

        # Base ALS calculation
        if region.urbanization == "urban":
            als_ratio = 12000  # 1 per 12,000
            bls_multiplier = 1.5
        elif region.urbanization == "suburban":
            als_ratio = 18000  # 1 per 18,000
            bls_multiplier = 2.0
        else:  # rural
            als_ratio = 25000  # 1 per 25,000
            bls_multiplier = 1.0  # Fewer BLS in rural (more ALS coverage)

        # Calculate base units
        ground_als = max(3, int(pop / als_ratio))
        ground_bls = max(2, int(ground_als * bls_multiplier))
        ground_cct = max(1, int(pop / 150000))

        # Air ambulance calculation
        # Based on service area and distance requirements
        if area > 5000 or (region.urbanization == "rural" and area > 1000):
            air_helicopters = max(2, int(area / 3000))
            air_fixed_wing = 1 if area > 10000 else 0
        elif area > 1000 or pop > 500000:
            air_helicopters = max(1, int(area / 2000))
            air_fixed_wing = 0
        else:
            air_helicopters = 1 if pop > 300000 else 0
            air_fixed_wing = 0

        return EMSFleetEstimate(
            ground_als=ground_als,
            ground_bls=ground_bls,
            ground_cct=ground_cct,
            air_helicopters=air_helicopters,
            air_fixed_wing=air_fixed_wing,
        )


class SimulationConfigGenerator:
    """Generate complete simulation configuration for a region."""

    def __init__(self, cache_dir: Optional[Path] = None):
        if cache_dir is None:
            cache_dir = Path(__file__).parent.parent / "data" / "raw"
        self.cache_dir = cache_dir
        self.cache_dir.mkdir(parents=True, exist_ok=True)

        self.census_loader = CensusDataLoader()
        self.cms_loader = CMSHospitalLoader(cache_dir)
        self.fleet_estimator = EMSFleetEstimator()

    def generate_config(
        self, county_name: str, state_code: str
    ) -> Optional[Dict[str, Any]]:
        """
        Generate complete simulation configuration for a county.

        Args:
            county_name: County name (e.g., "Montgomery County")
            state_code: Two-letter state code (e.g., "PA")

        Returns:
            Configuration dictionary ready to save as YAML
        """
        logger.info(f"Generating config for {county_name}, {state_code}...")

        # Get region characteristics
        region = self._get_region_characteristics(county_name, state_code)
        if not region:
            return None

        # Load and process hospitals
        hospitals, origins = self._process_hospitals(region)
        if not hospitals:
            logger.error("No hospitals found for region")
            return None

        # Estimate EMS fleet
        fleet = self.fleet_estimator.estimate_fleet(region)

        # Generate ambulance configurations
        ambulances = self._generate_ambulances(region, fleet, hospitals)

        # Calculate demand parameters
        demand = self._calculate_demand(region, len(origins))

        # Generate operations parameters based on urbanization
        operations = self._generate_operations(region)

        # Build config
        config = self._build_config(
            region=region,
            hospitals=hospitals,
            origins=origins,
            ambulances=ambulances,
            demand=demand,
            operations=operations,
        )

        return config

    def _get_region_characteristics(
        self, county_name: str, state_code: str
    ) -> Optional[RegionCharacteristics]:
        """Get region characteristics from Census data."""
        census_data = self.census_loader.get_county_data(county_name, state_code)
        if not census_data:
            logger.error(f"Could not get Census data for {county_name}, {state_code}")
            return None

        pop = census_data["population"]
        area = census_data["area_sq_miles"]
        density = pop / area if area > 0 else 0

        # Determine urbanization
        if density > 3000:
            urbanization = "urban"
        elif density > 500:
            urbanization = "suburban"
        else:
            urbanization = "rural"

        # Get center coordinates (use state capital as fallback)
        center_lat, center_lon = self._get_region_center(county_name, state_code)

        return RegionCharacteristics(
            name=census_data["name"],
            state=state_code,
            state_code=state_code.upper(),
            population=pop,
            area_sq_miles=area,
            population_density=density,
            urbanization=urbanization,
            center_lat=center_lat,
            center_lon=center_lon,
        )

    def _get_region_center(
        self, county_name: str, state_code: str
    ) -> Tuple[float, float]:
        """Get approximate center coordinates for a region."""
        # Known county centers
        known_centers = {
            ("PA", "montgomery"): (40.1543, -75.3862),
            ("PA", "philadelphia"): (39.9526, -75.1652),
            ("PA", "allegheny"): (40.4406, -79.9959),
            ("AZ", "maricopa"): (33.4484, -112.0740),
            ("AZ", "coconino"): (35.1983, -111.6513),
            ("AZ", "navajo"): (36.1348, -111.2461),
            ("MT", "yellowstone"): (45.7833, -108.5007),
            ("MT", "missoula"): (46.8721, -113.9940),
        }

        key = (state_code.upper(), county_name.lower().replace(" county", "").strip())
        if key in known_centers:
            return known_centers[key]

        # Try geocoding
        address = f"{county_name}, {state_code}, USA"
        coords = self.census_loader.geocode_location(address)
        if coords:
            return coords

        # State capital fallback
        state_capitals = {
            "PA": (40.2732, -76.8867),  # Harrisburg
            "AZ": (33.4484, -112.0740),  # Phoenix
            "MT": (46.5958, -112.0270),  # Helena
            "CA": (38.5816, -121.4944),  # Sacramento
            "TX": (30.2672, -97.7431),  # Austin
            "NY": (42.6526, -73.7562),  # Albany
        }
        return state_capitals.get(state_code.upper(), (39.8283, -98.5795))  # US center

    def _process_hospitals(
        self, region: RegionCharacteristics
    ) -> Tuple[List[Dict], List[Dict]]:
        """Process hospital data into destinations and origins."""
        df = self.cms_loader.load_state_hospitals(
            region.state_code,
            county_filter=region.name,
        )

        if df.empty:
            # Try loading entire state
            df = self.cms_loader.load_state_hospitals(region.state_code)
            if df.empty:
                return [], []

        # Add coordinates
        if "latitude" not in df.columns:
            df["latitude"] = None
            df["longitude"] = None

        df = self.cms_loader.geocode_hospitals(df)

        # Remove hospitals without coordinates
        df = df[df["latitude"].notna() & df["longitude"].notna()]

        if df.empty:
            return [], []

        # Separate into destinations (larger hospitals) and origins (smaller facilities)
        hospitals = []
        origins = []

        # Bed estimates by type
        bed_estimates = {
            "Acute Care Hospitals": 200,
            "Critical Access Hospitals": 25,
            "Children's Hospitals": 150,
            "Psychiatric": 75,
        }

        for _, row in df.iterrows():
            hospital_type = row.get("hospital_type", "Acute Care Hospitals")
            beds = bed_estimates.get(hospital_type, 100)

            has_emergency = row.get("emergency_services", "Yes") == "Yes"

            entry = {
                "id": str(row.get("facility_id", f"HOSP-{len(hospitals)+1:03d}")),
                "name": str(row.get("facility_name", "Unknown Hospital")),
                "latitude": float(row["latitude"]),
                "longitude": float(row["longitude"]),
                "total_beds": beds,
                "available_beds": int(beds * 0.20),
                "trauma_level": self._infer_trauma_level(row, beds),
                "type": hospital_type,
                "has_emergency": has_emergency,
                "city": str(row.get("citytown", "")),
            }

            # Large hospitals with emergency = destinations
            # Smaller/CAH without emergency = origins
            if beds >= 50 and has_emergency:
                hospitals.append(entry)
            else:
                # Convert to origin format
                origins.append(
                    {
                        "id": entry["id"],
                        "name": entry["name"],
                        "latitude": entry["latitude"],
                        "longitude": entry["longitude"],
                        "arrival_rate": self._estimate_arrival_rate(region, beds),
                    }
                )

        logger.info(
            f"Found {len(hospitals)} destination hospitals, {len(origins)} origins"
        )
        return hospitals, origins

    def _infer_trauma_level(self, row: pd.Series, beds: int) -> Optional[int]:
        """Infer trauma level based on available data."""
        # This is a heuristic - real data would come from state trauma registries
        name = str(row.get("facility_name", "")).upper()

        if any(
            term in name
            for term in ["UNIVERSITY", "MEDICAL CENTER", "REGIONAL", "TRAUMA"]
        ):
            if beds >= 400:
                return 1
            elif beds >= 200:
                return 2
        if beds >= 150:
            return 3
        return None

    def _estimate_arrival_rate(self, region: RegionCharacteristics, beds: int) -> float:
        """Estimate transfer request arrival rate for an origin facility."""
        # Base rate depends on facility size and region characteristics
        if beds <= 25:  # Critical Access
            base_rate = 0.3
        elif beds <= 50:
            base_rate = 0.5
        else:
            base_rate = 0.8

        # Adjust for urbanization (rural = higher transfer rate due to limited capability)
        if region.urbanization == "rural":
            base_rate *= 1.5
        elif region.urbanization == "suburban":
            base_rate *= 1.2

        return round(base_rate, 2)

    def _generate_ambulances(
        self,
        region: RegionCharacteristics,
        fleet: EMSFleetEstimate,
        hospitals: List[Dict],
    ) -> List[Dict]:
        """Generate ambulance configurations."""
        ambulances = []

        # Determine shift patterns based on urbanization
        if region.urbanization == "urban":
            shift_pattern = "12_hour"
            staffing_factor = 0.90
            shift_change_minutes = 15
        elif region.urbanization == "suburban":
            shift_pattern = "12_hour"
            staffing_factor = 0.88
            shift_change_minutes = 20
        else:
            shift_pattern = "24_hour"
            staffing_factor = 0.80
            shift_change_minutes = 30

        # Distribute ambulances across hospital locations
        hospital_locs = [(h["latitude"], h["longitude"]) for h in hospitals]
        if not hospital_locs:
            hospital_locs = [(region.center_lat, region.center_lon)]

        # Generate ALS units
        for i in range(fleet.ground_als):
            loc = hospital_locs[i % len(hospital_locs)]
            ambulances.append(
                {
                    "id": f"{region.state_code}-ALS-{i+1:03d}",
                    "transport_mode": "GROUND_ALS",
                    "base_lat": loc[0],
                    "base_lon": loc[1],
                    "speed_mph": 45.0 if region.urbanization == "urban" else 55.0,
                    "service_type": "dedicated",
                    "operator": f"{region.name.split()[0]} EMS",
                    "crew_schedule": {
                        "shift_pattern": shift_pattern,
                        "shift_start_hour": 7,
                        "crews_assigned": 2 if shift_pattern == "12_hour" else 3,
                        "staffing_factor": staffing_factor,
                        "shift_change_minutes": shift_change_minutes,
                    },
                }
            )

        # Generate BLS units
        for i in range(fleet.ground_bls):
            loc = hospital_locs[i % len(hospital_locs)]
            ambulances.append(
                {
                    "id": f"{region.state_code}-BLS-{i+1:03d}",
                    "transport_mode": "GROUND_BLS",
                    "base_lat": loc[0],
                    "base_lon": loc[1],
                    "speed_mph": 40.0 if region.urbanization == "urban" else 50.0,
                    "service_type": "dual_use",
                    "availability_factor": 0.35,
                    "operator": f"{region.name.split()[0]} Ambulance",
                    "crew_schedule": {
                        "shift_pattern": shift_pattern,
                        "shift_start_hour": 6,
                        "crews_assigned": 2,
                        "staffing_factor": staffing_factor * 0.95,
                        "shift_change_minutes": shift_change_minutes,
                    },
                }
            )

        # Generate CCT units
        for i in range(fleet.ground_cct):
            loc = hospital_locs[0]  # CCT typically at major hospital
            ambulances.append(
                {
                    "id": f"{region.state_code}-CCT-{i+1:03d}",
                    "transport_mode": "GROUND_CCT",
                    "base_lat": loc[0],
                    "base_lon": loc[1],
                    "speed_mph": 40.0,
                    "service_type": "dedicated",
                    "operator": (
                        f"{hospitals[0]['name'].split()[0]} Transport"
                        if hospitals
                        else "Regional CCT"
                    ),
                    "crew_schedule": {
                        "shift_pattern": "12_hour",
                        "shift_start_hour": 7,
                        "crews_assigned": 2,
                        "staffing_factor": 0.88,
                        "shift_change_minutes": 20,
                    },
                }
            )

        # Generate air ambulances
        for i in range(fleet.air_helicopters):
            loc = hospital_locs[i % len(hospital_locs)]
            ambulances.append(
                {
                    "id": f"{region.state_code}-AIR-{i+1:03d}",
                    "transport_mode": "AIR",
                    "base_lat": loc[0],
                    "base_lon": loc[1],
                    "speed_mph": 150.0,
                    "max_range_miles": 200.0,
                    "service_type": "dedicated",
                    "operator": f"{region.name.split()[0]} Air Medical",
                    "crew_schedule": {
                        "shift_pattern": "continuous",
                        "crews_assigned": 4,
                        "staffing_factor": 0.95,
                    },
                }
            )

        # Generate fixed-wing if needed
        for i in range(fleet.air_fixed_wing):
            ambulances.append(
                {
                    "id": f"{region.state_code}-FW-{i+1:03d}",
                    "transport_mode": "AIR_FIXED_WING",
                    "base_lat": region.center_lat,
                    "base_lon": region.center_lon,
                    "speed_mph": 280.0,
                    "max_range_miles": 500.0,
                    "service_type": "dedicated",
                    "operator": f"{region.name.split()[0]} Air Transport",
                    "crew_schedule": {
                        "shift_pattern": "continuous",
                        "crews_assigned": 3,
                        "staffing_factor": 0.92,
                    },
                }
            )

        return ambulances

    def _calculate_demand(
        self, region: RegionCharacteristics, num_origins: int
    ) -> Dict[str, Any]:
        """Calculate demand parameters based on region characteristics."""
        # Base arrival rate per origin
        if region.urbanization == "urban":
            base_rate_per_origin = 0.8
        elif region.urbanization == "suburban":
            base_rate_per_origin = 0.6
        else:
            base_rate_per_origin = 0.4

        total_rate = round(num_origins * base_rate_per_origin, 1)

        # Priority distribution varies by urbanization
        if region.urbanization == "rural":
            # Rural areas have higher critical proportion due to delayed care
            priority_dist = {"CRITICAL": 0.25, "URGENT": 0.45, "STABLE": 0.30}
        elif region.urbanization == "urban":
            priority_dist = {"CRITICAL": 0.15, "URGENT": 0.55, "STABLE": 0.30}
        else:
            priority_dist = {"CRITICAL": 0.20, "URGENT": 0.50, "STABLE": 0.30}

        return {
            "arrival_rate_per_hour": total_rate,
            "priority_distribution": priority_dist,
            "condition_distribution": {
                "sepsis": 0.12,
                "trauma": 0.22,
                "stroke": 0.10,
                "cardiac": 0.18,
                "general": 0.38,
            },
        }

    def _generate_operations(self, region: RegionCharacteristics) -> Dict[str, Any]:
        """Generate operations parameters based on urbanization."""
        if region.urbanization == "urban":
            return {
                "scene_time_mean": 12.0,
                "scene_time_std": 2.5,
                "handoff_time_mean": 8.0,
                "handoff_time_std": 1.5,
                "dispatch_time_mean": 3.0,
                "dispatch_time_std": 0.8,
            }
        elif region.urbanization == "suburban":
            return {
                "scene_time_mean": 15.0,
                "scene_time_std": 3.0,
                "handoff_time_mean": 10.0,
                "handoff_time_std": 2.0,
                "dispatch_time_mean": 4.0,
                "dispatch_time_std": 1.0,
            }
        else:  # rural
            return {
                "scene_time_mean": 18.0,
                "scene_time_std": 4.0,
                "handoff_time_mean": 15.0,
                "handoff_time_std": 3.0,
                "dispatch_time_mean": 8.0,
                "dispatch_time_std": 2.0,
            }

    def _build_config(
        self,
        region: RegionCharacteristics,
        hospitals: List[Dict],
        origins: List[Dict],
        ambulances: List[Dict],
        demand: Dict[str, Any],
        operations: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Build complete configuration dictionary."""
        # Generate header comment
        header = f"""# {region.name} Simulation Configuration
# Auto-generated from public data sources
# Population: {region.population:,} | Area: {region.area_sq_miles:,.0f} sq mi | Density: {region.population_density:,.0f}/sq mi
# Urbanization: {region.urbanization}
# Hospitals: {len(hospitals)} | Transfer Origins: {len(origins)} | Ambulances: {len(ambulances)}
"""

        config = {
            "features": {
                "weather_enabled": True,
                "osrm_enabled": True,
                "traffic_enabled": region.urbanization in ["urban", "suburban"],
                "crew_scheduling_enabled": True,
            },
            "simulation": {
                "duration_hours": 168,  # 1 week
                "warm_up_hours": 24,
                "replications": 1,
                "random_seed": 42,
            },
            "demand": demand,
            "resources": {
                "ambulances": ambulances,
                "hospitals": hospitals,
            },
            "transfer_origins": origins,
            "operations": operations,
            "air_operations": {
                "helicopter_startup_mean": 2.5,
                "helicopter_startup_std": 0.5,
                "helicopter_takeoff_mean": 2.0,
                "helicopter_takeoff_std": 0.5,
                "helicopter_landing_mean": 2.0,
                "helicopter_landing_std": 0.5,
                "helicopter_shutdown_mean": 2.0,
                "helicopter_shutdown_std": 0.5,
                "helicopter_cruise_altitude_agl": 1500.0,
                "fixed_wing_startup_mean": 7.0,
                "fixed_wing_startup_std": 2.0,
                "fixed_wing_takeoff_mean": 5.0,
                "fixed_wing_takeoff_std": 1.5,
                "fixed_wing_landing_mean": 7.0,
                "fixed_wing_landing_std": 2.0,
                "fixed_wing_shutdown_mean": 5.0,
                "fixed_wing_shutdown_std": 1.5,
                "fixed_wing_cruise_altitude_agl": 8000.0,
            },
            "routing": {
                "method": "osrm",
                "osrm_host": f"http://osrm-{region.state_code.lower()}:5000",
                "distance_multiplier": 1.2 if region.urbanization == "urban" else 1.4,
            },
            "dispatch": {
                "strategy": (
                    "load_balancing"
                    if region.urbanization == "urban"
                    else "priority_weighted"
                ),
            },
        }

        # Store header for YAML output
        config["_header"] = header

        return config

    def save_config(self, config: Dict[str, Any], output_path: Path) -> None:
        """Save configuration to YAML file."""
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        header = config.pop("_header", "")

        with open(output_path, "w") as f:
            f.write(header)
            yaml.dump(config, f, default_flow_style=False, sort_keys=False)

        logger.info(f"Configuration saved to: {output_path}")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Generate simulation configuration for any county/region",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    python scripts/generate_region_config.py "Montgomery County" PA
    python scripts/generate_region_config.py "Maricopa County" AZ --output config/maricopa.yaml
    python scripts/generate_region_config.py "Harris County" TX
        """,
    )
    parser.add_argument("county", help="County name (e.g., 'Montgomery County')")
    parser.add_argument("state", help="Two-letter state code (e.g., 'PA')")
    parser.add_argument(
        "--output",
        "-o",
        help="Output path for configuration file (default: config/<county>_simulation.yaml)",
    )
    parser.add_argument(
        "--verbose", "-v", action="store_true", help="Enable verbose output"
    )
    parser.add_argument(
        "--no-osrm",
        action="store_true",
        help="Skip OSRM routing data setup (enabled by default)",
    )

    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    # Generate output filename if not specified
    if args.output:
        output_path = Path(args.output)
    else:
        county_slug = (
            args.county.lower().replace(" county", "").replace(" ", "_").strip()
        )
        output_path = Path(f"config/{county_slug}_simulation.yaml")

    # Generate configuration
    generator = SimulationConfigGenerator()
    config = generator.generate_config(args.county, args.state)

    if config:
        generator.save_config(config, output_path)

        # Print summary
        print(f"\n{'='*60}")
        print(f"Configuration generated for: {args.county}, {args.state}")
        print(f"Output file: {output_path}")
        print(f"{'='*60}")
        print(f"Hospitals: {len(config['resources']['hospitals'])}")
        print(f"Transfer Origins: {len(config['transfer_origins'])}")
        print(f"Ambulances: {len(config['resources']['ambulances'])}")
        print(
            f"  - ALS: {sum(1 for a in config['resources']['ambulances'] if 'ALS' in a['id'])}"
        )
        print(
            f"  - BLS: {sum(1 for a in config['resources']['ambulances'] if 'BLS' in a['id'])}"
        )
        print(
            f"  - CCT: {sum(1 for a in config['resources']['ambulances'] if 'CCT' in a['id'])}"
        )
        print(
            f"  - Air: {sum(1 for a in config['resources']['ambulances'] if 'AIR' in a['id'] or 'FW' in a['id'])}"
        )
        print(f"Arrival Rate: {config['demand']['arrival_rate_per_hour']}/hour")
        print(f"Dispatch Strategy: {config['dispatch']['strategy']}")

        # Setup OSRM unless --no-osrm is specified
        if not args.no_osrm:
            print(f"\n{'='*60}")
            print("Setting up OSRM routing data...")
            print(f"{'='*60}")
            script_dir = Path(__file__).parent

            # Cross-platform script execution
            is_windows = platform.system() == "Windows"
            if is_windows:
                osrm_script = script_dir / "setup_osrm_region.ps1"
                if osrm_script.exists():
                    # Use PowerShell on Windows
                    result = subprocess.run(
                        [
                            "powershell",
                            "-ExecutionPolicy",
                            "Bypass",
                            "-File",
                            str(osrm_script),
                            args.state.upper(),
                        ],
                        cwd=script_dir.parent,
                    )
                else:
                    print(f"⚠ OSRM setup script not found: {osrm_script}")
                    result = None
            else:
                osrm_script = script_dir / "setup_osrm_region.sh"
                if osrm_script.exists():
                    # Use bash on Unix/Linux/macOS
                    bash_path = shutil.which("bash")
                    if bash_path:
                        result = subprocess.run(
                            [bash_path, str(osrm_script), args.state.upper()],
                            cwd=script_dir.parent,
                        )
                    else:
                        print("⚠ bash not found in PATH")
                        result = None
                else:
                    print(f"⚠ OSRM setup script not found: {osrm_script}")
                    result = None

            if result is not None:
                if result.returncode == 0:
                    print(f"\n✓ OSRM data ready for {args.state.upper()}")
                    print("\nTo use OSRM routing, update docker-compose.yml:")
                    print(
                        f"  1. Change osrm-montana command to use: /data/{args.state.lower()}-latest.osrm"
                    )
                    print("  2. Restart the containers: docker compose restart")
                    print("\nThen the simulation will use real road routing!")
                else:
                    print(f"⚠ OSRM setup failed with exit code {result.returncode}")
    else:
        print("Failed to generate configuration")
        sys.exit(1)


if __name__ == "__main__":
    main()

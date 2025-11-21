"""
CMS Hospital Compare data ingestion.

Downloads and processes hospital data from CMS (Centers for Medicare & Medicaid Services)
to create realistic hospital networks for simulation.

Data source: https://data.cms.gov/provider-data/dataset/xubh-q36u
"""

import requests
import pandas as pd
from pathlib import Path
from typing import Optional
import logging

logger = logging.getLogger(__name__)


class CMSHospitalDataLoader:
    """
    Load and process CMS Hospital General Information dataset.
    """

    # CMS Hospital General Information API endpoint
    CMS_API_URL = "https://data.cms.gov/provider-data/api/1/datastore/query/xubh-q36u/0"

    def __init__(self, cache_dir: Optional[Path] = None):
        """
        Initialize the data loader.

        Args:
            cache_dir: Directory to cache downloaded data (default: data/raw)
        """
        if cache_dir is None:
            cache_dir = Path(__file__).parent.parent.parent.parent / "data" / "raw"
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def download_hospitals(self, state: str = "MT", limit: int = 1000) -> pd.DataFrame:
        """
        Download hospital data from CMS for a specific state.

        Args:
            state: Two-letter state code (e.g., "MT" for Montana)
            limit: Maximum number of records to retrieve

        Returns:
            DataFrame with hospital data
        """
        cache_file = self.cache_dir / f"cms_hospitals_{state}.csv"

        # Check cache first
        if cache_file.exists():
            logger.info(f"Loading cached hospital data from {cache_file}")
            return pd.read_csv(cache_file)

        logger.info(f"Downloading hospital data for {state} from CMS API...")

        try:
            # Query CMS API for hospitals in the state
            params = {
                "conditions": [{"property": "state", "value": state}],
                "limit": limit,
                "offset": 0,
            }

            response = requests.post(self.CMS_API_URL, json=params, timeout=30)
            response.raise_for_status()

            data = response.json()
            results = data.get("results", [])

            if not results:
                logger.warning(f"No hospitals found for state: {state}")
                return pd.DataFrame()

            # Convert to DataFrame
            df = pd.DataFrame(results)

            # Cache the results
            df.to_csv(cache_file, index=False)
            logger.info(f"Downloaded {len(df)} hospitals for {state}")
            logger.info(f"Cached data to {cache_file}")

            return df

        except requests.RequestException as e:
            logger.error(f"Error downloading CMS data: {e}")
            raise

    def process_hospitals(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Process raw CMS hospital data into simulation-ready format.

        Args:
            df: Raw CMS hospital DataFrame

        Returns:
            Processed DataFrame with standardized columns
        """
        if df.empty:
            return df

        # Select and rename columns we need
        column_mapping = {
            "facility_id": "cms_id",
            "facility_name": "name",
            "address": "address",
            "citytown": "city",  # CMS uses 'citytown' not 'city'
            "state": "state",
            "zip_code": "zip_code",
            "countyparish": "county",  # CMS uses 'countyparish' not 'county_name'
            "telephone_number": "phone",  # CMS uses 'telephone_number'
            "hospital_type": "type",
            "hospital_ownership": "ownership",
            "emergency_services": "has_emergency",
            "hospital_overall_rating": "rating",
        }

        # Keep only columns that exist
        available_cols = {k: v for k, v in column_mapping.items() if k in df.columns}
        processed = df[list(available_cols.keys())].copy()
        processed = processed.rename(columns=available_cols)

        # Convert emergency services to boolean
        if "has_emergency" in processed.columns:
            processed["has_emergency"] = (
                processed["has_emergency"].map({"Yes": True, "No": False}).fillna(False)
            )

        # Convert rating to numeric
        if "rating" in processed.columns:
            processed["rating"] = pd.to_numeric(processed["rating"], errors="coerce")

        # Add placeholder columns for simulation (will be enriched from other sources)
        processed["latitude"] = None
        processed["longitude"] = None
        processed["total_beds"] = None
        processed["trauma_level"] = None

        return processed

    def geocode_addresses(
        self, df: pd.DataFrame, use_cache: bool = True
    ) -> pd.DataFrame:
        """
        Add latitude/longitude coordinates to hospitals using geocoding.

        Args:
            df: DataFrame with hospital addresses
            use_cache: Whether to use cached geocoding results

        Returns:
            DataFrame with latitude/longitude added
        """
        from geopy.geocoders import Nominatim
        from geopy.exc import GeocoderTimedOut, GeocoderServiceError
        import time

        cache_file = self.cache_dir / "geocoded_hospitals.csv"

        # Check cache
        if use_cache and cache_file.exists():
            logger.info(f"Loading cached geocoded data from {cache_file}")
            cached = pd.read_csv(cache_file)
            # Merge with current data
            df = df.merge(
                cached[["cms_id", "latitude", "longitude"]],
                on="cms_id",
                how="left",
                suffixes=("", "_cached"),
            )
            if "latitude_cached" in df.columns:
                df["latitude"] = df["latitude_cached"].combine_first(df["latitude"])
                df["longitude"] = df["longitude_cached"].combine_first(df["longitude"])
                df = df.drop(columns=["latitude_cached", "longitude_cached"])

        # Geocode any missing coordinates
        missing_coords = df[df["latitude"].isna() | df["longitude"].isna()]

        if len(missing_coords) > 0:
            logger.info(f"Geocoding {len(missing_coords)} hospitals...")
            geolocator = Nominatim(user_agent="airmedsim")

            for idx, row in missing_coords.iterrows():
                if (
                    pd.notna(row.get("address"))
                    and pd.notna(row.get("city"))
                    and pd.notna(row.get("state"))
                ):
                    address = f"{row['address']}, {row['city']}, {row['state']}"

                    try:
                        location = geolocator.geocode(address, timeout=10)
                        if location:
                            df.at[idx, "latitude"] = location.latitude
                            df.at[idx, "longitude"] = location.longitude
                            logger.debug(
                                f"Geocoded: {row['name']} -> ({location.latitude}, {location.longitude})"
                            )
                        else:
                            logger.warning(
                                f"Could not geocode: {row['name']} at {address}"
                            )

                        # Rate limiting
                        time.sleep(1.5)

                    except (GeocoderTimedOut, GeocoderServiceError) as e:
                        logger.warning(f"Geocoding error for {row['name']}: {e}")
                        continue

            # Cache updated results
            df[["cms_id", "latitude", "longitude"]].to_csv(cache_file, index=False)
            logger.info(f"Cached geocoded coordinates to {cache_file}")

        return df

    def add_bed_capacity(
        self, df: pd.DataFrame, default_beds: int = 50
    ) -> pd.DataFrame:
        """
        Add bed capacity estimates to hospitals.

        Note: CMS doesn't provide bed counts in the general info dataset.
        For now, we'll use estimates based on hospital type.
        In production, this should be enriched from state-level data sources.

        Args:
            df: DataFrame with hospital data
            default_beds: Default bed count if no estimate available

        Returns:
            DataFrame with total_beds column populated
        """
        # Bed estimates by hospital type
        bed_estimates = {
            "Critical Access Hospitals": 25,  # By definition, CAH have ≤25 beds
            "Acute Care Hospitals": 150,
            "Children's Hospitals": 100,
            "Psychiatric": 75,
        }

        if "type" in df.columns:
            df["total_beds"] = df["type"].map(bed_estimates).fillna(default_beds)
        else:
            df["total_beds"] = default_beds

        return df

    def load_state_hospitals(
        self, state: str = "MT", geocode: bool = True, add_capacity: bool = True
    ) -> pd.DataFrame:
        """
        Complete pipeline: download, process, geocode, and enrich hospital data.

        Args:
            state: State code (e.g., "MT")
            geocode: Whether to geocode addresses
            add_capacity: Whether to estimate bed capacity

        Returns:
            Complete hospital dataset ready for simulation
        """
        # Download raw data
        df = self.download_hospitals(state)

        if df.empty:
            return df

        # Process
        df = self.process_hospitals(df)

        # Geocode if requested
        if geocode:
            df = self.geocode_addresses(df)

        # Add bed capacity if requested
        if add_capacity:
            df = self.add_bed_capacity(df)

        # Remove hospitals without coordinates
        before_count = len(df)
        df = df[df["latitude"].notna() & df["longitude"].notna()].copy()
        after_count = len(df)

        if after_count < before_count:
            logger.warning(
                f"Removed {before_count - after_count} hospitals without coordinates"
            )

        logger.info(f"Successfully loaded {len(df)} hospitals for {state}")

        return df


def load_montana_hospitals(cache_dir: Optional[Path] = None) -> pd.DataFrame:
    """
    Convenience function to load Montana hospital data.

    Args:
        cache_dir: Directory for caching data

    Returns:
        DataFrame with Montana hospitals
    """
    loader = CMSHospitalDataLoader(cache_dir)
    return loader.load_state_hospitals(state="MT", geocode=True, add_capacity=True)


if __name__ == "__main__":
    # Command-line testing
    logging.basicConfig(level=logging.INFO)

    print("Loading Montana hospitals from CMS...")
    df = load_montana_hospitals()

    print(f"\nLoaded {len(df)} hospitals")
    print("\nColumns:", df.columns.tolist())
    print("\nFirst few hospitals:")
    print(df[["name", "city", "type", "total_beds", "latitude", "longitude"]].head(10))

    print("\nHospital type distribution:")
    print(df["type"].value_counts())

"""
Precompute distance matrix for all Montana hospitals.

This script calculates the distance and travel time between every pair of
hospitals and saves it to a JSON file for fast lookups during simulation.

Run once to generate the cache, then simulations will use the cached data
instead of making repeated OSRM API calls.
"""

import json
import logging
import sys
from pathlib import Path
from typing import Dict, List
import time

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from airmedsim.core.entities import Location
from airmedsim.utils.routing import RoutingService, RouteInfo
from airmedsim.data.cms_hospitals import load_montana_hospitals

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def load_hospitals() -> List[Dict]:
    """Load hospital data from CMS database."""
    df = load_montana_hospitals()

    hospitals = []
    for _, row in df.iterrows():
        hospital = {
            "id": str(row["cms_id"]),
            "name": str(row["name"]),
            "latitude": float(row["latitude"]),
            "longitude": float(row["longitude"]),
            "city": str(row.get("city", "Unknown")),
            "type": str(row.get("type", "Unknown")),
            "total_beds": int(row["total_beds"]),
        }
        hospitals.append(hospital)

    return hospitals


def precompute_matrix(
    hospitals: List[Dict],
    osrm_host: str = "http://localhost:5000",
    use_osrm: bool = True,
) -> Dict[str, Dict[str, RouteInfo]]:
    """
    Precompute distance matrix for all hospital pairs.

    Args:
        hospitals: List of hospital dictionaries with id, latitude, longitude
        osrm_host: OSRM server URL
        use_osrm: Whether to use OSRM (falls back to haversine if unavailable)

    Returns:
        Dictionary mapping (hospital_id_1, hospital_id_2) to RouteInfo
    """
    router = RoutingService(osrm_host=osrm_host, use_osrm=use_osrm)

    # Build mapping of hospital ID to Location
    hospital_locations = {}
    for h in hospitals:
        hospital_locations[h["id"]] = Location(
            latitude=h["latitude"],
            longitude=h["longitude"],
            name=h.get("name", h["id"]),
        )

    logger.info(f"Precomputing distance matrix for {len(hospitals)} hospitals...")
    logger.info(f"Total routes to compute: {len(hospitals) * (len(hospitals) - 1)}")

    matrix = {}
    total_routes = len(hospitals) * (len(hospitals) - 1)
    computed = 0
    start_time = time.time()

    for h1 in hospitals:
        origin_id = h1["id"]
        origin_loc = hospital_locations[origin_id]
        matrix[origin_id] = {}

        for h2 in hospitals:
            dest_id = h2["id"]

            # Skip same hospital
            if origin_id == dest_id:
                continue

            dest_loc = hospital_locations[dest_id]

            # Get route
            route = router.get_route(origin_loc, dest_loc, speed_mph=60.0)

            # Store route info
            matrix[origin_id][dest_id] = {
                "distance_km": route.distance_km,
                "duration_minutes": route.duration_minutes,
                "geometry": route.geometry,
            }

            computed += 1

            # Log progress every 10%
            if computed % (total_routes // 10) == 0:
                elapsed = time.time() - start_time
                avg_time = elapsed / computed
                remaining = (total_routes - computed) * avg_time
                logger.info(
                    f"Progress: {computed}/{total_routes} ({100*computed/total_routes:.1f}%) "
                    f"- Est. remaining: {remaining:.1f}s"
                )

            # Small delay to avoid overwhelming OSRM
            if router.use_osrm:
                time.sleep(0.01)  # 10ms delay between requests

    elapsed = time.time() - start_time
    logger.info(f"Completed in {elapsed:.1f} seconds ({elapsed/60:.1f} minutes)")
    logger.info(f"Average time per route: {(elapsed/computed)*1000:.1f}ms")

    return matrix


def save_matrix(matrix: Dict, output_path: Path):
    """Save distance matrix to JSON file."""
    logger.info(f"Saving distance matrix to {output_path}")

    with open(output_path, "w") as f:
        json.dump(matrix, f, indent=2)

    # Calculate file size
    size_mb = output_path.stat().st_size / (1024 * 1024)
    logger.info(f"Saved distance matrix ({size_mb:.2f} MB)")


def main():
    """Main execution."""
    # Paths
    project_root = Path(__file__).parent.parent
    output_path = project_root / "data" / "distance_matrix.json"

    # Ensure output directory exists
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Load hospitals from CMS data
    logger.info("Loading Montana hospitals from CMS data...")
    hospitals = load_hospitals()
    logger.info(f"Loaded {len(hospitals)} hospitals")

    # Check if OSRM is available
    logger.info("Checking OSRM availability...")
    test_router = RoutingService(osrm_host="http://localhost:5000", use_osrm=True)

    if test_router.use_osrm:
        logger.info("OSRM is available - will use real road network routing")
    else:
        logger.warning(
            "OSRM not available - will use haversine distance with multiplier"
        )
        logger.warning(
            "For better accuracy, start OSRM with: docker-compose up -d osrm"
        )

    # Precompute matrix
    matrix = precompute_matrix(
        hospitals, osrm_host="http://localhost:5000", use_osrm=test_router.use_osrm
    )

    # Save to file
    save_matrix(matrix, output_path)

    logger.info("Done! Distance matrix cached for fast simulation runs.")
    logger.info(f"Simulations will now load from: {output_path}")

    return 0


if __name__ == "__main__":
    sys.exit(main())

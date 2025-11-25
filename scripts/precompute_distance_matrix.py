"""
Precompute distance matrix for all Montana hospitals and store in database.

This script calculates the distance and travel time between every pair of
hospitals and saves it to the PostgreSQL database for fast lookups during simulation.

Run once to populate the database, then simulations will use the cached data
instead of making repeated OSRM API calls.
"""

import asyncio
import logging
import sys
from pathlib import Path
import time
import os
import json
from typing import Any, Dict

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from airmedsim.core.entities import Location
from airmedsim.utils.routing import RoutingService
from airmedsim.data.database import AirMedSimDatabase
from sqlalchemy import text

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


async def precompute_matrix(
    db: AirMedSimDatabase,
    osrm_host: str = "http://localhost:9001",
    use_osrm: bool = True,
) -> int:
    """
    Precompute distance matrix for all hospital pairs and store in database.

    Args:
        db: Database instance
        osrm_host: OSRM service URL
        use_osrm: Whether to use OSRM or straight-line distance

    Returns:
        Number of routes computed
    """
    # Load hospitals from database
    logger.info("Loading hospitals from database...")
    hospitals = await db.get_hospitals(state="MT")
    logger.info(f"Loaded {len(hospitals)} hospitals")

    # Check if matrix already exists
    existing_count = await db.get_distance_matrix_count()
    if existing_count > 0:
        logger.info(f"Database already has {existing_count} precomputed routes")
        response = input("Recompute all routes? (y/N): ")
        if response.lower() != "y":
            logger.info("Skipping computation")
            return existing_count

    # Initialize routing service
    router = RoutingService(
        osrm_host=osrm_host,
        use_osrm=use_osrm,
    )
    logger.info(f"Using {'OSRM' if use_osrm else 'straight-line'} routing")

    # Compute all pairs
    total_pairs = len(hospitals) * (len(hospitals) - 1)  # Exclude self-routes
    logger.info(f"Computing {total_pairs} routes...")

    start_time = time.time()
    computed = 0
    batch_size = 100
    batch = []

    for i, from_hospital in enumerate(hospitals):
        from_loc = Location(
            latitude=from_hospital["latitude"],
            longitude=from_hospital["longitude"],
            name=from_hospital["name"],
            id=from_hospital["id"],
        )

        for to_hospital in hospitals:
            if from_hospital["id"] == to_hospital["id"]:
                continue  # Skip self-routes

            to_loc = Location(
                latitude=to_hospital["latitude"],
                longitude=to_hospital["longitude"],
                name=to_hospital["name"],
                id=to_hospital["id"],
            )

            # Get route
            route = router.get_route(from_loc, to_loc)

            # Store route geometry if available (already in GeoJSON format from OSRM)
            route_geometry = None
            if hasattr(route, "geometry") and route.geometry:
                route_geometry = route.geometry

            # Add to batch
            batch.append(
                {
                    "from_id": from_hospital["id"],
                    "to_id": to_hospital["id"],
                    "distance_km": route.distance_km,
                    "duration_minutes": route.duration_minutes,
                    "route_geometry": route_geometry,
                }
            )

            computed += 1

            # Batch insert for performance
            if len(batch) >= batch_size:
                for entry in batch:
                    await db.upsert_distance_matrix(**entry)
                batch = []

                # Progress update
                progress = (computed / total_pairs) * 100
                elapsed = time.time() - start_time
                rate = computed / elapsed if elapsed > 0 else 0
                eta = (total_pairs - computed) / rate if rate > 0 else 0
                logger.info(
                    f"Progress: {computed}/{total_pairs} ({progress:.1f}%) - "
                    f"{rate:.1f} routes/sec - ETA: {eta/60:.1f} min"
                )

            # Small delay to avoid overwhelming OSRM
            if router.use_osrm:
                await asyncio.sleep(0.01)  # 10ms delay between requests

        # Log progress after each hospital
        logger.info(
            f"Completed routes from {from_hospital['name']} ({i+1}/{len(hospitals)})"
        )

    # Insert remaining batch
    if batch:
        for entry in batch:
            await db.upsert_distance_matrix(**entry)

    elapsed = time.time() - start_time
    logger.info(f"Completed in {elapsed:.1f} seconds ({elapsed/60:.1f} minutes)")
    logger.info(f"Average time per route: {(elapsed/computed)*1000:.1f}ms")

    return computed


async def export_to_json(db: AirMedSimDatabase, output_path: str) -> int:
    """
    Export distance matrix from database to JSON file.

    Args:
        db: Database instance
        output_path: Path to output JSON file

    Returns:
        Number of routes exported
    """
    logger.info("Exporting distance matrix to JSON...")

    # Query all routes from database
    query = """
        SELECT from_hospital_id, to_hospital_id, distance_km,
               duration_minutes, route_geometry
        FROM distance_matrix
        ORDER BY from_hospital_id, to_hospital_id
    """

    async with db.engine.begin() as conn:
        result = await conn.execute(text(query))
        rows = result.fetchall()

    if not rows:
        logger.warning("No routes found in database to export")
        return 0

    # Build nested dictionary structure: {from_id: {to_id: route_data}}
    matrix: Dict[str, Dict[str, Any]] = {}
    for row in rows:
        from_id = row[0]
        to_id = row[1]

        if from_id not in matrix:
            matrix[from_id] = {}

        matrix[from_id][to_id] = {
            "distance_km": float(row[2]),
            "duration_minutes": float(row[3]),
            "geometry": row[4],  # Already in GeoJSON format
        }

    # Write to JSON file
    with open(output_path, "w") as f:
        json.dump(matrix, f, indent=2)

    logger.info(f"Exported {len(rows)} routes to {output_path}")
    return len(rows)


async def main():
    """Main execution."""
    # Get database URL from environment
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        logger.error("DATABASE_URL environment variable not set")
        return 1

    # Get OSRM host
    osrm_host = os.environ.get("OSRM_URL", "http://localhost:9001")
    logger.info(f"Using OSRM at {osrm_host}")

    try:
        # Initialize database
        db = AirMedSimDatabase(database_url)
        logger.info("Connected to database")

        # Precompute matrix
        computed = await precompute_matrix(db, osrm_host=osrm_host, use_osrm=True)
        logger.info(f"Successfully precomputed {computed} routes")

        # Verify storage
        total = await db.get_distance_matrix_count()
        logger.info(f"Database now contains {total} precomputed routes")

        # Export to JSON file for fast loading
        json_path = Path(__file__).parent.parent / "data" / "distance_matrix.json"
        exported = await export_to_json(db, str(json_path))
        logger.info(f"Exported {exported} routes to {json_path}")

        await db.close()
        return 0

    except Exception as e:
        logger.error(f"Error: {e}")
        import traceback

        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))

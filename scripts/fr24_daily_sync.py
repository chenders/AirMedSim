#!/usr/bin/env python3
"""
Daily sync of recent flight data from FlightRadar24 API.

This script should be run daily to keep flight data current.
It syncs the last 14 days of data for all active aircraft.

Usage:
    # Run daily sync
    poetry run python scripts/fr24_daily_sync.py

    # Sync specific number of days
    poetry run python scripts/fr24_daily_sync.py --days 7

    # Run as cron job (add to crontab):
    # 0 6 * * * cd /path/to/AirMedSim && poetry run python scripts/fr24_daily_sync.py
"""

import argparse
import asyncio
import logging
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root / "src"))

from airmedsim.data.database import AirMedSimDatabase
from airmedsim.data.fr24.api_client import FR24APIClient
from airmedsim.data.fr24.data_models import FlightDiscovery, FlightLog, FR24Config
from airmedsim.data.fr24.sync_service import SyncService

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


async def run_daily_sync(
    days: int,
    database_url: str | None,
) -> dict[str, int]:
    """
    Run daily sync for recent flights.

    Args:
        days: Number of days to sync
        database_url: Database connection URL

    Returns:
        Dictionary with sync statistics
    """
    config = FR24Config()

    if not config.api_key:
        logger.error("FR24_API_KEY_PRODUCTION not set. Cannot proceed.")
        return {"error": 1}

    db = AirMedSimDatabase(database_url)
    client = FR24APIClient(config)
    sync_service = SyncService(client=client, config=config)

    stats = {
        "aircraft_processed": 0,
        "flights_discovered": 0,
        "tracks_downloaded": 0,
        "errors": 0,
    }

    try:
        # Get all active aircraft
        registrations = await db.fr24.get_fleet_registrations()

        if not registrations:
            logger.warning("No aircraft found in fleet. Run fr24_load_fleet.py first.")
            return stats

        logger.info(f"Daily sync for {len(registrations)} aircraft, last {days} days")

        to_date = datetime.now(timezone.utc)
        from_date = to_date - timedelta(days=days)

        # Set up callbacks
        async def on_discovery(discovery: FlightDiscovery) -> None:
            await db.fr24.upsert_flight_discovery(
                fr24_id=discovery.fr24_id,
                n_number=discovery.n_number,
                callsign=discovery.callsign,
                departure_time=discovery.departure_time,
                arrival_time=discovery.arrival_time,
                origin_airport=discovery.origin_airport,
                destination_airport=discovery.destination_airport,
                flight_duration_minutes=discovery.flight_duration_minutes,
            )
            stats["flights_discovered"] += 1

        async def on_track(flight_log: FlightLog) -> None:
            positions = [p.to_dict() for p in flight_log.positions]
            await db.fr24.save_flight_log(
                fr24_id=flight_log.fr24_id,
                n_number=flight_log.n_number,
                departure_time=flight_log.departure_time,
                arrival_time=flight_log.arrival_time,
                flight_duration_minutes=flight_log.flight_duration_minutes,
                departure_airport=flight_log.departure_airport,
                arrival_airport=flight_log.arrival_airport,
                callsign=flight_log.callsign,
                max_altitude_ft=flight_log.max_altitude_ft,
                min_altitude_ft=flight_log.min_altitude_ft,
                avg_altitude_ft=flight_log.avg_altitude_ft,
                total_distance_nm=flight_log.total_distance_nm,
                route_geometry=flight_log.route_geometry,
                raw_data=flight_log.raw_data,
                positions=positions,
            )
            await db.fr24.mark_track_downloaded(
                fr24_id=flight_log.fr24_id,
                positions_count=len(positions),
            )
            stats["tracks_downloaded"] += 1

        sync_service.set_discovery_callback(on_discovery)
        sync_service.set_track_callback(on_track)

        # Run discovery
        logger.info("Phase 1: Discovering recent flights...")
        discoveries = await sync_service.discover_flights(
            registrations=registrations,
            from_date=from_date,
            to_date=to_date,
            delay_between_aircraft=5.0,
        )
        stats["aircraft_processed"] = len(registrations)

        # Filter to only new discoveries (not already downloaded)
        pending = await db.fr24.get_pending_downloads(limit=10000)
        pending_ids = {p["fr24_id"] for p in pending}
        new_discoveries = [d for d in discoveries if d.fr24_id in pending_ids]

        logger.info(
            f"Found {len(discoveries)} total flights, "
            f"{len(new_discoveries)} need track download"
        )

        # Download tracks for new flights only
        if new_discoveries:
            logger.info("Phase 2: Downloading tracks for new flights...")
            # Rate limiter handles timing (2.5s min), 0.5s buffer = ~3s between requests
            await sync_service.download_tracks(
                discoveries=new_discoveries,
                delay_between_downloads=0.5,
            )

        # Get final stats from sync service
        service_status = sync_service.get_status()
        stats["errors"] = len(service_status.errors)

        # Log summary
        db_stats = await db.fr24.get_sync_stats()
        logger.info("Daily sync complete:")
        logger.info(f"  Aircraft processed: {stats['aircraft_processed']}")
        logger.info(f"  Flights discovered: {stats['flights_discovered']}")
        logger.info(f"  Tracks downloaded: {stats['tracks_downloaded']}")
        logger.info(f"  Errors: {stats['errors']}")
        logger.info(f"  Total flight logs: {db_stats['total_flight_logs']}")
        logger.info(f"  Total positions: {db_stats['total_positions']}")

        return stats

    finally:
        await client.close()
        await sync_service.close()
        await db.close()


def main() -> None:
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Daily sync of recent flight data from FlightRadar24"
    )
    parser.add_argument(
        "--days",
        type=int,
        default=14,
        help="Number of days to sync (default: 14, FR24 API max)",
    )
    parser.add_argument(
        "--database-url",
        type=str,
        default=os.environ.get("DATABASE_URL"),
        help="Database URL (default: DATABASE_URL env var)",
    )

    args = parser.parse_args()

    if not args.database_url:
        logger.error("DATABASE_URL not set. Use --database-url or set env var.")
        sys.exit(1)

    stats = asyncio.run(
        run_daily_sync(
            days=args.days,
            database_url=args.database_url,
        )
    )

    if stats.get("error"):
        sys.exit(1)


if __name__ == "__main__":
    main()

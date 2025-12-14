#!/usr/bin/env python3
"""
Backfill historical flight data from FlightRadar24 API.

Usage:
    # Backfill 6 months for priority operators
    poetry run python scripts/fr24_backfill.py --months 6

    # Backfill specific operators
    poetry run python scripts/fr24_backfill.py --months 3 --operators "Air Evac Lifeteam" "PHI Air Medical"

    # Backfill specific aircraft
    poetry run python scripts/fr24_backfill.py --months 1 --aircraft N135AM N407AE

    # Phase 2 only (download tracks for discovered flights)
    poetry run python scripts/fr24_backfill.py --tracks-only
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

# Priority operators (largest fleets)
PRIORITY_OPERATORS = [
    "Air Evac Lifeteam",
    "PHI Air Medical",
    "REACH Air Medical",
    "STAT MedEvac",
]


async def run_backfill(
    months: int,
    operators: list[str] | None,
    aircraft: list[str] | None,
    tracks_only: bool,
    database_url: str | None,
) -> None:
    """
    Run the backfill process.

    Args:
        months: Number of months to backfill
        operators: Specific operators to backfill (None = priority operators)
        aircraft: Specific aircraft to backfill (overrides operators)
        tracks_only: Only download tracks for discovered flights
        database_url: Database connection URL
    """
    config = FR24Config()

    if not config.api_key:
        logger.error("FR24_API_KEY_PRODUCTION not set. Cannot proceed.")
        return

    db = AirMedSimDatabase(database_url)
    client = FR24APIClient(config)
    sync_service = SyncService(client=client, config=config)

    try:
        # Get aircraft registrations
        if aircraft:
            registrations = aircraft
            logger.info(f"Backfilling {len(registrations)} specific aircraft")
        else:
            if operators is None:
                operators = PRIORITY_OPERATORS
            logger.info(f"Backfilling operators: {operators}")
            registrations = await db.fr24.get_fleet_registrations(operators)

        if not registrations:
            logger.error("No aircraft found to backfill")
            return

        logger.info(f"Found {len(registrations)} aircraft to process")

        if tracks_only:
            # Phase 2 only: download tracks for pending discoveries
            await run_track_downloads(db, sync_service)
        else:
            # Full backfill: Phase 1 (discovery) + Phase 2 (track download)
            await run_full_backfill(db, sync_service, registrations, months)

        # Show final stats
        stats = await db.fr24.get_sync_stats()
        logger.info("Final statistics:")
        for key, value in stats.items():
            logger.info(f"  {key}: {value}")

    finally:
        await client.close()
        await sync_service.close()
        await db.close()


async def run_full_backfill(
    db: AirMedSimDatabase,
    sync_service: SyncService,
    registrations: list[str],
    months: int,
) -> None:
    """Run full backfill (discovery + track download)."""
    to_date = datetime.now(timezone.utc)
    from_date = to_date - timedelta(days=months * 30)

    logger.info(
        f"Starting backfill: {len(registrations)} aircraft, "
        f"{from_date.date()} to {to_date.date()}"
    )

    # Set up callbacks to save to database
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

    sync_service.set_discovery_callback(on_discovery)
    sync_service.set_track_callback(on_track)

    # Phase 1: Discovery
    logger.info("Phase 1: Discovering flights...")
    discoveries = await sync_service.discover_flights(
        registrations=registrations,
        from_date=from_date,
        to_date=to_date,
        delay_between_aircraft=5.0,
    )
    logger.info(f"Phase 1 complete: {len(discoveries)} flights discovered")

    # Phase 2: Download tracks
    logger.info("Phase 2: Downloading tracks...")
    flight_logs = await sync_service.download_tracks(
        discoveries=discoveries,
        delay_between_downloads=3.0,
    )
    logger.info(f"Phase 2 complete: {len(flight_logs)} tracks downloaded")


async def run_track_downloads(
    db: AirMedSimDatabase,
    sync_service: SyncService,
) -> None:
    """Download tracks for pending discoveries only."""
    logger.info("Getting pending track downloads...")

    pending = await db.fr24.get_pending_downloads(limit=1000)
    if not pending:
        logger.info("No pending downloads")
        return

    logger.info(f"Found {len(pending)} pending track downloads")

    # Convert to FlightDiscovery objects
    discoveries = [
        FlightDiscovery(
            fr24_id=p["fr24_id"],
            n_number=p["n_number"],
            callsign=p.get("callsign"),
            departure_time=p.get("departure_time"),
            arrival_time=p.get("arrival_time"),
            origin_airport=p.get("origin_airport"),
            destination_airport=p.get("destination_airport"),
            flight_duration_minutes=p.get("flight_duration_minutes"),
        )
        for p in pending
    ]

    # Set up callback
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

    sync_service.set_track_callback(on_track)

    # Download tracks
    flight_logs = await sync_service.download_tracks(
        discoveries=discoveries,
        delay_between_downloads=3.0,
    )
    logger.info(f"Downloaded {len(flight_logs)} tracks")


def main() -> None:
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Backfill historical flight data from FlightRadar24"
    )
    parser.add_argument(
        "--months",
        type=int,
        default=6,
        help="Number of months to backfill (default: 6)",
    )
    parser.add_argument(
        "--operators",
        nargs="+",
        help="Specific operators to backfill (default: priority operators)",
    )
    parser.add_argument(
        "--aircraft",
        nargs="+",
        help="Specific aircraft N-numbers to backfill (overrides --operators)",
    )
    parser.add_argument(
        "--tracks-only",
        action="store_true",
        help="Only download tracks for already-discovered flights",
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

    asyncio.run(
        run_backfill(
            months=args.months,
            operators=args.operators,
            aircraft=args.aircraft,
            tracks_only=args.tracks_only,
            database_url=args.database_url,
        )
    )


if __name__ == "__main__":
    main()

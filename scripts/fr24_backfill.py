#!/usr/bin/env python3
"""
Backfill historical flight data from FlightRadar24 API.

Usage:
    # Backfill using priority scoring (recommended)
    poetry run python scripts/fr24_backfill.py --by-priority --limit 50

    # Backfill 6 months for priority operators
    poetry run python scripts/fr24_backfill.py --months 6

    # Backfill specific operators
    poetry run python scripts/fr24_backfill.py --months 3 --operators "Air Evac Lifeteam" "PHI Air Medical"

    # Backfill specific aircraft
    poetry run python scripts/fr24_backfill.py --months 1 --aircraft N135AM N407AE

    # Skip low-priority aircraft
    poetry run python scripts/fr24_backfill.py --by-priority --min-priority 40

    # Phase 2 only (download tracks for discovered flights)
    poetry run python scripts/fr24_backfill.py --tracks-only

    # Recalculate all priorities based on sync history
    poetry run python scripts/fr24_backfill.py --recalculate-priority
"""

import argparse
import asyncio
import logging
import os
import sys
from collections import defaultdict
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
    by_priority: bool = False,
    limit: int = 100,
    min_priority: int = 0,
    recalculate_priority: bool = False,
    min_duration: float = 5.0,
) -> None:
    """
    Run the backfill process.

    Args:
        months: Number of months to backfill
        operators: Specific operators to backfill (None = priority operators)
        aircraft: Specific aircraft to backfill (overrides operators)
        tracks_only: Only download tracks for discovered flights
        database_url: Database connection URL
        by_priority: Use priority scoring to select aircraft
        limit: Maximum number of aircraft to process
        min_priority: Minimum priority score (skip lower)
        recalculate_priority: Just recalculate priorities, don't sync
        min_duration: Skip flights shorter than this (minutes) to save credits
    """
    config = FR24Config()

    if not config.api_key and not recalculate_priority:
        logger.error("FR24_API_KEY_PRODUCTION not set. Cannot proceed.")
        return

    db = AirMedSimDatabase(database_url)

    try:
        # Handle priority recalculation
        if recalculate_priority:
            logger.info("Recalculating all aircraft priorities...")
            results = await db.fr24.recalculate_all_priorities()

            # Show distribution
            buckets = defaultdict(int)
            for score in results.values():
                if score >= 80:
                    buckets["80-100 (high)"] += 1
                elif score >= 50:
                    buckets["50-79 (normal)"] += 1
                elif score >= 20:
                    buckets["20-49 (low)"] += 1
                else:
                    buckets["0-19 (skip)"] += 1

            logger.info(f"Recalculated {len(results)} aircraft priorities:")
            for bucket, count in sorted(buckets.items(), reverse=True):
                logger.info(f"  {bucket}: {count}")
            return

        client = FR24APIClient(config)
        sync_service = SyncService(client=client, config=config)

        try:
            # Get aircraft to process
            if aircraft:
                # Specific aircraft provided
                fleet = [{"n_number": n} for n in aircraft]
                logger.info(f"Backfilling {len(fleet)} specific aircraft")
            elif by_priority:
                # Use priority-based selection
                fleet = await db.fr24.get_fleet_by_priority(
                    operators=operators,
                    limit=limit,
                    min_priority=min_priority,
                    exclude_recently_synced_hours=24,
                )
                if fleet:
                    logger.info(
                        f"Selected {len(fleet)} aircraft by priority "
                        f"(scores {fleet[-1]['priority_score']}-{fleet[0]['priority_score']})"
                    )
                else:
                    logger.warning("No aircraft found matching priority criteria")
                    return
            else:
                # Legacy: get by operators
                if operators is None:
                    operators = PRIORITY_OPERATORS
                logger.info(f"Backfilling operators: {operators}")
                registrations = await db.fr24.get_fleet_registrations(operators)
                fleet = [{"n_number": n} for n in registrations]

            if not fleet:
                logger.error("No aircraft found to backfill")
                return

            registrations = [a["n_number"] for a in fleet]
            logger.info(f"Found {len(registrations)} aircraft to process")

            if tracks_only:
                # Phase 2 only: download tracks for pending discoveries
                await run_track_downloads(db, sync_service, min_duration)
            else:
                # Full backfill: Phase 1 (discovery) + Phase 2 (track download)
                await run_full_backfill_with_priority(
                    db, sync_service, fleet, months, by_priority
                )

            # Show final stats
            stats = await db.fr24.get_sync_stats()
            logger.info("Final statistics:")
            for key, value in stats.items():
                logger.info(f"  {key}: {value}")

        finally:
            await client.close()
            await sync_service.close()

    finally:
        await db.close()


async def run_full_backfill_with_priority(
    db: AirMedSimDatabase,
    sync_service: SyncService,
    fleet: list[dict],
    months: int,
    update_priority: bool = True,
) -> None:
    """
    Run full backfill with priority tracking.

    Processes aircraft one at a time and updates priority scores after each.
    """
    to_date = datetime.now(timezone.utc)
    from_date = to_date - timedelta(days=months * 30)

    logger.info(
        f"Starting backfill: {len(fleet)} aircraft, "
        f"{from_date.date()} to {to_date.date()}"
    )

    # Track discoveries per aircraft for priority updates
    aircraft_discoveries: dict[str, list[FlightDiscovery]] = defaultdict(list)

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
        # Track for priority update
        aircraft_discoveries[discovery.n_number].append(discovery)

    async def on_track(flight_log: FlightLog) -> None:
        # Get n_number - ALWAYS prefer discovery's n_number (track data may have callsign)
        n_number = None
        for n, discoveries in aircraft_discoveries.items():
            if any(d.fr24_id == flight_log.fr24_id for d in discoveries):
                n_number = n
                break
        if not n_number:
            # Fallback to track data only if not in discovery lookup
            n_number = flight_log.n_number

        if not n_number:
            logger.warning(f"Skipping track {flight_log.fr24_id}: no n_number found")
            return

        positions = [p.to_dict() for p in flight_log.positions]
        await db.fr24.save_flight_log(
            fr24_id=flight_log.fr24_id,
            n_number=n_number,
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

    total_discoveries = 0
    total_tracks = 0

    # Process each aircraft individually for priority tracking
    for i, aircraft in enumerate(fleet):
        n_number = aircraft["n_number"]
        priority = aircraft.get("priority_score", "?")

        logger.info(
            f"[{i+1}/{len(fleet)}] Processing {n_number} (priority: {priority})"
        )

        # Clear tracking for this aircraft
        aircraft_discoveries[n_number] = []

        # Phase 1: Discovery for this aircraft
        discoveries = await sync_service.discover_flights(
            registrations=[n_number],
            from_date=from_date,
            to_date=to_date,
            delay_between_aircraft=0,  # No delay, single aircraft
        )

        flights_found = len(discoveries)
        total_discoveries += flights_found

        if flights_found > 0:
            # Find most recent flight
            most_recent = max(
                (d.departure_time for d in discoveries if d.departure_time),
                default=None,
            )

            logger.info(
                f"  {n_number}: Found {flights_found} flights, "
                f"most recent: {most_recent.date() if most_recent else 'unknown'}"
            )

            # Phase 2: Download tracks for this aircraft's discoveries
            # Rate limiter handles timing (2.5s min), 0.5s buffer = ~3s between requests
            flight_logs = await sync_service.download_tracks(
                discoveries=discoveries,
                delay_between_downloads=0.5,
            )
            total_tracks += len(flight_logs)

            # Update priority (boost for found flights)
            if update_priority:
                await db.fr24.update_aircraft_sync_status(
                    n_number=n_number,
                    flights_found_in_sync=flights_found,
                    most_recent_flight=most_recent,
                )
        else:
            logger.info(f"  {n_number}: No flights found")

            # Update priority (penalty for no flights)
            if update_priority:
                await db.fr24.update_aircraft_sync_status(
                    n_number=n_number,
                    flights_found_in_sync=0,
                    most_recent_flight=None,
                )

    logger.info(
        f"Backfill complete: {total_discoveries} flights discovered, "
        f"{total_tracks} tracks downloaded"
    )


async def run_full_backfill(
    db: AirMedSimDatabase,
    sync_service: SyncService,
    registrations: list[str],
    months: int,
) -> None:
    """Run full backfill (legacy, no priority tracking)."""
    fleet = [{"n_number": n} for n in registrations]
    await run_full_backfill_with_priority(
        db, sync_service, fleet, months, update_priority=False
    )


async def run_track_downloads(
    db: AirMedSimDatabase,
    sync_service: SyncService,
    min_duration_minutes: float = 5.0,
) -> None:
    """Download tracks for pending discoveries only.

    Args:
        db: Database connection
        sync_service: FR24 sync service
        min_duration_minutes: Skip flights shorter than this (saves credits on low-value tracks)
    """
    logger.info("Getting pending track downloads...")

    pending = await db.fr24.get_pending_downloads(limit=1000)
    if not pending:
        logger.info("No pending downloads")
        return

    logger.info(f"Found {len(pending)} pending track downloads")

    # Convert to FlightDiscovery objects
    all_discoveries = [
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

    # Filter out short flights (they have very few positions, waste credits)
    discoveries = [
        d
        for d in all_discoveries
        if d.flight_duration_minutes is None
        or d.flight_duration_minutes >= min_duration_minutes
    ]
    skipped = len(all_discoveries) - len(discoveries)
    if skipped > 0:
        credits_saved = skipped * 20
        logger.info(
            f"Skipping {skipped} flights under {min_duration_minutes} min "
            f"(saves ~{credits_saved} credits on low-value tracks)"
        )

    # Build lookup from fr24_id to n_number from pending discoveries
    fr24_to_n_number = {d.fr24_id: d.n_number for d in discoveries}

    # Set up callback
    async def on_track(flight_log: FlightLog) -> None:
        # Get n_number - ALWAYS prefer discovery's n_number (track data may have callsign)
        n_number = fr24_to_n_number.get(flight_log.fr24_id)
        if not n_number:
            # Fallback to track data only if not in discovery lookup
            n_number = flight_log.n_number

        if not n_number:
            logger.warning(f"Skipping track {flight_log.fr24_id}: no n_number found")
            return

        positions = [p.to_dict() for p in flight_log.positions]
        await db.fr24.save_flight_log(
            fr24_id=flight_log.fr24_id,
            n_number=n_number,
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
    # Rate limiter handles timing (2.5s min), 0.5s buffer = ~3s between requests
    flight_logs = await sync_service.download_tracks(
        discoveries=discoveries,
        delay_between_downloads=0.5,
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
        help="Specific operators to backfill (default: all if --by-priority)",
    )
    parser.add_argument(
        "--aircraft",
        nargs="+",
        help="Specific aircraft N-numbers to backfill (overrides other selection)",
    )
    parser.add_argument(
        "--tracks-only",
        action="store_true",
        help="Only download tracks for already-discovered flights",
    )
    parser.add_argument(
        "--by-priority",
        action="store_true",
        help="Select aircraft by priority score (recommended)",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=100,
        help="Maximum number of aircraft to process (default: 100)",
    )
    parser.add_argument(
        "--min-priority",
        type=int,
        default=0,
        help="Minimum priority score to process (default: 0)",
    )
    parser.add_argument(
        "--recalculate-priority",
        action="store_true",
        help="Recalculate all aircraft priorities (no API calls)",
    )
    parser.add_argument(
        "--min-duration",
        type=float,
        default=5.0,
        help="Skip flights shorter than this (minutes). Saves credits on low-value tracks (default: 5)",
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
            by_priority=args.by_priority,
            limit=args.limit,
            min_priority=args.min_priority,
            recalculate_priority=args.recalculate_priority,
            min_duration=args.min_duration,
        )
    )


if __name__ == "__main__":
    main()

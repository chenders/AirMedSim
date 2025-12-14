"""
FlightRadar24 Sync Service

Orchestrates the two-phase sync process:
1. Discovery: Find flights via flight-summary API
2. Download: Get complete tracks for discovered flights
"""

import asyncio
import json
import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Optional

from .api_client import (
    FR24APIClient,
    FR24CreditsExhaustedError,
    FR24RateLimitError,
)
from .data_models import FlightDiscovery, FlightLog, FR24Config, SyncStatus

logger = logging.getLogger(__name__)


class SyncService:
    """
    Service to sync flight data from FlightRadar24.

    Two-phase approach:
    1. Discovery: Query flight-summary to find flights for each aircraft
    2. Download: Get complete tracks for discovered flights
    """

    # Priority operators (largest fleets first)
    PRIORITY_OPERATORS = [
        "Air Evac Lifeteam",
        "PHI Air Medical",
        "REACH Air Medical",
        "STAT MedEvac",
    ]

    def __init__(
        self,
        client: Optional[FR24APIClient] = None,
        config: Optional[FR24Config] = None,
        checkpoint_dir: Optional[Path] = None,
    ):
        self.client = client
        self.config = config or FR24Config()
        self.checkpoint_dir = checkpoint_dir or Path("data/fr24_checkpoints")
        self.checkpoint_dir.mkdir(parents=True, exist_ok=True)

        self._status = SyncStatus()
        self._on_discovery: Optional[Callable[[FlightDiscovery], Any]] = None
        self._on_track_download: Optional[Callable[[FlightLog], Any]] = None

    async def get_client(self) -> FR24APIClient:
        """Get or create API client."""
        if self.client is None:
            self.client = FR24APIClient(self.config)
        return self.client

    async def close(self) -> None:
        """Close connections."""
        if self.client:
            await self.client.close()

    def set_discovery_callback(
        self, callback: Callable[[FlightDiscovery], Any]
    ) -> None:
        """Set callback for when a flight is discovered."""
        self._on_discovery = callback

    def set_track_callback(self, callback: Callable[[FlightLog], Any]) -> None:
        """Set callback for when a track is downloaded."""
        self._on_track_download = callback

    async def discover_flights(
        self,
        registrations: list[str],
        from_date: datetime,
        to_date: datetime,
        delay_between_aircraft: float = 5.0,
    ) -> list[FlightDiscovery]:
        """
        Discover flights for multiple aircraft registrations.

        Args:
            registrations: List of N-numbers to query
            from_date: Start date
            to_date: End date
            delay_between_aircraft: Seconds to wait between aircraft queries

        Returns:
            List of all discovered flights
        """
        client = await self.get_client()
        all_discoveries: list[FlightDiscovery] = []

        self._status.total_aircraft = len(registrations)
        self._status.processed_aircraft = 0
        self._status.current_month_start = from_date
        self._status.current_month_end = to_date

        for registration in registrations:
            try:
                # Query in 14-day windows (API limit)
                discoveries = await self._discover_for_registration(
                    client, registration, from_date, to_date
                )
                all_discoveries.extend(discoveries)

                self._status.processed_aircraft += 1
                self._status.total_flights_discovered += len(discoveries)

                logger.info(
                    f"Progress: {self._status.processed_aircraft}/{self._status.total_aircraft} "
                    f"aircraft, {self._status.total_flights_discovered} flights discovered"
                )

                # Delay between aircraft
                await asyncio.sleep(delay_between_aircraft)

            except FR24CreditsExhaustedError:
                logger.error("Credits exhausted - stopping discovery")
                self._status.errors.append("Credits exhausted")
                break
            except FR24RateLimitError as e:
                logger.warning(f"Rate limit for {registration}: {e}")
                self._status.errors.append(f"Rate limit: {registration}")
                await asyncio.sleep(60)
            except Exception as e:
                logger.error(f"Error discovering flights for {registration}: {e}")
                self._status.errors.append(f"{registration}: {str(e)[:50]}")

        self._status.last_sync_at = datetime.now(timezone.utc)
        return all_discoveries

    async def _discover_for_registration(
        self,
        client: FR24APIClient,
        registration: str,
        from_date: datetime,
        to_date: datetime,
    ) -> list[FlightDiscovery]:
        """Discover flights for a single registration in 14-day windows."""
        discoveries: list[FlightDiscovery] = []
        current_start = from_date

        while current_start < to_date:
            # Calculate window end (max 14 days)
            window_end = min(current_start + timedelta(days=14), to_date)

            try:
                page = 1
                while True:
                    flights = await client.get_flight_summary(
                        registration=registration,
                        from_date=current_start,
                        to_date=window_end,
                        page=page,
                        limit=100,
                    )

                    if not flights:
                        break

                    for flight in flights:
                        discoveries.append(flight)
                        if self._on_discovery:
                            await self._call_callback(self._on_discovery, flight)

                    if len(flights) < 100:
                        break

                    page += 1

            except FR24RateLimitError:
                raise
            except Exception as e:
                logger.warning(
                    f"Error in window {current_start.date()} to {window_end.date()}: {e}"
                )

            current_start = window_end

        return discoveries

    async def download_tracks(
        self,
        discoveries: list[FlightDiscovery],
        delay_between_downloads: float = 3.0,
    ) -> list[FlightLog]:
        """
        Download complete tracks for discovered flights.

        Args:
            discoveries: List of discovered flights to download
            delay_between_downloads: Seconds between downloads

        Returns:
            List of downloaded flight logs
        """
        client = await self.get_client()
        flight_logs: list[FlightLog] = []

        self._status.pending_track_downloads = len(discoveries)

        for discovery in discoveries:
            if discovery.track_downloaded:
                continue

            try:
                flight_log = await client.get_flight_track(discovery.fr24_id)

                if flight_log:
                    flight_logs.append(flight_log)
                    self._status.total_tracks_downloaded += 1

                    if self._on_track_download:
                        await self._call_callback(self._on_track_download, flight_log)

                    logger.info(
                        f"Downloaded track for {discovery.fr24_id}: "
                        f"{len(flight_log.positions)} positions"
                    )

                self._status.pending_track_downloads -= 1
                await asyncio.sleep(delay_between_downloads)

            except FR24CreditsExhaustedError:
                logger.error("Credits exhausted - stopping downloads")
                self._status.errors.append("Credits exhausted during download")
                break
            except FR24RateLimitError as e:
                logger.warning(f"Rate limit during track download: {e}")
                self._status.errors.append(f"Rate limit: {discovery.fr24_id}")
                await asyncio.sleep(60)
            except Exception as e:
                logger.error(f"Error downloading track {discovery.fr24_id}: {e}")
                self._status.errors.append(f"{discovery.fr24_id}: {str(e)[:50]}")

        self._status.last_sync_at = datetime.now(timezone.utc)
        return flight_logs

    async def _call_callback(self, callback: Callable, data: Any) -> None:
        """Call a callback function, handling async and sync callbacks."""
        try:
            result = callback(data)
            if asyncio.iscoroutine(result):
                await result
        except Exception as e:
            logger.warning(f"Callback error: {e}")

    def get_status(self) -> SyncStatus:
        """Get current sync status."""
        return self._status

    # Checkpoint management

    def _get_checkpoint_path(self, name: str) -> Path:
        """Get path for a checkpoint file."""
        return self.checkpoint_dir / f"{name}.json"

    def save_checkpoint(self, name: str, data: dict[str, Any]) -> None:
        """Save checkpoint data to disk."""
        path = self._get_checkpoint_path(name)
        data["saved_at"] = datetime.now(timezone.utc).isoformat()
        with open(path, "w") as f:
            json.dump(data, f, indent=2, default=str)
        logger.info(f"Saved checkpoint: {path}")

    def load_checkpoint(self, name: str) -> Optional[dict[str, Any]]:
        """Load checkpoint data from disk."""
        path = self._get_checkpoint_path(name)
        if path.exists():
            with open(path, "r") as f:
                data = json.load(f)
            logger.info(f"Loaded checkpoint: {path}")
            return data
        return None

    def clear_checkpoint(self, name: str) -> None:
        """Clear a checkpoint file."""
        path = self._get_checkpoint_path(name)
        if path.exists():
            path.unlink()
            logger.info(f"Cleared checkpoint: {path}")


async def run_backfill(
    registrations: list[str],
    months: int = 6,
    config: Optional[FR24Config] = None,
    on_discovery: Optional[Callable[[FlightDiscovery], Any]] = None,
    on_track: Optional[Callable[[FlightLog], Any]] = None,
) -> tuple[list[FlightDiscovery], list[FlightLog]]:
    """
    Run a complete backfill for a list of aircraft.

    Args:
        registrations: List of N-numbers to backfill
        months: Number of months to backfill
        config: FR24 configuration
        on_discovery: Callback for each discovered flight
        on_track: Callback for each downloaded track

    Returns:
        Tuple of (discoveries, flight_logs)
    """
    service = SyncService(config=config)

    if on_discovery:
        service.set_discovery_callback(on_discovery)
    if on_track:
        service.set_track_callback(on_track)

    try:
        # Calculate date range
        to_date = datetime.now(timezone.utc)
        from_date = to_date - timedelta(days=months * 30)

        logger.info(
            f"Starting backfill for {len(registrations)} aircraft "
            f"from {from_date.date()} to {to_date.date()}"
        )

        # Phase 1: Discover flights
        discoveries = await service.discover_flights(
            registrations=registrations,
            from_date=from_date,
            to_date=to_date,
        )

        logger.info(f"Discovery complete: {len(discoveries)} flights found")

        # Phase 2: Download tracks
        flight_logs = await service.download_tracks(discoveries)

        logger.info(f"Download complete: {len(flight_logs)} tracks downloaded")

        return discoveries, flight_logs

    finally:
        await service.close()


async def run_daily_sync(
    registrations: list[str],
    days: int = 14,
    config: Optional[FR24Config] = None,
    on_discovery: Optional[Callable[[FlightDiscovery], Any]] = None,
    on_track: Optional[Callable[[FlightLog], Any]] = None,
) -> tuple[list[FlightDiscovery], list[FlightLog]]:
    """
    Run daily sync for recent flights.

    Args:
        registrations: List of N-numbers to sync
        days: Number of days to look back
        config: FR24 configuration
        on_discovery: Callback for each discovered flight
        on_track: Callback for each downloaded track

    Returns:
        Tuple of (discoveries, flight_logs)
    """
    service = SyncService(config=config)

    if on_discovery:
        service.set_discovery_callback(on_discovery)
    if on_track:
        service.set_track_callback(on_track)

    try:
        to_date = datetime.now(timezone.utc)
        from_date = to_date - timedelta(days=days)

        logger.info(
            f"Starting daily sync for {len(registrations)} aircraft "
            f"from {from_date.date()} to {to_date.date()}"
        )

        discoveries = await service.discover_flights(
            registrations=registrations,
            from_date=from_date,
            to_date=to_date,
        )

        flight_logs = await service.download_tracks(discoveries)

        return discoveries, flight_logs

    finally:
        await service.close()

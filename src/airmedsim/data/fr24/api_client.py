"""
FlightRadar24 API Client

Async HTTP client for FlightRadar24 API with:
- Rate limiting
- Credit tracking
- Retry with exponential backoff
- Response caching
"""

import logging
from datetime import datetime, timezone
from typing import Any, Optional

import aiohttp
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from .credit_manager import CreditManager
from .data_models import (
    FlightDiscovery,
    FlightLog,
    FlightPosition,
    FR24Config,
)
from .rate_limiter import FR24RateLimiter

logger = logging.getLogger(__name__)


class FR24APIError(Exception):
    """Base exception for FR24 API errors."""

    pass


class FR24RateLimitError(FR24APIError):
    """Rate limit exceeded error."""

    pass


class FR24CreditsExhaustedError(FR24APIError):
    """Monthly credits exhausted error."""

    pass


class FR24APIClient:
    """
    Async client for FlightRadar24 API.

    Handles:
    - Flight summary lookups (discover flights by registration)
    - Flight track downloads (get complete GPS track for a flight)
    """

    def __init__(self, config: Optional[FR24Config] = None):
        self.config = config or FR24Config()
        self.rate_limiter = FR24RateLimiter(self.config)
        self.credit_manager = CreditManager(self.config)
        self._session: Optional[aiohttp.ClientSession] = None

    @property
    def base_url(self) -> str:
        """Get API base URL."""
        return self.config.base_url

    @property
    def api_key(self) -> Optional[str]:
        """Get API key."""
        return self.config.api_key

    async def get_session(self) -> aiohttp.ClientSession:
        """Get or create aiohttp session."""
        if self._session is None or self._session.closed:
            headers = {
                "Accept": "application/json",
                "User-Agent": "AirMedSim/1.0",
            }
            if self.api_key:
                headers["Authorization"] = f"Bearer {self.api_key}"

            self._session = aiohttp.ClientSession(headers=headers)
        return self._session

    async def close(self) -> None:
        """Close all connections."""
        if self._session and not self._session.closed:
            await self._session.close()
        await self.rate_limiter.close()
        await self.credit_manager.close()

    @retry(
        retry=retry_if_exception_type(aiohttp.ClientError),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=30),
    )
    async def _make_request(
        self, endpoint: str, params: Optional[dict[str, Any]] = None
    ) -> dict[str, Any]:
        """
        Make an authenticated request to the FR24 API.

        Args:
            endpoint: API endpoint path (e.g., "/flight-summary/light")
            params: Query parameters

        Returns:
            JSON response data
        """
        session = await self.get_session()
        url = f"{self.base_url}{endpoint}"

        logger.debug(f"FR24 API request: {endpoint} params={params}")

        async with session.get(url, params=params) as response:
            if response.status == 429:
                await self.rate_limiter.record_rate_limit_error()
                raise FR24RateLimitError("Rate limit exceeded")

            if response.status == 402:
                raise FR24CreditsExhaustedError("Monthly credits exhausted")

            if response.status != 200:
                text = await response.text()
                raise FR24APIError(f"API error {response.status}: {text[:200]}")

            return await response.json()

    async def get_flight_summary(
        self,
        registration: str,
        from_date: datetime,
        to_date: datetime,
        page: int = 1,
        limit: int = 100,
    ) -> list[FlightDiscovery]:
        """
        Get flight summary for an aircraft registration.

        Note: FR24 API limits date range to 14 days max.

        Args:
            registration: Aircraft N-number (e.g., "N135AM")
            from_date: Start date for search
            to_date: End date for search (max 14 days from from_date)
            page: Page number for pagination
            limit: Results per page (max 100)

        Returns:
            List of FlightDiscovery objects
        """
        # Validate date range (14 days max)
        if (to_date - from_date).days > 14:
            raise ValueError("Date range cannot exceed 14 days")

        # Check rate limits and credits
        can_request, reason = await self.rate_limiter.can_make_request()
        if not can_request:
            raise FR24RateLimitError(reason)

        can_credit, credit_reason = await self.credit_manager.can_make_request(
            "flight_summary"
        )
        if not can_credit:
            raise FR24CreditsExhaustedError(credit_reason)

        # Acquire rate limit slot
        success, _msg = await self.rate_limiter.acquire()
        if not success:
            raise FR24RateLimitError("Failed to acquire rate limit slot")

        # Make the request
        params = {
            "registrations": registration,
            "flight_datetime_from": from_date.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "flight_datetime_to": to_date.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "page": page,
            "limit": limit,
        }

        try:
            response = await self._make_request("/flight-summary/light", params)

            # Record credit usage
            await self.credit_manager.record_usage("flight_summary")

            # Parse response
            flights = []
            data = response.get("data", [])
            for flight in data:
                discovery = self._parse_flight_summary(flight, registration)
                if discovery:
                    flights.append(discovery)

            logger.info(
                f"Found {len(flights)} flights for {registration} "
                f"({from_date.date()} to {to_date.date()})"
            )
            return flights

        except FR24RateLimitError:
            raise
        except Exception as e:
            logger.error(f"Error fetching flight summary: {e}")
            raise

    def _parse_flight_summary(
        self, data: dict[str, Any], registration: str
    ) -> Optional[FlightDiscovery]:
        """Parse flight summary response into FlightDiscovery."""
        try:
            fr24_id = data.get("id") or data.get("flight_id")
            if not fr24_id:
                return None

            departure_time = None
            arrival_time = None

            if data.get("departure_time"):
                departure_time = datetime.fromisoformat(
                    data["departure_time"].replace("Z", "+00:00")
                )
            if data.get("arrival_time"):
                arrival_time = datetime.fromisoformat(
                    data["arrival_time"].replace("Z", "+00:00")
                )

            duration = None
            if departure_time and arrival_time:
                duration = (arrival_time - departure_time).total_seconds() / 60

            return FlightDiscovery(
                fr24_id=str(fr24_id),
                n_number=registration,
                callsign=data.get("callsign"),
                aircraft_type_code=data.get("aircraft_type"),
                hex_code=data.get("hex"),
                departure_time=departure_time,
                arrival_time=arrival_time,
                origin_airport=data.get("origin"),
                destination_airport=data.get("destination"),
                flight_duration_minutes=duration,
                discovered_at=datetime.now(timezone.utc),
            )
        except Exception as e:
            logger.warning(f"Error parsing flight summary: {e}")
            return None

    async def get_flight_track(self, fr24_id: str) -> Optional[FlightLog]:
        """
        Get complete flight track for a flight.

        Args:
            fr24_id: FlightRadar24 flight identifier

        Returns:
            FlightLog with positions, or None if not found
        """
        # Check rate limits and credits
        can_request, reason = await self.rate_limiter.can_make_request()
        if not can_request:
            raise FR24RateLimitError(reason)

        can_credit, credit_reason = await self.credit_manager.can_make_request(
            "flight_tracks"
        )
        if not can_credit:
            raise FR24CreditsExhaustedError(credit_reason)

        # Acquire rate limit slot
        success, _msg = await self.rate_limiter.acquire()
        if not success:
            raise FR24RateLimitError("Failed to acquire rate limit slot")

        # Make the request
        params = {"flight_id": fr24_id}

        try:
            response = await self._make_request("/flight-tracks", params)

            # Record credit usage
            await self.credit_manager.record_usage("flight_tracks")

            # Parse response
            flight_log = self._parse_flight_track(response, fr24_id)

            if flight_log:
                logger.info(
                    f"Downloaded track for {fr24_id}: "
                    f"{len(flight_log.positions)} positions"
                )
            return flight_log

        except FR24RateLimitError:
            raise
        except Exception as e:
            logger.error(f"Error fetching flight track: {e}")
            raise

    def _parse_flight_track(
        self, data: dict[str, Any], fr24_id: str
    ) -> Optional[FlightLog]:
        """Parse flight track response into FlightLog."""
        try:
            # Extract flight data
            flight_data = data.get("data", {})
            if not flight_data:
                return None

            registration = flight_data.get("registration", "")
            callsign = flight_data.get("callsign")

            # Parse positions
            positions = []
            trail = flight_data.get("trail", [])

            for point in trail:
                try:
                    timestamp = datetime.fromtimestamp(
                        point.get("ts", 0), tz=timezone.utc
                    )
                    position = FlightPosition(
                        timestamp=timestamp,
                        latitude=float(point.get("lat", 0)),
                        longitude=float(point.get("lng", 0)),
                        altitude_ft=point.get("alt"),
                        ground_speed_kts=point.get("spd"),
                        heading=point.get("hd"),
                        vertical_speed_fpm=point.get("vs"),
                        on_ground=point.get("gnd", False),
                    )
                    positions.append(position)
                except Exception as e:
                    logger.warning(f"Error parsing position: {e}")
                    continue

            if not positions:
                return None

            # Sort positions by timestamp
            positions.sort(key=lambda p: p.timestamp)

            # Create flight log
            departure_time = positions[0].timestamp
            arrival_time = positions[-1].timestamp
            duration = (arrival_time - departure_time).total_seconds() / 60

            flight_log = FlightLog(
                fr24_id=fr24_id,
                n_number=registration,
                callsign=callsign,
                departure_time=departure_time,
                arrival_time=arrival_time,
                flight_duration_minutes=duration,
                departure_airport=flight_data.get("origin"),
                arrival_airport=flight_data.get("destination"),
                positions=positions,
                raw_data=flight_data,
            )

            # Calculate statistics
            flight_log.calculate_statistics()
            flight_log.route_geometry = flight_log.to_geojson_linestring()

            return flight_log

        except Exception as e:
            logger.error(f"Error parsing flight track: {e}")
            return None

    async def get_usage_stats(self) -> dict[str, Any]:
        """Get combined rate limit and credit usage statistics."""
        rate_stats = await self.rate_limiter.get_usage_stats()
        credit_stats = await self.credit_manager.get_detailed_stats()

        return {
            "rate_limits": rate_stats,
            "credits": credit_stats,
        }


async def create_client(config: Optional[FR24Config] = None) -> FR24APIClient:
    """Factory function to create an FR24 API client."""
    return FR24APIClient(config)

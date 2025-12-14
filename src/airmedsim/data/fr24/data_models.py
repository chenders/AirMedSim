"""
Pydantic data models for FlightRadar24 API integration.

These models represent:
- Air ambulance fleet metadata
- Flight discoveries from FR24 API
- Complete flight logs with tracks
- Individual position points
"""

from datetime import datetime
from typing import Any, Optional
from enum import Enum

from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings


class FR24Environment(str, Enum):
    """FlightRadar24 API environments."""

    SANDBOX = "sandbox"
    PRODUCTION = "production"


class FR24Config(BaseSettings):
    """Configuration for FlightRadar24 API."""

    FR24_API_KEY_SANDBOX: Optional[str] = None
    FR24_API_KEY_PRODUCTION: Optional[str] = None
    FR24_API_ENVIRONMENT: str = "production"
    FR24_MONTHLY_CREDIT_LIMIT: int = 666000
    REDIS_URL: str = "redis://localhost:6380"

    @property
    def api_key(self) -> Optional[str]:
        """Get the active API key based on environment."""
        if self.FR24_API_ENVIRONMENT == "sandbox":
            key = self.FR24_API_KEY_SANDBOX
        else:
            key = self.FR24_API_KEY_PRODUCTION

        # Handle prefixed key format (prefix|actual_token)
        if key and "|" in key:
            return key.split("|")[1]
        return key

    @property
    def base_url(self) -> str:
        """Get API base URL based on environment."""
        if self.FR24_API_ENVIRONMENT == "sandbox":
            return "https://fr24api.flightradar24.com/api/sandbox"
        return "https://fr24api.flightradar24.com/api"

    model_config = {"env_file": ".env", "case_sensitive": True, "extra": "ignore"}


class AirAmbulanceFleet(BaseModel):
    """Model for air ambulance aircraft in the fleet."""

    id: Optional[int] = None
    n_number: str = Field(..., description="FAA registration number (e.g., N135AM)")
    aircraft_type: Optional[str] = Field(None, description="Helicopter or Fixed-Wing")
    make: Optional[str] = Field(None, description="Aircraft manufacturer")
    model: Optional[str] = Field(None, description="Aircraft model")
    cruise_speed_kts: Optional[int] = Field(None, description="Cruise speed in knots")
    range_nm: Optional[int] = Field(None, description="Range in nautical miles")
    patient_capacity: Optional[int] = Field(None, description="Number of patients")
    patient_type_limitations: Optional[str] = Field(
        None, description="Adult/Pediatric/Neonatal"
    )
    base_location: Optional[str] = Field(None, description="Base address")
    city: Optional[str] = Field(None, description="Base city")
    state: Optional[str] = Field(None, description="Base state (2-letter)")
    operator: Optional[str] = Field(None, description="Operating company")
    parent_company: Optional[str] = Field(None, description="Parent corporation")
    hospitals_served: Optional[str] = Field(None, description="Hospital network")
    callsign: Optional[str] = Field(None, description="Radio callsign")
    year_manufactured: Optional[int] = Field(None, description="Year built")
    camts_accredited: bool = Field(
        default=False, description="CAMTS certification status"
    )
    notes: Optional[str] = Field(None, description="Additional notes")
    is_active: bool = Field(default=True, description="Active in fleet")
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class FlightDiscovery(BaseModel):
    """Model for flights discovered via FR24 API, pending track download."""

    id: Optional[int] = None
    fr24_id: str = Field(..., description="FlightRadar24 flight identifier")
    n_number: str = Field(..., description="Aircraft registration")
    callsign: Optional[str] = None
    aircraft_type_code: Optional[str] = Field(None, description="ICAO type code")
    hex_code: Optional[str] = Field(None, description="ICAO hex code")
    departure_time: Optional[datetime] = None
    arrival_time: Optional[datetime] = None
    origin_airport: Optional[str] = Field(None, description="Origin ICAO code")
    destination_airport: Optional[str] = Field(
        None, description="Destination ICAO code"
    )
    flight_duration_minutes: Optional[float] = None
    discovered_at: Optional[datetime] = None
    track_downloaded: bool = Field(default=False, description="Track data retrieved")
    track_download_attempted_at: Optional[datetime] = None
    track_download_error: Optional[str] = None
    positions_count: int = Field(default=0, description="Number of positions")
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class FlightPosition(BaseModel):
    """Model for individual GPS track point from FR24."""

    id: Optional[int] = None
    flight_log_id: Optional[int] = None
    timestamp: datetime = Field(..., description="Position timestamp")
    latitude: float = Field(..., description="Latitude in degrees")
    longitude: float = Field(..., description="Longitude in degrees")
    altitude_ft: Optional[int] = Field(None, description="Altitude in feet")
    ground_speed_kts: Optional[float] = Field(None, description="Ground speed in knots")
    heading: Optional[int] = Field(None, description="Heading in degrees")
    vertical_speed_fpm: Optional[int] = Field(
        None, description="Vertical speed in ft/min"
    )
    on_ground: bool = Field(default=False, description="On ground flag")
    created_at: Optional[datetime] = None

    model_config = {"from_attributes": True}

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for database insertion."""
        return {
            "timestamp": self.timestamp,  # Keep as datetime for database
            "latitude": self.latitude,
            "longitude": self.longitude,
            "altitude_ft": self.altitude_ft,
            "ground_speed_kts": self.ground_speed_kts,
            "heading": self.heading,
            "vertical_speed_fpm": self.vertical_speed_fpm,
            "on_ground": self.on_ground,
        }


class FlightLog(BaseModel):
    """Model for complete flight log with summary statistics."""

    id: Optional[int] = None
    fr24_id: str = Field(..., description="FlightRadar24 flight identifier")
    n_number: str = Field(..., description="Aircraft registration")
    callsign: Optional[str] = None
    departure_time: datetime = Field(..., description="Departure timestamp")
    arrival_time: Optional[datetime] = None
    flight_duration_minutes: Optional[float] = None
    departure_airport: Optional[str] = None
    arrival_airport: Optional[str] = None
    max_altitude_ft: Optional[int] = None
    min_altitude_ft: Optional[int] = None
    avg_altitude_ft: Optional[float] = None
    total_distance_nm: Optional[float] = None
    route_geometry: Optional[dict[str, Any]] = Field(
        None, description="GeoJSON LineString"
    )
    data_source: str = Field(default="fr24_api")
    raw_data: Optional[dict[str, Any]] = None
    positions: list[FlightPosition] = Field(default_factory=list)
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = {"from_attributes": True}

    def calculate_statistics(self) -> None:
        """Calculate flight statistics from positions."""
        if not self.positions:
            return

        altitudes = [p.altitude_ft for p in self.positions if p.altitude_ft is not None]
        if altitudes:
            self.max_altitude_ft = max(altitudes)
            self.min_altitude_ft = min(altitudes)
            self.avg_altitude_ft = sum(altitudes) / len(altitudes)

        # Calculate duration if not set
        if (
            self.arrival_time
            and self.departure_time
            and not self.flight_duration_minutes
        ):
            delta = self.arrival_time - self.departure_time
            self.flight_duration_minutes = delta.total_seconds() / 60

    def to_geojson_linestring(self) -> Optional[dict[str, Any]]:
        """Convert positions to GeoJSON LineString."""
        if not self.positions:
            return None

        # Filter out invalid coordinates (0,0)
        coordinates = [
            [p.longitude, p.latitude, p.altitude_ft or 0]
            for p in self.positions
            if p.latitude != 0 and p.longitude != 0
        ]

        # Need at least 2 points for a valid LineString
        if len(coordinates) < 2:
            return None

        return {"type": "LineString", "coordinates": coordinates}


class FlightSummaryResponse(BaseModel):
    """Model for FR24 flight-summary API response."""

    fr24_id: str = Field(..., alias="id")
    registration: Optional[str] = None
    callsign: Optional[str] = None
    aircraft_type: Optional[str] = None
    origin: Optional[str] = None
    destination: Optional[str] = None
    departure_time: Optional[datetime] = None
    arrival_time: Optional[datetime] = None
    status: Optional[str] = None

    model_config = {"populate_by_name": True}


class FlightTrackResponse(BaseModel):
    """Model for FR24 flight-tracks API response."""

    fr24_id: str
    positions: list[FlightPosition] = Field(default_factory=list)

    model_config = {"populate_by_name": True}


class CreditUsageStats(BaseModel):
    """Model for credit usage statistics."""

    monthly_used: int = 0
    monthly_limit: int = 666000
    monthly_remaining: int = 666000
    monthly_percentage: float = 0.0
    daily_used: int = 0
    daily_average: float = 0.0
    projected_monthly: float = 0.0


class SyncStatus(BaseModel):
    """Model for sync operation status."""

    total_aircraft: int = 0
    processed_aircraft: int = 0
    total_flights_discovered: int = 0
    total_tracks_downloaded: int = 0
    pending_track_downloads: int = 0
    last_sync_at: Optional[datetime] = None
    current_month_start: Optional[datetime] = None
    current_month_end: Optional[datetime] = None
    errors: list[str] = Field(default_factory=list)

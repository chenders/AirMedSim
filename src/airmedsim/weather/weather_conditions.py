"""
Weather conditions and impact modeling for simulation.
"""

from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class PrecipitationType(Enum):
    """Types of precipitation."""

    NONE = "none"
    RAIN = "rain"
    SNOW = "snow"
    FREEZING_RAIN = "freezing_rain"
    SLEET = "sleet"


@dataclass
class WeatherConditions:
    """
    Weather conditions at a specific location and time.

    All fields use SI units unless otherwise noted.
    """

    timestamp: datetime
    latitude: float
    longitude: float

    # Temperature (Celsius)
    temperature: float | None = None
    dewpoint: float | None = None

    # Precipitation
    precipitation_type: PrecipitationType = PrecipitationType.NONE
    precipitation_probability: float | None = None  # 0-100%
    precipitation_amount: float | None = None  # mm/hour
    snowfall_amount: float | None = None  # mm/hour
    ice_accumulation: float | None = None  # mm

    # Visibility and ceiling (aviation)
    visibility: float | None = None  # meters
    ceiling_height: float | None = None  # meters AGL (Above Ground Level)
    sky_cover: float | None = None  # 0-100%

    # Wind
    wind_speed: float | None = None  # m/s
    wind_gust: float | None = None  # m/s
    wind_direction: float | None = None  # degrees

    @property
    def temperature_f(self) -> float | None:
        """Temperature in Fahrenheit (convenience property)."""
        if self.temperature is None:
            return None
        return self.temperature * 9 / 5 + 32

    @property
    def visibility_miles(self) -> float | None:
        """Visibility in statute miles (convenience property)."""
        if self.visibility is None:
            return None
        return self.visibility / 1609.34

    @property
    def wind_speed_mph(self) -> float | None:
        """Wind speed in mph (convenience property)."""
        if self.wind_speed is None:
            return None
        return self.wind_speed * 2.237

    def is_icing_conditions(self) -> bool:
        """
        Check if icing conditions exist.

        Icing occurs when:
        - Ice accumulation is present, OR
        - Temperature is between -20°C and 0°C with visible moisture (clouds/precip)
        """
        if self.ice_accumulation and self.ice_accumulation > 0:
            return True

        if self.temperature is None:
            return False

        # Icing risk in freezing temps with moisture
        if -20 <= self.temperature <= 0:
            has_moisture = (
                (self.sky_cover is not None and self.sky_cover > 50)
                or (
                    self.precipitation_probability is not None
                    and self.precipitation_probability > 30
                )
                or self.precipitation_type != PrecipitationType.NONE
            )
            return has_moisture

        return False

    def is_low_visibility(self, threshold_meters: float = 4828) -> bool:
        """
        Check if visibility is below threshold.

        Default threshold is 3 statute miles (4828 meters) for VFR flight.
        """
        if self.visibility is None:
            return False
        return self.visibility < threshold_meters

    def is_low_ceiling(self, threshold_meters: float = 304.8) -> bool:
        """
        Check if ceiling is below threshold.

        Default threshold is 1000 feet (304.8 meters) for VFR flight.
        """
        if self.ceiling_height is None:
            return False
        return self.ceiling_height < threshold_meters

    def is_high_wind(self, threshold_mps: float = 15.6) -> bool:
        """
        Check if wind is above safe threshold for helicopters.

        Default threshold is 30 knots (15.6 m/s).
        """
        wind = self.wind_gust if self.wind_gust else self.wind_speed
        if wind is None:
            return False
        return wind > threshold_mps

    def get_precipitation_type(self) -> PrecipitationType:
        """Determine precipitation type based on temperature and weather."""
        if self.precipitation_type != PrecipitationType.NONE:
            return self.precipitation_type

        # Infer from temperature if we have snowfall or precipitation
        if self.snowfall_amount and self.snowfall_amount > 0:
            return PrecipitationType.SNOW

        if self.temperature is not None and self.precipitation_probability:
            if self.precipitation_probability > 50:
                if self.temperature < -2:
                    return PrecipitationType.SNOW
                elif -2 <= self.temperature <= 0:
                    return PrecipitationType.FREEZING_RAIN
                else:
                    return PrecipitationType.RAIN

        return PrecipitationType.NONE


@dataclass
class WeatherImpact:
    """
    Weather impact on ambulance operations.

    Provides operational restrictions and travel time multipliers.
    """

    conditions: WeatherConditions

    # Air ambulance restrictions
    air_ambulance_restricted: bool = False
    air_restriction_reason: str | None = None

    # Ground ambulance travel time multiplier
    ground_travel_multiplier: float = 1.0

    @classmethod
    def from_conditions(
        cls,
        conditions: WeatherConditions,
        # Air ambulance thresholds
        icing_restricts_air: bool = True,
        visibility_threshold_m: float = 4828,  # 3 statute miles
        ceiling_threshold_m: float = 304.8,  # 1000 feet
        wind_threshold_mps: float = 15.6,  # 30 knots
        # Ground travel multipliers
        rain_multiplier: float = 1.15,
        snow_multiplier: float = 1.5,
        ice_multiplier: float = 2.0,
    ) -> "WeatherImpact":
        """
        Calculate weather impact from conditions.

        Args:
            conditions: Current weather conditions
            icing_restricts_air: Whether icing conditions restrict air ops
            visibility_threshold_m: Minimum visibility for air ops (meters)
            ceiling_threshold_m: Minimum ceiling for air ops (meters)
            wind_threshold_mps: Maximum wind for air ops (m/s)
            rain_multiplier: Travel time multiplier for rain
            snow_multiplier: Travel time multiplier for snow
            ice_multiplier: Travel time multiplier for ice

        Returns:
            WeatherImpact with calculated restrictions and multipliers
        """
        air_restricted = False
        restriction_reason = None

        # Check air ambulance restrictions
        if icing_restricts_air and conditions.is_icing_conditions():
            air_restricted = True
            restriction_reason = "Icing conditions"
        elif conditions.is_low_visibility(visibility_threshold_m):
            air_restricted = True
            restriction_reason = f"Visibility below {visibility_threshold_m}m"
        elif conditions.is_low_ceiling(ceiling_threshold_m):
            air_restricted = True
            restriction_reason = f"Ceiling below {ceiling_threshold_m}m"
        elif conditions.is_high_wind(wind_threshold_mps):
            air_restricted = True
            restriction_reason = f"Wind above {wind_threshold_mps} m/s"

        # Calculate ground travel multiplier
        precip_type = conditions.get_precipitation_type()
        multiplier = 1.0

        if precip_type == PrecipitationType.FREEZING_RAIN or (
            conditions.ice_accumulation and conditions.ice_accumulation > 0
        ):
            multiplier = ice_multiplier
        elif precip_type == PrecipitationType.SNOW:
            multiplier = snow_multiplier
        elif precip_type == PrecipitationType.RAIN:
            multiplier = rain_multiplier

        return cls(
            conditions=conditions,
            air_ambulance_restricted=air_restricted,
            air_restriction_reason=restriction_reason,
            ground_travel_multiplier=multiplier,
        )

    def __str__(self) -> str:
        """String representation of weather impact."""
        parts = []
        if self.air_ambulance_restricted:
            parts.append(f"Air Restricted ({self.air_restriction_reason})")
        if self.ground_travel_multiplier != 1.0:
            parts.append(f"Ground Multiplier: {self.ground_travel_multiplier}x")
        return ", ".join(parts) if parts else "No weather impact"

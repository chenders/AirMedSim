"""
Tests for weather module.
"""

from datetime import datetime, timezone
from unittest.mock import Mock, patch

from airmedsim.weather import (
    WeatherConditions,
    WeatherImpact,
    PrecipitationType,
    NOAAWeatherClient,
)


class TestWeatherConditions:
    """Tests for WeatherConditions data class."""

    def test_icing_conditions_with_ice_accumulation(self):
        """Test icing detection when ice accumulation is present."""
        conditions = WeatherConditions(
            timestamp=datetime.now(timezone.utc),
            latitude=46.5,
            longitude=-112.0,
            temperature=5.0,  # Above freezing
            ice_accumulation=0.5,  # But ice is accumulating
        )
        assert conditions.is_icing_conditions() is True

    def test_icing_conditions_with_freezing_temp_and_moisture(self):
        """Test icing detection with freezing temp and clouds."""
        conditions = WeatherConditions(
            timestamp=datetime.now(timezone.utc),
            latitude=46.5,
            longitude=-112.0,
            temperature=-5.0,  # Freezing
            sky_cover=80.0,  # Clouds
        )
        assert conditions.is_icing_conditions() is True

    def test_no_icing_without_moisture(self):
        """Test no icing when cold but no moisture."""
        conditions = WeatherConditions(
            timestamp=datetime.now(timezone.utc),
            latitude=46.5,
            longitude=-112.0,
            temperature=-5.0,  # Freezing
            sky_cover=10.0,  # Clear
            precipitation_probability=5.0,  # Low precip
        )
        assert conditions.is_icing_conditions() is False

    def test_low_visibility_detection(self):
        """Test low visibility detection."""
        conditions = WeatherConditions(
            timestamp=datetime.now(timezone.utc),
            latitude=46.5,
            longitude=-112.0,
            visibility=3000.0,  # 3km - below 3 statute miles
        )
        assert conditions.is_low_visibility() is True

    def test_good_visibility(self):
        """Test good visibility."""
        conditions = WeatherConditions(
            timestamp=datetime.now(timezone.utc),
            latitude=46.5,
            longitude=-112.0,
            visibility=10000.0,  # 10km - good visibility
        )
        assert conditions.is_low_visibility() is False

    def test_low_ceiling_detection(self):
        """Test low ceiling detection."""
        conditions = WeatherConditions(
            timestamp=datetime.now(timezone.utc),
            latitude=46.5,
            longitude=-112.0,
            ceiling_height=200.0,  # 200m - below 1000ft threshold
        )
        assert conditions.is_low_ceiling() is True

    def test_high_wind_detection(self):
        """Test high wind detection."""
        conditions = WeatherConditions(
            timestamp=datetime.now(timezone.utc),
            latitude=46.5,
            longitude=-112.0,
            wind_gust=20.0,  # 20 m/s - above 30 knot threshold
        )
        assert conditions.is_high_wind() is True

    def test_precipitation_type_inference_snow(self):
        """Test precipitation type inference for snow."""
        conditions = WeatherConditions(
            timestamp=datetime.now(timezone.utc),
            latitude=46.5,
            longitude=-112.0,
            temperature=-5.0,  # Below freezing
            precipitation_probability=80.0,
        )
        assert conditions.get_precipitation_type() == PrecipitationType.SNOW

    def test_precipitation_type_inference_rain(self):
        """Test precipitation type inference for rain."""
        conditions = WeatherConditions(
            timestamp=datetime.now(timezone.utc),
            latitude=46.5,
            longitude=-112.0,
            temperature=10.0,  # Above freezing
            precipitation_probability=80.0,
        )
        assert conditions.get_precipitation_type() == PrecipitationType.RAIN

    def test_precipitation_type_inference_freezing_rain(self):
        """Test precipitation type inference for freezing rain."""
        conditions = WeatherConditions(
            timestamp=datetime.now(timezone.utc),
            latitude=46.5,
            longitude=-112.0,
            temperature=-1.0,  # Just below freezing
            precipitation_probability=80.0,
        )
        assert conditions.get_precipitation_type() == PrecipitationType.FREEZING_RAIN


class TestWeatherImpact:
    """Tests for WeatherImpact calculations."""

    def test_air_restricted_by_icing(self):
        """Test air ambulance restriction due to icing."""
        conditions = WeatherConditions(
            timestamp=datetime.now(timezone.utc),
            latitude=46.5,
            longitude=-112.0,
            temperature=-5.0,
            ice_accumulation=0.5,
        )
        impact = WeatherImpact.from_conditions(conditions)

        assert impact.air_ambulance_restricted is True
        assert "Icing" in impact.air_restriction_reason
        assert impact.ground_travel_multiplier == 2.0  # Ice multiplier

    def test_air_restricted_by_visibility(self):
        """Test air ambulance restriction due to low visibility."""
        conditions = WeatherConditions(
            timestamp=datetime.now(timezone.utc),
            latitude=46.5,
            longitude=-112.0,
            visibility=3000.0,  # Below threshold
        )
        impact = WeatherImpact.from_conditions(conditions)

        assert impact.air_ambulance_restricted is True
        assert "Visibility" in impact.air_restriction_reason

    def test_air_restricted_by_ceiling(self):
        """Test air ambulance restriction due to low ceiling."""
        conditions = WeatherConditions(
            timestamp=datetime.now(timezone.utc),
            latitude=46.5,
            longitude=-112.0,
            ceiling_height=200.0,  # Below threshold
        )
        impact = WeatherImpact.from_conditions(conditions)

        assert impact.air_ambulance_restricted is True
        assert "Ceiling" in impact.air_restriction_reason

    def test_air_restricted_by_wind(self):
        """Test air ambulance restriction due to high wind."""
        conditions = WeatherConditions(
            timestamp=datetime.now(timezone.utc),
            latitude=46.5,
            longitude=-112.0,
            wind_gust=20.0,  # Above threshold
        )
        impact = WeatherImpact.from_conditions(conditions)

        assert impact.air_ambulance_restricted is True
        assert "Wind" in impact.air_restriction_reason

    def test_ground_multiplier_rain(self):
        """Test ground travel multiplier for rain."""
        conditions = WeatherConditions(
            timestamp=datetime.now(timezone.utc),
            latitude=46.5,
            longitude=-112.0,
            temperature=10.0,
            precipitation_probability=80.0,
        )
        impact = WeatherImpact.from_conditions(conditions, rain_multiplier=1.15)

        assert impact.air_ambulance_restricted is False
        assert impact.ground_travel_multiplier == 1.15

    def test_ground_multiplier_snow(self):
        """Test ground travel multiplier for snow."""
        conditions = WeatherConditions(
            timestamp=datetime.now(timezone.utc),
            latitude=46.5,
            longitude=-112.0,
            temperature=-5.0,
            precipitation_probability=80.0,
        )
        impact = WeatherImpact.from_conditions(conditions, snow_multiplier=1.5)

        assert impact.ground_travel_multiplier == 1.5

    def test_ground_multiplier_ice(self):
        """Test ground travel multiplier for ice."""
        conditions = WeatherConditions(
            timestamp=datetime.now(timezone.utc),
            latitude=46.5,
            longitude=-112.0,
            ice_accumulation=0.5,
        )
        impact = WeatherImpact.from_conditions(conditions, ice_multiplier=2.0)

        assert impact.ground_travel_multiplier == 2.0

    def test_good_weather_no_restrictions(self):
        """Test good weather with no restrictions."""
        conditions = WeatherConditions(
            timestamp=datetime.now(timezone.utc),
            latitude=46.5,
            longitude=-112.0,
            temperature=15.0,
            visibility=15000.0,
            ceiling_height=3000.0,
            wind_speed=5.0,
        )
        impact = WeatherImpact.from_conditions(conditions)

        assert impact.air_ambulance_restricted is False
        assert impact.air_restriction_reason is None
        assert impact.ground_travel_multiplier == 1.0

    def test_custom_thresholds(self):
        """Test custom weather thresholds."""
        conditions = WeatherConditions(
            timestamp=datetime.now(timezone.utc),
            latitude=46.5,
            longitude=-112.0,
            visibility=6000.0,  # Above default, below custom
        )

        # Default threshold (4828m) - not restricted
        impact_default = WeatherImpact.from_conditions(conditions)
        assert impact_default.air_ambulance_restricted is False

        # Custom threshold (8000m) - restricted
        impact_custom = WeatherImpact.from_conditions(
            conditions, visibility_threshold_m=8000
        )
        assert impact_custom.air_ambulance_restricted is True


class TestNOAAWeatherClient:
    """Tests for NOAA weather client."""

    def test_client_initialization(self):
        """Test client initialization."""
        client = NOAAWeatherClient(cache_duration_seconds=600)
        assert client.cache_duration == 600
        assert client.session.headers["User-Agent"].startswith("AirMedSim")

    @patch("airmedsim.weather.noaa_client.requests.Session.get")
    def test_get_weather_success(self, mock_get):
        """Test successful weather data fetch."""
        # Mock point response
        point_response = Mock()
        point_response.json.return_value = {
            "properties": {
                "forecastGridData": "https://api.weather.gov/gridpoints/ABC/12,34"
            }
        }

        # Mock grid data response
        grid_response = Mock()
        grid_response.json.return_value = {
            "properties": {
                "temperature": {
                    "values": [{"validTime": "2025-01-15T12:00:00Z", "value": 10.0}]
                },
                "visibility": {
                    "values": [{"validTime": "2025-01-15T12:00:00Z", "value": 10000.0}]
                },
                "probabilityOfPrecipitation": {
                    "values": [{"validTime": "2025-01-15T12:00:00Z", "value": 0.0}]
                },
            }
        }

        mock_get.side_effect = [point_response, grid_response]

        client = NOAAWeatherClient()
        conditions = client.get_weather(46.5, -112.0)

        assert conditions is not None
        assert conditions.latitude == 46.5
        assert conditions.longitude == -112.0
        assert conditions.temperature == 10.0
        assert conditions.visibility == 10000.0

    @patch("airmedsim.weather.noaa_client.requests.Session.get")
    def test_get_weather_caching(self, mock_get):
        """Test weather data caching."""
        # Mock responses
        point_response = Mock()
        point_response.json.return_value = {
            "properties": {
                "forecastGridData": "https://api.weather.gov/gridpoints/ABC/12,34"
            }
        }

        grid_response = Mock()
        grid_response.json.return_value = {
            "properties": {
                "temperature": {
                    "values": [{"validTime": "2025-01-15T12:00:00Z", "value": 10.0}]
                },
            }
        }

        mock_get.side_effect = [point_response, grid_response]

        client = NOAAWeatherClient(cache_duration_seconds=600)

        # First call - should hit API
        client.get_weather(46.5, -112.0)
        assert mock_get.call_count == 2

        # Second call - should use cache
        client.get_weather(46.5, -112.0)
        assert mock_get.call_count == 2  # No additional calls

    def test_cache_clearing(self):
        """Test cache clearing."""
        client = NOAAWeatherClient()
        mock_conditions = WeatherConditions(
            timestamp=datetime.now(timezone.utc),
            latitude=46.5,
            longitude=-112.0
        )
        client._cache = {(46.5, -112.0): (datetime.now(timezone.utc), mock_conditions)}

        assert len(client._cache) == 1
        client.clear_cache()
        assert len(client._cache) == 0

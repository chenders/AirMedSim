"""
Integration tests for PostGIS spatial queries.

Tests the SpatialRepository methods that require a PostgreSQL database
with the PostGIS extension enabled.
"""

import pytest
import os
from airmedsim.data.database import AirMedSimDatabase
from airmedsim.data.repositories.spatial_repository import SpatialRepository


# Skip if database not available
pytestmark = pytest.mark.skipif(
    not os.environ.get("DATABASE_URL"),
    reason="DATABASE_URL not set - skipping database tests",
)


@pytest.fixture
async def test_db():
    """Create test database connection."""
    db = AirMedSimDatabase()
    yield db
    await db.close()


@pytest.fixture
async def spatial_repo(test_db):
    """Create spatial repository for testing."""
    return SpatialRepository(test_db.engine)


@pytest.fixture
async def setup_test_hospitals(test_db):
    """Insert test hospitals with known coordinates for spatial queries.

    Uses Arizona hospitals as test data:
    - Phoenix area hospitals
    - Tucson area hospital
    - Rural hospital in Flagstaff
    """
    from sqlalchemy import text

    test_hospitals = [
        {
            "cms_id": "TEST001",
            "name": "Test Phoenix General",
            "address": "123 Test St",
            "city": "Phoenix",
            "state": "AZ",
            "zip_code": "85001",
            "county": "Maricopa",
            "phone": "555-0001",
            "type": "Acute Care",
            "ownership": "Voluntary",
            "has_emergency": True,
            "rating": 4,
            "total_beds": 200,
            "trauma_level": "I",
            "latitude": 33.4484,
            "longitude": -112.0740,
        },
        {
            "cms_id": "TEST002",
            "name": "Test Scottsdale Medical",
            "address": "456 Test Ave",
            "city": "Scottsdale",
            "state": "AZ",
            "zip_code": "85251",
            "county": "Maricopa",
            "phone": "555-0002",
            "type": "Acute Care",
            "ownership": "Proprietary",
            "has_emergency": True,
            "rating": 5,
            "total_beds": 150,
            "trauma_level": "II",
            "latitude": 33.4942,
            "longitude": -111.9261,
        },
        {
            "cms_id": "TEST003",
            "name": "Test Tucson Regional",
            "address": "789 Test Blvd",
            "city": "Tucson",
            "state": "AZ",
            "zip_code": "85701",
            "county": "Pima",
            "phone": "555-0003",
            "type": "Acute Care",
            "ownership": "Government",
            "has_emergency": True,
            "rating": 3,
            "total_beds": 100,
            "trauma_level": "II",
            "latitude": 32.2226,
            "longitude": -110.9747,
        },
        {
            "cms_id": "TEST004",
            "name": "Test Flagstaff Mountain",
            "address": "321 Test Road",
            "city": "Flagstaff",
            "state": "AZ",
            "zip_code": "86001",
            "county": "Coconino",
            "phone": "555-0004",
            "type": "Critical Access",
            "ownership": "Voluntary",
            "has_emergency": True,
            "rating": 4,
            "total_beds": 50,
            "trauma_level": "III",
            "latitude": 35.1983,
            "longitude": -111.6513,
        },
    ]

    async with test_db.engine.begin() as conn:
        # Clean up any existing test hospitals
        await conn.execute(text("DELETE FROM hospitals WHERE cms_id LIKE 'TEST%'"))

        # Insert test hospitals
        for hospital in test_hospitals:
            await conn.execute(
                text(
                    """
                    INSERT INTO hospitals (
                        cms_id, name, address, city, state, zip_code, county, phone,
                        type, ownership, has_emergency, rating, total_beds, trauma_level,
                        latitude, longitude
                    ) VALUES (
                        :cms_id, :name, :address, :city, :state, :zip_code, :county, :phone,
                        :type, :ownership, :has_emergency, :rating, :total_beds, :trauma_level,
                        :latitude, :longitude
                    )
                    """
                ),
                hospital,
            )

        # The trigger should auto-populate the location column
        # But let's verify it worked
        result = await conn.execute(
            text(
                """
                SELECT cms_id, location IS NOT NULL as has_location
                FROM hospitals WHERE cms_id LIKE 'TEST%'
                """
            )
        )
        rows = result.fetchall()
        for row in rows:
            assert row[1], f"Location not populated for {row[0]}"

    yield test_hospitals

    # Cleanup
    async with test_db.engine.begin() as conn:
        await conn.execute(text("DELETE FROM hospitals WHERE cms_id LIKE 'TEST%'"))


class TestFindHospitalsWithinDistance:
    """Tests for find_hospitals_within_distance method."""

    @pytest.mark.asyncio
    async def test_find_hospitals_within_10_miles_of_phoenix(
        self, spatial_repo, setup_test_hospitals
    ):
        """Should find Phoenix-area hospitals within 10 miles of downtown."""
        # Downtown Phoenix coordinates
        lat, lon = 33.4484, -112.0740

        hospitals = await spatial_repo.find_hospitals_within_distance(
            latitude=lat,
            longitude=lon,
            distance_miles=10.0,
            state="AZ",
        )

        # Should find at least Phoenix General (at the same location)
        assert len(hospitals) >= 1
        assert any(h["cms_id"] == "TEST001" for h in hospitals)

        # All returned hospitals should be within 10 miles
        for h in hospitals:
            assert h["distance_miles"] <= 10.0

    @pytest.mark.asyncio
    async def test_find_hospitals_within_50_miles_of_phoenix(
        self, spatial_repo, setup_test_hospitals
    ):
        """Should find Phoenix and Scottsdale hospitals within 50 miles."""
        lat, lon = 33.4484, -112.0740

        hospitals = await spatial_repo.find_hospitals_within_distance(
            latitude=lat,
            longitude=lon,
            distance_miles=50.0,
            state="AZ",
        )

        # Should find Phoenix and Scottsdale hospitals
        cms_ids = {h["cms_id"] for h in hospitals}
        assert "TEST001" in cms_ids  # Phoenix
        assert "TEST002" in cms_ids  # Scottsdale (~10 miles)

        # Tucson should NOT be in results (~100 miles)
        assert "TEST003" not in cms_ids

    @pytest.mark.asyncio
    async def test_filter_by_emergency_services(
        self, spatial_repo, setup_test_hospitals
    ):
        """Should filter results by emergency services."""
        lat, lon = 33.4484, -112.0740

        hospitals = await spatial_repo.find_hospitals_within_distance(
            latitude=lat,
            longitude=lon,
            distance_miles=200.0,
            state="AZ",
            has_emergency=True,
        )

        # All test hospitals have emergency services
        assert len(hospitals) >= 1
        assert all(h["has_emergency"] for h in hospitals)

    @pytest.mark.asyncio
    async def test_filter_by_minimum_beds(self, spatial_repo, setup_test_hospitals):
        """Should filter results by minimum bed count."""
        lat, lon = 33.4484, -112.0740

        hospitals = await spatial_repo.find_hospitals_within_distance(
            latitude=lat,
            longitude=lon,
            distance_miles=200.0,
            state="AZ",
            min_beds=100,
        )

        # Should exclude Flagstaff (50 beds)
        for h in hospitals:
            assert h["total_beds"] >= 100


class TestFindNearestHospitals:
    """Tests for find_nearest_hospitals method."""

    @pytest.mark.asyncio
    async def test_find_3_nearest_hospitals_from_phoenix(
        self, spatial_repo, setup_test_hospitals
    ):
        """Should find 3 nearest hospitals sorted by distance."""
        lat, lon = 33.4484, -112.0740

        hospitals = await spatial_repo.find_nearest_hospitals(
            latitude=lat,
            longitude=lon,
            limit=3,
            state="AZ",
        )

        assert len(hospitals) == 3

        # Results should be sorted by distance
        distances = [h["distance_miles"] for h in hospitals]
        assert distances == sorted(distances)

        # Phoenix should be closest (same location)
        assert hospitals[0]["cms_id"] == "TEST001"

    @pytest.mark.asyncio
    async def test_filter_by_trauma_level(self, spatial_repo, setup_test_hospitals):
        """Should filter by trauma level."""
        lat, lon = 33.4484, -112.0740

        hospitals = await spatial_repo.find_nearest_hospitals(
            latitude=lat,
            longitude=lon,
            limit=10,
            state="AZ",
            trauma_level="I",
        )

        # Only Phoenix has Level I trauma
        assert len(hospitals) == 1
        assert hospitals[0]["cms_id"] == "TEST001"
        assert hospitals[0]["trauma_level"] == "I"


class TestCalculateDistanceMiles:
    """Tests for calculate_distance_miles method."""

    @pytest.mark.asyncio
    async def test_distance_phoenix_to_tucson(self, spatial_repo):
        """Should calculate accurate distance between Phoenix and Tucson."""
        # Phoenix
        lat1, lon1 = 33.4484, -112.0740
        # Tucson
        lat2, lon2 = 32.2226, -110.9747

        distance = await spatial_repo.calculate_distance_miles(lat1, lon1, lat2, lon2)

        # Phoenix to Tucson is approximately 110-115 miles
        assert 100 < distance < 130

    @pytest.mark.asyncio
    async def test_distance_same_point(self, spatial_repo):
        """Should return 0 for same point."""
        lat, lon = 33.4484, -112.0740

        distance = await spatial_repo.calculate_distance_miles(lat, lon, lat, lon)

        assert distance < 0.001  # Essentially zero

    @pytest.mark.asyncio
    async def test_distance_is_symmetric(self, spatial_repo):
        """Distance should be same in both directions."""
        lat1, lon1 = 33.4484, -112.0740
        lat2, lon2 = 35.1983, -111.6513

        distance_forward = await spatial_repo.calculate_distance_miles(
            lat1, lon1, lat2, lon2
        )
        distance_reverse = await spatial_repo.calculate_distance_miles(
            lat2, lon2, lat1, lon1
        )

        assert abs(distance_forward - distance_reverse) < 0.001


class TestFindCoverageGaps:
    """Tests for find_coverage_gaps method."""

    @pytest.mark.asyncio
    async def test_find_coverage_gaps_in_arizona(
        self, spatial_repo, setup_test_hospitals
    ):
        """Should find areas far from hospitals in Arizona."""
        # Define bounding box around central Arizona
        min_lon, min_lat = -113.0, 32.0
        max_lon, max_lat = -110.0, 34.0

        gaps = await spatial_repo.find_coverage_gaps(
            min_lon=min_lon,
            min_lat=min_lat,
            max_lon=max_lon,
            max_lat=max_lat,
            coverage_radius_miles=30.0,
            grid_size_miles=20.0,
        )

        # There should be some gaps in rural Arizona
        assert isinstance(gaps, list)

        # Each gap should have required fields
        for gap in gaps:
            assert "latitude" in gap
            assert "longitude" in gap
            assert "nearest_hospital_id" in gap
            assert "nearest_hospital_name" in gap
            assert "distance_to_nearest_miles" in gap

            # All gaps should be beyond coverage radius
            assert gap["distance_to_nearest_miles"] > 30.0

    @pytest.mark.asyncio
    async def test_no_gaps_with_large_radius(self, spatial_repo, setup_test_hospitals):
        """Should find no gaps when coverage radius is very large."""
        # Use a small bounding box around Phoenix with large radius
        min_lon, min_lat = -112.2, 33.3
        max_lon, max_lat = -111.8, 33.6

        gaps = await spatial_repo.find_coverage_gaps(
            min_lon=min_lon,
            min_lat=min_lat,
            max_lon=max_lon,
            max_lat=max_lat,
            coverage_radius_miles=500.0,  # Very large radius
            grid_size_miles=10.0,
        )

        # With 500 mile radius, Phoenix area should be fully covered
        assert len(gaps) == 0

    @pytest.mark.asyncio
    async def test_coverage_gaps_sorted_by_distance(
        self, spatial_repo, setup_test_hospitals
    ):
        """Gaps should be sorted by distance to nearest hospital (descending)."""
        min_lon, min_lat = -114.0, 31.0
        max_lon, max_lat = -109.0, 36.0

        gaps = await spatial_repo.find_coverage_gaps(
            min_lon=min_lon,
            min_lat=min_lat,
            max_lon=max_lon,
            max_lat=max_lat,
            coverage_radius_miles=20.0,
            grid_size_miles=30.0,
        )

        if len(gaps) > 1:
            # Verify descending order by distance
            distances = [g["distance_to_nearest_miles"] for g in gaps]
            assert distances == sorted(distances, reverse=True)


class TestGetHospitalCoverageStats:
    """Tests for get_hospital_coverage_stats method."""

    @pytest.mark.asyncio
    async def test_get_coverage_stats_for_arizona(
        self, spatial_repo, setup_test_hospitals
    ):
        """Should return coverage statistics for Arizona."""
        stats = await spatial_repo.get_hospital_coverage_stats(
            coverage_radius_miles=50.0,
            state="AZ",
        )

        assert "total_hospitals" in stats
        assert "coverage_radius_miles" in stats
        assert "hospitals_by_trauma_level" in stats
        assert "with_emergency" in stats
        assert "avg_beds" in stats

        # Check trauma level breakdown
        trauma_levels = stats["hospitals_by_trauma_level"]
        assert "I" in trauma_levels
        assert "II" in trauma_levels
        assert "III" in trauma_levels

        # Should have at least our test hospitals
        assert stats["total_hospitals"] >= 4

    @pytest.mark.asyncio
    async def test_get_coverage_stats_all_states(
        self, spatial_repo, setup_test_hospitals
    ):
        """Should return coverage statistics for all states."""
        stats = await spatial_repo.get_hospital_coverage_stats(
            coverage_radius_miles=50.0,
        )

        assert stats["total_hospitals"] >= 4

    @pytest.mark.asyncio
    async def test_coverage_stats_trauma_level_counts(
        self, spatial_repo, setup_test_hospitals
    ):
        """Should accurately count hospitals by trauma level."""
        stats = await spatial_repo.get_hospital_coverage_stats(
            coverage_radius_miles=50.0,
            state="AZ",
        )

        trauma_levels = stats["hospitals_by_trauma_level"]

        # Our test data has: 1 Level I, 2 Level II, 1 Level III
        assert trauma_levels["I"] >= 1
        assert trauma_levels["II"] >= 2
        assert trauma_levels["III"] >= 1

    @pytest.mark.asyncio
    async def test_coverage_stats_emergency_count(
        self, spatial_repo, setup_test_hospitals
    ):
        """Should count hospitals with emergency services."""
        stats = await spatial_repo.get_hospital_coverage_stats(
            coverage_radius_miles=50.0,
            state="AZ",
        )

        # All 4 test hospitals have emergency services
        assert stats["with_emergency"] >= 4

    @pytest.mark.asyncio
    async def test_coverage_stats_avg_beds(self, spatial_repo, setup_test_hospitals):
        """Should calculate average bed count."""
        stats = await spatial_repo.get_hospital_coverage_stats(
            coverage_radius_miles=50.0,
            state="AZ",
        )

        # Test hospitals have 200, 150, 100, 50 beds = avg 125
        assert stats["avg_beds"] > 0
        assert isinstance(stats["avg_beds"], float)

    @pytest.mark.asyncio
    async def test_coverage_stats_empty_state(self, spatial_repo, setup_test_hospitals):
        """Should handle state with no hospitals gracefully."""
        stats = await spatial_repo.get_hospital_coverage_stats(
            coverage_radius_miles=50.0,
            state="XX",  # Non-existent state
        )

        assert stats["total_hospitals"] == 0
        assert stats["with_emergency"] == 0
        assert stats["avg_beds"] == 0

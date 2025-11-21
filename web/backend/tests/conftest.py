"""
Shared pytest configuration and fixtures for backend tests.

This file contains session-level fixtures to speed up tests by using
static test data instead of real hospital data loading.
"""

import pytest
import sys
from pathlib import Path

# Add parent directories to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).parent.parent))


@pytest.fixture(scope="session")
def static_hospital_data():
    """
    Session-level fixture with static test hospital data.

    This completely avoids geocoding and API calls for maximum speed.
    """
    hospitals = [
        {
            "cms_id": "270001",
            "name": "Billings Clinic",
            "latitude": 45.7833,
            "longitude": -108.5007,
            "city": "Billings",
            "type": "General Acute Care",
            "total_beds": 272,
            "has_emergency": True,
            "rating": 4.5,
        },
        {
            "cms_id": "270002",
            "name": "St. Patrick Hospital",
            "latitude": 46.8721,
            "longitude": -113.9940,
            "city": "Missoula",
            "type": "General Acute Care",
            "total_beds": 253,
            "has_emergency": True,
            "rating": 4.0,
        },
        {
            "cms_id": "270003",
            "name": "Benefis Health System",
            "latitude": 47.5053,
            "longitude": -111.3008,
            "city": "Great Falls",
            "type": "General Acute Care",
            "total_beds": 501,
            "has_emergency": True,
            "rating": 3.5,
        },
        {
            "cms_id": "270004",
            "name": "Kalispell Regional Medical Center",
            "latitude": 48.1956,
            "longitude": -114.3157,
            "city": "Kalispell",
            "type": "General Acute Care",
            "total_beds": 288,
            "has_emergency": True,
            "rating": None,
        },
        {
            "cms_id": "270005",
            "name": "Bozeman Health Deaconess Hospital",
            "latitude": 45.6770,
            "longitude": -111.0429,
            "city": "Bozeman",
            "type": "General Acute Care",
            "total_beds": 86,
            "has_emergency": True,
            "rating": 4.2,
        },
    ]

    return {"hospitals": hospitals, "count": len(hospitals)}


@pytest.fixture(autouse=True)
def mock_hospital_loading(monkeypatch, static_hospital_data):
    """
    Auto-use fixture that mocks hospital loading to use static test data.

    This applies to all tests automatically, making them much faster by:
    1. Avoiding real geocoding API calls
    2. Using minimal static test data (5 hospitals instead of 55+)
    3. Patching at the correct location where function is USED
    """
    import api

    # Mock the load_montana_hospitals function where it's USED (in api module)
    # NOT where it's defined (in cms_hospitals module)
    def mock_load_hospitals():
        import pandas as pd

        # Return minimal test data as DataFrame
        return pd.DataFrame(static_hospital_data["hospitals"])

    # Patch at the location where it's imported and used
    monkeypatch.setattr(api, "load_montana_hospitals", mock_load_hospitals)

    # Start with clean cache (but don't clear it during tests)
    api._hospital_cache = None

    yield

    # Cleanup after all tests
    api._hospital_cache = None

#!/usr/bin/env python
"""
Database seeding script for AirMedSim.

Seeds the database with:
- Sample ambulance providers
- Test hospitals (if not already present)
- Sample distance matrix entries

Usage:
    poetry run python scripts/seed_database.py
"""

import asyncio
import os
import sys
from pathlib import Path
from typing import Any, Dict, List

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from airmedsim.data.database import AirMedSimDatabase
import pandas as pd


async def seed_ambulance_providers(db: AirMedSimDatabase):
    """Seed sample ambulance providers for Montana."""
    print("Seeding ambulance providers...")

    providers: List[Dict[str, Any]] = [
        {
            "name": "Missoula Emergency Medical Services",
            "agency_type": "ALS",
            "base_hospital_id": "270001",  # Placeholder - update with real CMS ID
            "total_vehicles": 5,
            "available_vehicles": 4,
            "avg_speed_kmh": 80.0,
            "max_range_km": 150.0,
            "operating_hours": "24/7",
            "contact_phone": "406-555-0101",
        },
        {
            "name": "Billings Metro Air Ambulance",
            "agency_type": "Air",
            "base_hospital_id": "270002",  # Placeholder
            "total_vehicles": 2,
            "available_vehicles": 2,
            "avg_speed_kmh": 220.0,
            "max_range_km": 500.0,
            "operating_hours": "24/7",
            "contact_phone": "406-555-0202",
        },
        {
            "name": "Great Falls Critical Care Transport",
            "agency_type": "CCT",
            "base_hospital_id": "270003",  # Placeholder
            "total_vehicles": 3,
            "available_vehicles": 2,
            "avg_speed_kmh": 85.0,
            "max_range_km": 200.0,
            "operating_hours": "24/7",
            "contact_phone": "406-555-0303",
        },
        {
            "name": "Helena Basic Life Support",
            "agency_type": "BLS",
            "base_hospital_id": "270004",  # Placeholder
            "total_vehicles": 4,
            "available_vehicles": 3,
            "avg_speed_kmh": 75.0,
            "max_range_km": 100.0,
            "operating_hours": "0600-2200",
            "contact_phone": "406-555-0404",
        },
        {
            "name": "Bozeman Advanced Life Support",
            "agency_type": "ALS",
            "base_hospital_id": "270005",  # Placeholder
            "total_vehicles": 4,
            "available_vehicles": 3,
            "avg_speed_kmh": 80.0,
            "max_range_km": 175.0,
            "operating_hours": "24/7",
            "contact_phone": "406-555-0505",
        },
    ]

    for provider in providers:
        try:
            provider_id = await db.upsert_ambulance_provider(**provider)
            print(f"  ✓ Seeded provider {provider_id}: {provider['name']}")
        except Exception as e:
            print(f"  ✗ Failed to seed {provider['name']}: {e}")

    print(f"Seeded {len(providers)} ambulance providers\n")


async def seed_test_hospitals(db: AirMedSimDatabase):
    """Seed a few test hospitals if none exist."""
    print("Checking for existing hospitals...")

    count = await db.get_hospital_count()
    if count > 0:
        print(f"  → {count} hospitals already exist, skipping hospital seeding\n")
        return

    print("Seeding test hospitals...")

    hospitals_data = {
        "cms_id": ["270001", "270002", "270003", "270004", "270005"],
        "name": [
            "Community Hospital of Missoula",
            "Billings Regional Medical Center",
            "Great Falls Trauma Center",
            "Helena Memorial Hospital",
            "Bozeman Health Deaconess",
        ],
        "address": [
            "2827 Fort Missoula Rd",
            "2800 10th Ave N",
            "1400 29th St S",
            "2475 Broadway",
            "915 Highland Blvd",
        ],
        "city": ["Missoula", "Billings", "Great Falls", "Helena", "Bozeman"],
        "state": ["MT", "MT", "MT", "MT", "MT"],
        "zip_code": ["59804", "59101", "59405", "59601", "59715"],
        "county": ["Missoula", "Yellowstone", "Cascade", "Lewis and Clark", "Gallatin"],
        "phone": [
            "406-555-1001",
            "406-555-1002",
            "406-555-1003",
            "406-555-1004",
            "406-555-1005",
        ],
        "type": [
            "General Acute Care",
            "General Acute Care",
            "Trauma Center",
            "General Acute Care",
            "General Acute Care",
        ],
        "ownership": ["Non-profit", "Non-profit", "Public", "Non-profit", "Non-profit"],
        "has_emergency": [True, True, True, True, True],
        "rating": [4.0, 4.5, 5.0, 3.5, 4.0],
        "total_beds": [150, 250, 200, 120, 180],
        "trauma_level": ["3", "2", "1", "3", "2"],
        "latitude": [46.8529, 45.7833, 47.5053, 46.5965, 45.6770],
        "longitude": [-114.0419, -108.5007, -111.2833, -112.0361, -111.0429],
    }

    hospitals_df = pd.DataFrame(hospitals_data)

    try:
        count = await db.upsert_hospitals(hospitals_df)
        print(f"  ✓ Seeded {count} test hospitals\n")
    except Exception as e:
        print(f"  ✗ Failed to seed hospitals: {e}\n")


async def main():
    """Main seeding function."""
    # Check for DATABASE_URL environment variable
    if not os.getenv("DATABASE_URL"):
        print(
            "ERROR: DATABASE_URL environment variable not set.\n"
            "Example: export DATABASE_URL='postgresql://airmedsim:airmedsim_dev@localhost:9004/airmedsim'"
        )
        sys.exit(1)

    print("AirMedSim Database Seeding")
    print("=" * 50)
    print()

    # Initialize database connection
    db = AirMedSimDatabase()

    try:
        # Seed test data
        await seed_test_hospitals(db)
        await seed_ambulance_providers(db)

        print("=" * 50)
        print("Seeding complete!")
        print()
        print("Summary:")
        hospital_count = await db.get_hospital_count()
        providers = await db.get_ambulance_providers()
        print(f"  • Hospitals: {hospital_count}")
        print(f"  • Ambulance providers: {len(providers)}")
        print()

    except Exception as e:
        print(f"ERROR during seeding: {e}")
        sys.exit(1)
    finally:
        await db.close()


if __name__ == "__main__":
    asyncio.run(main())

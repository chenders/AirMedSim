#!/usr/bin/env python
"""
Import hospitals from a simulation YAML config file into the database.

Usage:
    poetry run python scripts/import_config_hospitals.py config/montgomery_simulation.yaml
"""

import asyncio
import sys
from pathlib import Path

import pandas as pd
import yaml

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from airmedsim.data.database import AirMedSimDatabase


async def import_hospitals_from_config(config_path: str) -> None:
    """Import hospitals from a YAML config file."""
    config_file = Path(config_path)
    if not config_file.exists():
        print(f"Error: Config file not found: {config_path}")
        sys.exit(1)

    print(f"Loading config from: {config_path}")
    with open(config_file) as f:
        config = yaml.safe_load(f)

    hospitals_data = config.get("resources", {}).get("hospitals", [])
    if not hospitals_data:
        print("No hospitals found in config file")
        sys.exit(1)

    print(f"Found {len(hospitals_data)} hospitals to import")

    # Convert to DataFrame format expected by upsert_hospitals
    # Note: database expects 'name' not 'facility_name', 'latitude'/'longitude' not 'lat'/'lon'
    hospitals_records = []
    for h in hospitals_data:
        trauma = h.get("trauma_level")
        hospitals_records.append(
            {
                "cms_id": str(h.get("id", "")),
                "name": h.get("name", ""),
                "latitude": h.get("lat"),
                "longitude": h.get("lon"),
                "total_beds": h.get("total_beds", 0),
                "trauma_level": str(trauma) if trauma is not None else None,
                "type": h.get("type", "Acute Care Hospitals"),
                "has_emergency": h.get("has_emergency", True),
                "city": h.get("city", ""),
                "state": "PA",  # Will be overridden if we can extract from config
            }
        )

    hospitals_df = pd.DataFrame(hospitals_records)

    # Connect to database and upsert
    db = AirMedSimDatabase()
    try:
        count = await db.upsert_hospitals(hospitals_df)
        print(f"Successfully imported {count} hospitals")
    finally:
        await db.close()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python import_config_hospitals.py <config_file.yaml>")
        sys.exit(1)

    asyncio.run(import_hospitals_from_config(sys.argv[1]))

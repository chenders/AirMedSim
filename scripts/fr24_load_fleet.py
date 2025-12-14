#!/usr/bin/env python3
"""
Load air ambulance fleet data from CSV into database.

Usage:
    poetry run python scripts/fr24_load_fleet.py
    poetry run python scripts/fr24_load_fleet.py --csv path/to/fleet.csv
"""

import argparse
import asyncio
import logging
import os
import sys
from pathlib import Path

import pandas as pd

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root / "src"))

from airmedsim.data.database import AirMedSimDatabase

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# Default CSV path
DEFAULT_CSV = project_root / "air_ambulance_fleet_comprehensive.csv"


async def load_fleet(csv_path: Path, database_url: str | None = None) -> int:
    """
    Load fleet data from CSV into database.

    Args:
        csv_path: Path to fleet CSV file
        database_url: Optional database URL

    Returns:
        Number of aircraft loaded
    """
    logger.info(f"Loading fleet data from: {csv_path}")

    # Read CSV
    df = pd.read_csv(csv_path)
    logger.info(f"Read {len(df)} aircraft from CSV")

    # Clean up column names (lowercase, underscores)
    df.columns = [c.lower().replace(" ", "_") for c in df.columns]

    # Validate required columns
    required_cols = ["n_number"]
    missing = [c for c in required_cols if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    # Clean N-numbers
    df["n_number"] = df["n_number"].str.strip().str.upper()

    # Remove rows with invalid N-numbers
    before = len(df)
    df = df[df["n_number"].notna() & (df["n_number"] != "")]
    df = df[df["n_number"].str.startswith("N")]
    after = len(df)
    if before != after:
        logger.warning(f"Removed {before - after} rows with invalid N-numbers")

    # Show summary by operator
    if "operator" in df.columns:
        operator_counts = df["operator"].value_counts()
        logger.info("Aircraft by operator:")
        for op, count in operator_counts.head(10).items():
            logger.info(f"  {op}: {count}")

    # Connect to database and load
    db = AirMedSimDatabase(database_url)
    try:
        count = await db.fr24.upsert_fleet(df)
        logger.info(f"Successfully loaded {count} aircraft to database")
        return count
    finally:
        await db.close()


def main() -> None:
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Load air ambulance fleet data from CSV"
    )
    parser.add_argument(
        "--csv",
        type=Path,
        default=DEFAULT_CSV,
        help=f"Path to fleet CSV file (default: {DEFAULT_CSV})",
    )
    parser.add_argument(
        "--database-url",
        type=str,
        default=os.environ.get("DATABASE_URL"),
        help="Database URL (default: DATABASE_URL env var)",
    )

    args = parser.parse_args()

    if not args.csv.exists():
        logger.error(f"CSV file not found: {args.csv}")
        sys.exit(1)

    if not args.database_url:
        logger.error("DATABASE_URL not set. Use --database-url or set env var.")
        sys.exit(1)

    count = asyncio.run(load_fleet(args.csv, args.database_url))
    logger.info(f"Fleet loading complete: {count} aircraft")


if __name__ == "__main__":
    main()

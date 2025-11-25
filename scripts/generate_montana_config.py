#!/usr/bin/env python3
"""
Generate Montana simulation configuration from real CMS hospital data.

This script creates a YAML configuration file for running simulations
with the actual Montana hospital network.
"""

import sys
from pathlib import Path
from typing import Any, Dict

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import yaml
import argparse
from airmedsim.data.cms_hospitals import load_montana_hospitals


def generate_montana_config(
    output_path: Path,
    num_destinations: int = 10,
    num_origins: int = 10,
    num_ambulances: int = 5,
):
    """
    Generate Montana simulation configuration.

    Args:
        output_path: Where to save config file
        num_destinations: Number of destination hospitals to include
        num_origins: Number of origin hospitals (rural facilities)
        num_ambulances: Number of ambulances in fleet
    """
    print("Loading Montana hospital data...")
    df = load_montana_hospitals()

    if len(df) == 0:
        print("Error: No hospital data loaded")
        return

    print(f"Loaded {len(df)} hospitals")

    # Separate hospitals by type
    acute_care = df[df["type"] == "Acute Care Hospitals"].copy()
    critical_access = df[df["type"] == "Critical Access Hospitals"].copy()

    # Select destination hospitals (larger facilities)
    destinations = []

    # Add all acute care hospitals as destinations
    for _, hosp in acute_care.head(num_destinations).iterrows():
        destinations.append(
            {
                "id": str(hosp["cms_id"]),
                "name": str(hosp["name"]),
                "lat": float(hosp["latitude"]),
                "lon": float(hosp["longitude"]),
                "total_beds": int(hosp["total_beds"]),
                "available_beds": int(hosp["total_beds"] * 0.20),  # Start 80% full
                "trauma_level": None,  # Would need additional data source
                "type": str(hosp["type"]),
                "has_emergency": bool(hosp.get("has_emergency", True)),
            }
        )

    # Add some critical access hospitals as destinations too
    for _, hosp in critical_access.head(
        max(0, num_destinations - len(destinations))
    ).iterrows():
        destinations.append(
            {
                "id": str(hosp["cms_id"]),
                "name": str(hosp["name"]),
                "lat": float(hosp["latitude"]),
                "lon": float(hosp["longitude"]),
                "total_beds": int(hosp["total_beds"]),
                "available_beds": int(hosp["total_beds"] * 0.30),  # Start 70% full
                "trauma_level": None,
                "type": str(hosp["type"]),
                "has_emergency": bool(hosp.get("has_emergency", True)),
            }
        )

    # Select origin hospitals (critical access hospitals not in destinations)
    dest_ids = {d["id"] for d in destinations}
    origin_hospitals = critical_access[~critical_access["cms_id"].isin(dest_ids)]

    origins = []
    for _, hosp in origin_hospitals.head(num_origins).iterrows():
        origins.append(
            {
                "id": str(hosp["cms_id"]),
                "name": str(hosp["name"]),
                "lat": float(hosp["latitude"]),
                "lon": float(hosp["longitude"]),
                "arrival_rate": 0.5,  # 1 transfer request every 2 hours
            }
        )

    # Create ambulance fleet
    # Distribute ambulances across major cities
    ambulances = []

    # Place ambulances at major acute care hospitals
    for i, (_, hosp) in enumerate(acute_care.head(num_ambulances).iterrows()):
        amb_id = f"AMB{i+1:03d}"
        ambulances.append(
            {
                "id": amb_id,
                "transport_mode": "GROUND_ALS",
                "base_lat": float(hosp["latitude"]),
                "base_lon": float(hosp["longitude"]),
                "speed_mph": 55.0,
            }
        )

    # Build config dictionary
    config: Dict[str, Any] = {
        "simulation": {
            "duration_hours": 168,  # 1 week
            "warm_up_hours": 24,  # 1 day warm-up
            "replications": 1,
            "random_seed": 42,
        },
        "demand": {
            "arrival_rate_per_hour": num_origins * 0.5,  # Total across all origins
            "priority_distribution": {"CRITICAL": 0.15, "URGENT": 0.50, "STABLE": 0.35},
            "condition_distribution": {
                "sepsis": 0.15,
                "trauma": 0.20,
                "stroke": 0.10,
                "cardiac": 0.15,
                "general": 0.40,
            },
        },
        "resources": {"ambulances": ambulances, "hospitals": destinations},
        "transfer_origins": origins,
        "operations": {
            "scene_time_mean": 15.0,
            "scene_time_std": 3.0,
            "handoff_time_mean": 10.0,
            "handoff_time_std": 2.0,
            "dispatch_time_mean": 5.0,
            "dispatch_time_std": 1.0,
        },
        "routing": {
            "method": "straight_line",  # Will upgrade to OSRM later
            "distance_multiplier": 1.4,  # Montana has winding mountain roads
        },
        "dispatch": {
            "strategy": "closest_available"  # Options: closest_available, priority_weighted, load_balancing
        },
    }

    # Save to YAML
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w") as f:
        yaml.dump(config, f, default_flow_style=False, sort_keys=False)

    print(f"\nConfiguration saved to: {output_path}")
    print(f"\nSummary:")
    print(f"  Destination hospitals: {len(destinations)}")
    print(f"  Transfer origins: {len(origins)}")
    print(f"  Ambulances: {len(ambulances)}")
    print(f"  Simulation duration: {config['simulation']['duration_hours']} hours")
    print(
        f"  Expected transfers: ~{num_origins * 0.5 * config['simulation']['duration_hours']:.0f}"
    )


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Generate Montana simulation configuration from CMS data"
    )
    parser.add_argument(
        "--output",
        default="config/montana_simulation.yaml",
        help="Output path for configuration file",
    )
    parser.add_argument(
        "--destinations", type=int, default=10, help="Number of destination hospitals"
    )
    parser.add_argument(
        "--origins", type=int, default=10, help="Number of origin hospitals"
    )
    parser.add_argument(
        "--ambulances", type=int, default=5, help="Number of ambulances"
    )

    args = parser.parse_args()

    generate_montana_config(
        Path(args.output),
        num_destinations=args.destinations,
        num_origins=args.origins,
        num_ambulances=args.ambulances,
    )


if __name__ == "__main__":
    main()

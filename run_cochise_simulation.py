#!/usr/bin/env python3
"""
Run multi-hospital simulation using Cochise County, Arizona hospital network.

Cochise County is a rural county in southeastern Arizona with:
- Population: ~128,000
- Area: 6,200 square miles
- 1 Level III trauma center (Sierra Vista)
- 2 Level IV trauma centers (Willcox, Bisbee)
- Regional referral to Tucson Level I trauma

Usage:
    python run_cochise_simulation.py [--config CONFIG_PATH]
"""

import argparse
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from airmedsim.utils.config import load_config
from airmedsim.core.entities import Hospital, Location
from airmedsim.simulation.dispatch import DispatchStrategy
from airmedsim.simulation.multi_hospital_engine import run_multi_hospital_simulation


def load_hospitals_from_config(config) -> list:
    """
    Load Hospital objects from configuration.

    Args:
        config: Config object

    Returns:
        List of Hospital objects
    """
    hospitals = []

    for hosp_config in config.hospitals:
        # Support both 'latitude'/'longitude' and 'lat'/'lon' key names
        lat = hosp_config.get("latitude", hosp_config.get("lat"))
        lon = hosp_config.get("longitude", hosp_config.get("lon"))
        location = Location(
            latitude=lat,
            longitude=lon,
            name=hosp_config["name"],
        )

        # Get emergency services flag, defaulting to True
        has_emergency = hosp_config.get("has_emergency", True)

        hospital = Hospital(
            id=hosp_config["id"],
            name=hosp_config["name"],
            location=location,
            total_beds=hosp_config["total_beds"],
            available_beds=hosp_config["available_beds"],
            trauma_level=hosp_config.get("trauma_level"),
        )

        # Add type and emergency info as attributes (for dispatch algorithms)
        hospital.type = hosp_config.get("type", "Unknown")
        hospital.has_emergency = has_emergency

        hospitals.append(hospital)

    return hospitals


def print_metrics_summary(metrics):
    """Print summary of simulation metrics."""
    print("\n" + "=" * 70)
    print("COCHISE COUNTY MULTI-HOSPITAL TRANSFER SIMULATION RESULTS")
    print("=" * 70)

    print(f"\n📊 Transfer Statistics:")
    print(f"  Total requests: {len(metrics.transfer_requests)}")
    print(f"  Completed: {metrics.completed_transfers}")
    if len(metrics.transfer_requests) > 0:
        completion_rate = (
            metrics.completed_transfers / len(metrics.transfer_requests)
        ) * 100
        print(f"  Completion rate: {completion_rate:.1f}%")

    # Event counts
    event_types = {}
    for event in metrics.events:
        event_type = event["event_type"]
        event_types[event_type] = event_types.get(event_type, 0) + 1

    print(f"\n📋 Event Summary:")
    for event_type, count in sorted(event_types.items()):
        print(f"  {event_type}: {count}")

    # Time statistics
    if metrics.completed_transfers > 0:
        print(f"\n⏱️  Time Metrics (minutes):")
        avg_wait = metrics.get_average_wait_time()
        avg_transport = metrics.get_average_transport_time()

        print(f"  Average wait time: {avg_wait:.1f} ({avg_wait/60:.1f} hours)")
        print(
            f"  Average transport time: {avg_transport:.1f} ({avg_transport/60:.1f} hours)"
        )

        total_times = [
            t.get_total_time()
            for t in metrics.transfer_requests
            if t.get_total_time() is not None
        ]
        if total_times:
            avg_total = sum(total_times) / len(total_times)
            print(f"  Average total time: {avg_total:.1f} ({avg_total/60:.1f} hours)")
            print(f"  Min total time: {min(total_times):.1f} minutes")
            print(
                f"  Max total time: {max(total_times):.1f} minutes ({max(total_times)/60:.1f} hours)"
            )

    # Priority breakdown
    priority_counts = {}
    for transfer in metrics.transfer_requests:
        priority = transfer.patient.priority.name
        priority_counts[priority] = priority_counts.get(priority, 0) + 1

    if priority_counts:
        print(f"\n🚨 Priority Distribution:")
        for priority in ["CRITICAL", "URGENT", "STABLE"]:
            count = priority_counts.get(priority, 0)
            if len(metrics.transfer_requests) > 0:
                pct = (count / len(metrics.transfer_requests)) * 100
                print(f"  {priority}: {count} ({pct:.1f}%)")

    # Distance statistics from events
    completed_events = [
        e for e in metrics.events if e["event_type"] == "transfer_completed"
    ]
    if completed_events:
        distances = [
            e.get("transport_distance_km", 0)
            for e in completed_events
            if "transport_distance_km" in e
        ]
        if distances:
            avg_distance = sum(distances) / len(distances)
            print(f"\n🗺️  Transport Distances:")
            print(
                f"  Average: {avg_distance:.1f} km ({avg_distance * 0.621371:.1f} miles)"
            )
            print(f"  Min: {min(distances):.1f} km")
            print(
                f"  Max: {max(distances):.1f} km ({max(distances) * 0.621371:.1f} miles)"
            )

    print("\n" + "=" * 70)


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Run multi-hospital patient transfer simulation for Cochise County, AZ"
    )
    parser.add_argument(
        "--config",
        default="config/cochise_county_simulation.yaml",
        help="Path to configuration file",
    )
    parser.add_argument(
        "--dispatch",
        choices=["closest_available", "priority_weighted", "load_balancing"],
        default="closest_available",
        help="Dispatch algorithm to use",
    )
    parser.add_argument("--output", help="Path to save detailed results")

    args = parser.parse_args()

    try:
        # Load configuration
        print(f"Loading configuration from: {args.config}")
        config = load_config(args.config)

        print(f"\n🏥 Cochise County Hospital Network Simulation")
        print(f"  Hospitals: {len(config.hospitals)}")
        print(f"  Transfer origins: {len(getattr(config, 'transfer_origins', []))}")
        print(f"  Ambulances: {len(config.ambulances)}")
        print(
            f"  Duration: {config.simulation.duration_hours} hours ({config.simulation.duration_hours/24:.1f} days)"
        )
        print(f"  Dispatch strategy: {args.dispatch}")

        # Load hospitals
        hospitals = load_hospitals_from_config(config)
        print(f"\n  Loaded {len(hospitals)} destination hospitals:")
        for h in hospitals[:5]:
            print(f"    - {h.name} ({h.total_beds} beds)")
        if len(hospitals) > 5:
            print(f"    ... and {len(hospitals) - 5} more")

        # Select dispatch strategy
        dispatch_strategy = DispatchStrategy(args.dispatch)

        # Run simulation
        print(f"\n🚑 Running simulation...")
        metrics = run_multi_hospital_simulation(config, hospitals, dispatch_strategy)

        # Print results
        print_metrics_summary(metrics)

        # Save detailed results if requested
        if args.output:
            import json

            output_path = Path(args.output)
            output_path.parent.mkdir(parents=True, exist_ok=True)

            results = {
                "config": {
                    "duration_hours": config.simulation.duration_hours,
                    "num_hospitals": len(hospitals),
                    "num_ambulances": len(config.ambulances),
                    "dispatch_strategy": args.dispatch,
                },
                "summary": {
                    "total_requests": len(metrics.transfer_requests),
                    "completed": metrics.completed_transfers,
                    "avg_wait_time": metrics.get_average_wait_time(),
                    "avg_transport_time": metrics.get_average_transport_time(),
                },
                "events": metrics.events,
            }

            with open(output_path, "w") as f:
                json.dump(results, f, indent=2)

            print(f"\n💾 Detailed results saved to: {output_path}")

    except Exception as e:
        print(f"\n❌ Error: {e}", file=sys.stderr)
        import traceback

        traceback.print_exc()
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())

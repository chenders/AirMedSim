#!/usr/bin/env python3
"""
Command-line interface for running AirMedSim simulations.

Usage:
    python run_simulation.py [--config CONFIG_PATH] [--output OUTPUT_PATH]
"""

import argparse
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from airmedsim.utils.config import load_config
from airmedsim.simulation.engine import run_simulation


def print_metrics_summary(metrics):
    """Print summary of simulation metrics."""
    print("\n" + "=" * 60)
    print("SIMULATION RESULTS")
    print("=" * 60)

    print(f"\nTotal transfer requests: {len(metrics.transfer_requests)}")
    print(f"Completed transfers: {metrics.completed_transfers}")
    print(f"Total events logged: {len(metrics.events)}")

    if metrics.completed_transfers > 0:
        avg_wait = metrics.get_average_wait_time()
        avg_transport = metrics.get_average_transport_time()

        print(f"\nAverage wait time (request to dispatch): {avg_wait:.2f} minutes")
        print(f"Average transport time: {avg_transport:.2f} minutes")

        # Calculate total time statistics
        total_times = [
            t.get_total_time()
            for t in metrics.transfer_requests
            if t.get_total_time() is not None
        ]
        if total_times:
            print(
                f"Average total time: {sum(total_times) / len(total_times):.2f} minutes"
            )
            print(f"Min total time: {min(total_times):.2f} minutes")
            print(f"Max total time: {max(total_times):.2f} minutes")

    # Priority breakdown
    priority_counts = {}
    for transfer in metrics.transfer_requests:
        priority = transfer.patient.priority.name
        priority_counts[priority] = priority_counts.get(priority, 0) + 1

    if priority_counts:
        print("\nTransfer priority breakdown:")
        for priority, count in sorted(priority_counts.items()):
            print(f"  {priority}: {count}")

    print("\n" + "=" * 60)


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Run AirMedSim patient transfer simulation"
    )
    parser.add_argument(
        "--config",
        default="config/simulation_config.yaml",
        help="Path to configuration file (default: config/simulation_config.yaml)",
    )
    parser.add_argument("--output", help="Path to save results (optional)")
    parser.add_argument(
        "--verbose", "-v", action="store_true", help="Enable verbose output"
    )

    args = parser.parse_args()

    try:
        # Load configuration
        print(f"Loading configuration from: {args.config}")
        config = load_config(args.config)

        print(f"Configuration loaded: {config}")
        print(f"  Duration: {config.simulation.duration_hours} hours")
        print(f"  Arrival rate: {config.demand.arrival_rate_per_hour} patients/hour")
        print(f"  Ambulances: {len(config.ambulances)}")
        print(f"  Hospitals: {len(config.hospitals)}")

        # Run simulation
        print("\nRunning simulation...")
        metrics = run_simulation(config)

        # Print results
        print_metrics_summary(metrics)

        # Save output if requested
        if args.output:
            output_path = Path(args.output)
            output_path.parent.mkdir(parents=True, exist_ok=True)

            import json

            # Prepare data for JSON export
            results = {
                "config": {
                    "duration_hours": config.simulation.duration_hours,
                    "arrival_rate": config.demand.arrival_rate_per_hour,
                    "replications": config.simulation.replications,
                    "random_seed": config.simulation.random_seed,
                },
                "summary": {
                    "total_requests": len(metrics.transfer_requests),
                    "completed": metrics.completed_transfers,
                    "avg_wait_time": metrics.get_average_wait_time(),
                    "avg_transport_time": metrics.get_average_transport_time(),
                },
                "events": metrics.events[:100],  # Limit events in export
            }

            with open(output_path, "w") as f:
                json.dump(results, f, indent=2)

            print(f"\nResults saved to: {output_path}")

    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"Error running simulation: {e}", file=sys.stderr)
        if args.verbose:
            import traceback

            traceback.print_exc()
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())

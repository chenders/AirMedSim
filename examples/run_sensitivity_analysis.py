"""
Example: Running sensitivity analysis on AirMedSim.

Demonstrates how to:
1. Run multiple replications to establish baseline with confidence intervals
2. Perform parameter sweeps to identify key drivers
3. Compare different dispatch strategies statistically
4. Generate tornado diagram data
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from airmedsim.utils.config import load_config
from airmedsim.core.entities import Hospital, Location
from airmedsim.simulation.multi_hospital_engine import run_multi_hospital_simulation
from airmedsim.simulation.dispatch import DispatchStrategy
from airmedsim.analysis.sensitivity import (
    run_replications,
    analyze_replications,
    parameter_sweep,
    compare_scenarios,
    create_tornado_data,
)
import json


def load_hospitals_from_config(config):
    """Helper to load hospitals from config."""
    hospitals = []
    for hosp_config in config.hospitals:
        # Support both 'latitude'/'longitude' and 'lat'/'lon' key names
        lat = hosp_config.get("latitude", hosp_config.get("lat"))
        lon = hosp_config.get("longitude", hosp_config.get("lon"))
        location = Location(
            latitude=lat,
            longitude=lon,
            name=hosp_config["name"],
            id=hosp_config["id"],
        )
        hospital = Hospital(
            id=hosp_config["id"],
            name=hosp_config["name"],
            location=location,
            total_beds=hosp_config["total_beds"],
            available_beds=hosp_config["available_beds"],
            trauma_level=hosp_config.get("trauma_level"),
        )
        hospital.type = hosp_config.get("type", "Unknown")
        hospital.has_emergency = hosp_config.get("has_emergency", True)
        hospitals.append(hospital)
    return hospitals


def simulation_wrapper(config, dispatch_strategy=DispatchStrategy.CLOSEST_AVAILABLE):
    """Wrapper function for running simulation."""
    hospitals = load_hospitals_from_config(config)
    return run_multi_hospital_simulation(config, hospitals, dispatch_strategy)


def example_baseline_with_confidence_intervals():
    """
    Example 1: Establish baseline performance with confidence intervals.

    Runs 30 replications to understand variability and establish
    statistically valid baseline metrics.
    """
    print("\n" + "=" * 70)
    print("EXAMPLE 1: Baseline Analysis with Confidence Intervals")
    print("=" * 70)

    # Load configuration
    config = load_config("config/montana_simulation.yaml")

    # Reduce duration for faster testing
    config.simulation.duration_hours = 24  # 1 day instead of 1 week

    print(f"\nRunning 30 replications of baseline scenario...")
    print(f"  Duration: {config.simulation.duration_hours} hours")
    print(f"  Dispatch strategy: CLOSEST_AVAILABLE")

    # Run replications
    results = run_replications(
        simulation_wrapper,
        config,
        num_replications=30,
        base_seed=42,
        dispatch_strategy=DispatchStrategy.CLOSEST_AVAILABLE,
    )

    # Analyze results
    analysis = analyze_replications(results, confidence_level=0.95)

    # Print results
    print("\n" + "-" * 70)
    print("RESULTS (95% Confidence Intervals):")
    print("-" * 70)

    for metric_name, stats in analysis.metrics.items():
        print(f"\n{metric_name.replace('_', ' ').title()}:")
        print(f"  Mean:   {stats['mean']:.2f}")
        print(f"  Std:    {stats['std']:.2f}")
        print(f"  95% CI: [{stats['ci_lower']:.2f}, {stats['ci_upper']:.2f}]")
        print(f"  Range:  [{stats['min']:.2f}, {stats['max']:.2f}]")

    return results, analysis


def example_parameter_sensitivity():
    """
    Example 2: Parameter sensitivity analysis.

    Varies key parameters to identify which have the biggest impact
    on wait times.
    """
    print("\n" + "=" * 70)
    print("EXAMPLE 2: Parameter Sensitivity Analysis")
    print("=" * 70)

    config = load_config("config/montana_simulation.yaml")
    config.simulation.duration_hours = 24

    sensitivity_results = []

    # 1. Vary arrival rate (±20%)
    print("\n1. Testing sensitivity to arrival rate...")
    base_rate = config.demand.arrival_rate_per_hour
    arrival_rates = [base_rate * 0.8, base_rate, base_rate * 1.2]

    def set_arrival_rate(cfg, value):
        cfg.demand.arrival_rate_per_hour = value

    result = parameter_sweep(
        simulation_wrapper,
        config,
        "arrival_rate",
        arrival_rates,
        set_arrival_rate,
        num_replications=5,  # Fewer reps for speed
        dispatch_strategy=DispatchStrategy.CLOSEST_AVAILABLE,
    )
    sensitivity_results.append(result)

    # 2. Vary ambulance speed (±20%)
    print("\n2. Testing sensitivity to ambulance speed...")
    base_speed = 55.0  # ALS speed
    speeds = [base_speed * 0.8, base_speed, base_speed * 1.2]

    def set_ambulance_speed(cfg, value):
        # Update all ambulance speeds proportionally
        for amb in cfg.ambulances:
            if amb.get("transport_mode") == "GROUND_ALS":
                amb["speed_mph"] = value

    result = parameter_sweep(
        simulation_wrapper,
        config,
        "ambulance_speed",
        speeds,
        set_ambulance_speed,
        num_replications=5,
        dispatch_strategy=DispatchStrategy.CLOSEST_AVAILABLE,
    )
    sensitivity_results.append(result)

    # 3. Vary dispatch time (±20%)
    print("\n3. Testing sensitivity to dispatch time...")
    base_dispatch = config.operations.dispatch_time_mean
    dispatch_times = [base_dispatch * 0.8, base_dispatch, base_dispatch * 1.2]

    def set_dispatch_time(cfg, value):
        cfg.operations.dispatch_time_mean = value

    result = parameter_sweep(
        simulation_wrapper,
        config,
        "dispatch_time",
        dispatch_times,
        set_dispatch_time,
        num_replications=5,
        dispatch_strategy=DispatchStrategy.CLOSEST_AVAILABLE,
    )
    sensitivity_results.append(result)

    # Print sensitivity ranking
    print("\n" + "-" * 70)
    print("SENSITIVITY RANKING (by impact on avg wait time):")
    print("-" * 70)

    sorted_results = sorted(
        sensitivity_results, key=lambda x: x.sensitivity_index, reverse=True
    )

    for i, result in enumerate(sorted_results, 1):
        print(
            f"{i}. {result.parameter_name}: sensitivity = {result.sensitivity_index:.3f}"
        )
        base_wait = result.base_metrics["avg_wait_time"]
        wait_times = [m["avg_wait_time"] for m in result.varied_metrics]
        min_wait = min(wait_times)
        max_wait = max(wait_times)
        print(
            f"   Wait time range: {min_wait:.1f} - {max_wait:.1f} min "
            f"(base: {base_wait:.1f} min)"
        )

    return sensitivity_results


def example_compare_dispatch_strategies():
    """
    Example 3: Compare dispatch strategies statistically.

    Tests whether different dispatch strategies produce
    statistically significant differences in performance.
    """
    print("\n" + "=" * 70)
    print("EXAMPLE 3: Statistical Comparison of Dispatch Strategies")
    print("=" * 70)

    config = load_config("config/montana_simulation.yaml")
    config.simulation.duration_hours = 24

    # Run replications for CLOSEST_AVAILABLE
    print("\nRunning CLOSEST_AVAILABLE strategy (15 replications)...")
    results_closest = run_replications(
        simulation_wrapper,
        config,
        num_replications=15,
        base_seed=42,
        dispatch_strategy=DispatchStrategy.CLOSEST_AVAILABLE,
    )

    # Run replications for LOAD_BALANCING
    print("\nRunning LOAD_BALANCING strategy (15 replications)...")
    results_load_balance = run_replications(
        simulation_wrapper,
        config,
        num_replications=15,
        base_seed=100,  # Different seed
        dispatch_strategy=DispatchStrategy.LOAD_BALANCING,
    )

    # Compare strategies
    comparison = compare_scenarios(
        results_closest,
        results_load_balance,
        metric="avg_wait_time",
        alpha=0.05,
    )

    # Print results
    print("\n" + "-" * 70)
    print("COMPARISON RESULTS:")
    print("-" * 70)
    print(f"Metric: {comparison['metric']}")
    print(f"\nClosest Available mean: {comparison['scenario_a_mean']:.2f} min")
    print(f"Load Balancing mean:    {comparison['scenario_b_mean']:.2f} min")
    print(
        f"Difference:             {comparison['difference']:.2f} min "
        f"({comparison['percent_change']:.1f}%)"
    )
    print(f"\nStatistical Test:")
    print(f"  t-statistic: {comparison['t_statistic']:.3f}")
    print(f"  p-value:     {comparison['p_value']:.4f}")
    print(f"  Significant: {'YES' if comparison['significant'] else 'NO'} (α=0.05)")
    print(f"\nEffect Size:")
    print(f"  Cohen's d:   {comparison['cohens_d']:.3f} ({comparison['effect_size']})")

    return comparison


def example_tornado_diagram():
    """
    Example 4: Generate tornado diagram data.

    Creates data structure for visualizing parameter sensitivity.
    """
    print("\n" + "=" * 70)
    print("EXAMPLE 4: Tornado Diagram Data")
    print("=" * 70)

    # Run parameter sweeps (using cached results from Example 2 if available)
    # For this example, we'll create mock data
    print("\nGenerating sensitivity results for tornado diagram...")

    config = load_config("config/montana_simulation.yaml")
    config.simulation.duration_hours = 24

    # Quick sweep of a few parameters
    sensitivity_results = []

    # Arrival rate
    def set_arrival_rate(cfg, value):
        cfg.demand.arrival_rate_per_hour = value

    result = parameter_sweep(
        simulation_wrapper,
        config,
        "Arrival Rate",
        [4.0, 5.0, 6.0],
        set_arrival_rate,
        num_replications=3,
        dispatch_strategy=DispatchStrategy.CLOSEST_AVAILABLE,
    )
    sensitivity_results.append(result)

    # Dispatch time
    def set_dispatch_time(cfg, value):
        cfg.operations.dispatch_time_mean = value

    result = parameter_sweep(
        simulation_wrapper,
        config,
        "Dispatch Time",
        [4.0, 5.0, 6.0],
        set_dispatch_time,
        num_replications=3,
        dispatch_strategy=DispatchStrategy.CLOSEST_AVAILABLE,
    )
    sensitivity_results.append(result)

    # Generate tornado data
    tornado_data = create_tornado_data(sensitivity_results, metric="avg_wait_time")

    # Print results
    print("\n" + "-" * 70)
    print("TORNADO DIAGRAM DATA (sorted by impact):")
    print("-" * 70)

    for item in tornado_data:
        print(f"\n{item['parameter']}:")
        print(f"  Low change:  {item['low_change']:+.1f}%")
        print(f"  High change: {item['high_change']:+.1f}%")
        print(f"  Total range: {item['range']:.1f}%")

    # Save to file for visualization
    output_file = Path(__file__).parent.parent / "results" / "tornado_data.json"
    output_file.parent.mkdir(exist_ok=True)

    with open(output_file, "w") as f:
        json.dump(tornado_data, f, indent=2)

    print(f"\n✓ Tornado data saved to: {output_file}")

    return tornado_data


if __name__ == "__main__":
    print("\n" + "=" * 70)
    print("AirMedSim Sensitivity Analysis Examples")
    print("=" * 70)
    print("\nThis script demonstrates sensitivity analysis capabilities.")
    print("Note: Examples use reduced simulation duration for speed.")
    print("\nRunning all examples...")

    # Run examples
    try:
        # Example 1: Baseline
        (
            baseline_results,
            baseline_analysis,
        ) = example_baseline_with_confidence_intervals()

        # Example 2: Parameter sensitivity
        sensitivity_results = example_parameter_sensitivity()

        # Example 3: Compare strategies
        comparison = example_compare_dispatch_strategies()

        # Example 4: Tornado diagram
        tornado_data = example_tornado_diagram()

        print("\n" + "=" * 70)
        print("✓ All examples completed successfully!")
        print("=" * 70)

    except Exception as e:
        print(f"\n✗ Error running examples: {e}")
        import traceback

        traceback.print_exc()
        sys.exit(1)

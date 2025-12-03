"""
Example: Validating simulation against historical EMS data.

Demonstrates how to:
1. Import historical transfer data from CSV
2. Run simulation with matching parameters
3. Perform statistical validation tests
4. Generate validation report
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from airmedsim.validation.data_import import DataImporter, create_sample_dataset
from airmedsim.validation.statistical_tests import (
    validate_simulation_against_historical,
    compare_distributions_ks,
)
from airmedsim.utils.config import load_config
from airmedsim.core.entities import Hospital, Location
from airmedsim.simulation.multi_hospital_engine import run_multi_hospital_simulation
from airmedsim.simulation.dispatch import DispatchStrategy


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


def example_validate_with_sample_data():
    """
    Example 1: Validate simulation using synthetic historical data.

    This demonstrates the validation workflow using generated data.
    """
    print("\n" + "=" * 70)
    print("EXAMPLE 1: Validation with Sample Data")
    print("=" * 70)

    # Create sample historical dataset
    print("\n1. Creating sample historical dataset...")
    historical_data = create_sample_dataset(num_transfers=200)

    print(f"   Generated {len(historical_data.transfers)} historical transfers")

    # Show summary statistics
    stats = historical_data.get_summary_statistics()
    print("\n   Historical Data Summary:")
    print(f"   - Completion rate: {stats['completion_rate']*100:.1f}%")
    print(f"   - Avg wait time: {stats['avg_wait_time_minutes']:.1f} min")
    print(f"   - Avg transport time: {stats['avg_transport_time_minutes']:.1f} min")

    # Run simulation
    print("\n2. Running simulation...")
    config = load_config("config/montana_simulation.yaml")
    config.simulation.duration_hours = 24  # 1 day for faster testing

    hospitals = load_hospitals_from_config(config)
    simulation_metrics = run_multi_hospital_simulation(
        config, hospitals, DispatchStrategy.CLOSEST_AVAILABLE
    )

    print(f"   Simulation complete: {simulation_metrics.completed_transfers} transfers")

    # Validate
    print("\n3. Performing statistical validation...")
    validation_report = validate_simulation_against_historical(
        historical_data, simulation_metrics, alpha=0.05
    )

    # Print results
    print("\n" + "-" * 70)
    print(validation_report.summary)
    print("-" * 70)

    return validation_report


def example_import_from_csv():
    """
    Example 2: Import historical data from CSV file.

    Shows how to map custom column names to standard schema.
    """
    print("\n" + "=" * 70)
    print("EXAMPLE 2: Importing from CSV")
    print("=" * 70)

    # Define column mapping (maps your CSV columns to standard names)
    column_mapping = {
        "incident_id": "Incident_Number",  # Your column -> Standard name
        "call_received_time": "Call_DateTime",
        "dispatch_time": "Dispatch_DateTime",
        "arrived_at_destination_time": "Destination_Arrival_DateTime",
        "patient_acuity": "Patient_Priority",
        "origin_facility_name": "From_Hospital",
        "destination_facility_name": "To_Hospital",
    }

    # Create importer (prefixed with _ to indicate it's for demonstration only)
    _importer = DataImporter(column_mapping=column_mapping)  # noqa: F841

    # Note: This example assumes you have a CSV file
    # For demonstration, we'll show the structure
    print("\nColumn Mapping Example:")
    print("  Your CSV columns -> Standard fields")
    for standard, custom in column_mapping.items():
        print(f"    {custom:30s} -> {standard}")

    print("\nTo import your CSV file:")
    print("  dataset = importer.import_from_csv(")
    print("      file_path='path/to/your/data.csv',")
    print("      dataset_name='Q1 2024 Transfers',")
    print("      dataset_description='Historical transfers from Q1 2024',")
    print("      region='Montana',")
    print("      date_format='%Y-%m-%d %H:%M:%S'")
    print("  )")

    print("\nRequired CSV columns (after mapping):")
    print("  - incident_id (required)")
    print("  - call_received_time (required)")
    print("  - dispatch_time (recommended)")
    print("  - arrived_at_destination_time (recommended)")
    print("  - patient_acuity (optional)")
    print("  - origin_facility_name (optional)")
    print("  - destination_facility_name (optional)")


def example_detailed_comparison():
    """
    Example 3: Detailed metric-by-metric comparison.

    Shows how to perform individual statistical tests.
    """
    print("\n" + "=" * 70)
    print("EXAMPLE 3: Detailed Metric Comparison")
    print("=" * 70)

    # Create datasets
    print("\n1. Generating comparison data...")
    historical_data = create_sample_dataset(num_transfers=100)

    config = load_config("config/montana_simulation.yaml")
    config.simulation.duration_hours = 24
    hospitals = load_hospitals_from_config(config)
    simulation_metrics = run_multi_hospital_simulation(
        config, hospitals, DispatchStrategy.CLOSEST_AVAILABLE
    )

    # Extract specific metrics
    hist_wait_times = [
        t.calculate_wait_time_minutes()
        for t in historical_data.transfers
        if t.calculate_wait_time_minutes() is not None
    ]

    sim_wait_times = [
        t.get_wait_time()
        for t in simulation_metrics.transfer_requests
        if t.get_wait_time() is not None
    ]

    # Perform K-S test
    print("\n2. Kolmogorov-Smirnov Test for Wait Times:")
    ks_result = compare_distributions_ks(
        hist_wait_times, sim_wait_times, "wait_time_minutes", alpha=0.05
    )

    print(f"\n   Test Statistic: {ks_result.test_statistic:.4f}")
    print(f"   P-value: {ks_result.p_value:.4f}")
    print(
        f"   Result: {'FAIL - Distributions differ' if ks_result.significant else 'PASS - Distributions match'}"
    )

    print(f"\n   Historical Mean: {ks_result.historical_mean:.2f} minutes")
    print(f"   Simulation Mean: {ks_result.simulation_mean:.2f} minutes")
    print(
        f"   Difference: {ks_result.difference:.2f} minutes ({ks_result.percent_difference:+.1f}%)"
    )

    print(f"\n   Historical Std: {ks_result.additional_stats['historical_std']:.2f}")
    print(f"   Simulation Std: {ks_result.additional_stats['simulation_std']:.2f}")

    return ks_result


def example_validation_report_export():
    """
    Example 4: Export validation report for documentation.
    """
    print("\n" + "=" * 70)
    print("EXAMPLE 4: Exporting Validation Report")
    print("=" * 70)

    # Run validation
    historical_data = create_sample_dataset(num_transfers=150)
    config = load_config("config/montana_simulation.yaml")
    config.simulation.duration_hours = 24

    hospitals = load_hospitals_from_config(config)
    simulation_metrics = run_multi_hospital_simulation(
        config, hospitals, DispatchStrategy.LOAD_BALANCING
    )

    validation_report = validate_simulation_against_historical(
        historical_data, simulation_metrics
    )

    # Export to file
    output_path = Path(__file__).parent.parent / "results" / "validation_report.txt"
    output_path.parent.mkdir(exist_ok=True)

    with open(output_path, "w") as f:
        f.write("=" * 70 + "\n")
        f.write("SIMULATION VALIDATION REPORT\n")
        f.write("=" * 70 + "\n\n")
        f.write(validation_report.summary)
        f.write("\n\n")
        f.write("=" * 70 + "\n")
        f.write("DETAILED RESULTS\n")
        f.write("=" * 70 + "\n\n")

        for result in validation_report.validation_results:
            f.write(f"\n{result.test_name}: {result.metric_name}\n")
            f.write(f"  Historical: {result.historical_mean:.2f}\n")
            f.write(f"  Simulation: {result.simulation_mean:.2f}\n")
            f.write(
                f"  Difference: {result.difference:.2f} ({result.percent_difference:+.1f}%)\n"
            )
            f.write(f"  Test Stat: {result.test_statistic:.4f}\n")
            f.write(f"  P-value: {result.p_value:.4f}\n")
            f.write(
                f"  Result: {'SIGNIFICANT DIFFERENCE' if result.significant else 'NO SIGNIFICANT DIFFERENCE'}\n"
            )

    print(f"\n✓ Validation report saved to: {output_path}")

    return output_path


if __name__ == "__main__":
    print("\n" + "=" * 70)
    print("AirMedSim Historical Validation Examples")
    print("=" * 70)
    print("\nThese examples demonstrate how to validate simulation results")
    print("against historical EMS data using statistical tests.")

    try:
        # Example 1: Basic validation
        validation_report = example_validate_with_sample_data()

        # Example 2: CSV import
        example_import_from_csv()

        # Example 3: Detailed comparison
        ks_result = example_detailed_comparison()

        # Example 4: Export report
        report_path = example_validation_report_export()

        print("\n" + "=" * 70)
        print("✓ All examples completed successfully!")
        print("=" * 70)

        # Summary
        print("\nKey Takeaways:")
        print(
            "  1. Use DataImporter to load CSV/Excel files with custom column mapping"
        )
        print(
            "  2. Use validate_simulation_against_historical() for comprehensive testing"
        )
        print("  3. K-S test checks if distributions match (p > 0.05 = good)")
        print("  4. Overall validation passes if majority of distribution tests pass")
        print("\nNext Steps:")
        print("  - Import your actual historical EMS data")
        print("  - Run validation with different dispatch strategies")
        print("  - Use results to calibrate simulation parameters")
        print("  - Document validation for stakeholders")

    except Exception as e:
        print(f"\n✗ Error running examples: {e}")
        import traceback

        traceback.print_exc()
        sys.exit(1)

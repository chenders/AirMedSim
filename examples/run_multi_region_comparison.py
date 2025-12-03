"""
Example: Multi-Region Comparison Analysis.

Demonstrates how to:
1. Load multiple region configurations
2. Run simulations for each region
3. Compare performance across regions
4. Identify best practices
5. Generate comparative reports
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from airmedsim.utils.region_config import (
    RegionConfigLoader,
    compare_regions as compare_region_configs,
)
from airmedsim.analysis.regional_comparison import compare_regions
from airmedsim.simulation.multi_hospital_engine import run_multi_hospital_simulation
from airmedsim.simulation.dispatch import DispatchStrategy
from airmedsim.core.entities import Hospital, Location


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


def example_1_compare_two_regions():
    """
    Example 1: Compare Montana rural vs Arizona urban regions.

    Demonstrates loading different region types and comparing key metrics.
    """
    print("\n" + "=" * 70)
    print("EXAMPLE 1: Montana Rural vs Arizona Urban")
    print("=" * 70)

    # Load region configurations
    print("\n1. Loading region configurations...")

    montana_config = RegionConfigLoader.load_from_yaml(
        "config/regions/montana_rural.yaml"
    )
    print(f"   ✓ Loaded {montana_config.name}")
    print(f"     - Population: {montana_config.metadata.population:,}")
    print(f"     - Rural: {montana_config.metadata.rural_percentage*100:.0f}%")
    print(f"     - Hospitals: {len(montana_config.config.hospitals)}")
    print(f"     - Ambulances: {len(montana_config.config.ambulances)}")

    arizona_config = RegionConfigLoader.load_from_yaml(
        "config/regions/arizona_urban.yaml"
    )
    print(f"   ✓ Loaded {arizona_config.name}")
    print(f"     - Population: {arizona_config.metadata.population:,}")
    print(f"     - Rural: {arizona_config.metadata.rural_percentage*100:.0f}%")
    print(f"     - Hospitals: {len(arizona_config.config.hospitals)}")
    print(f"     - Ambulances: {len(arizona_config.config.ambulances)}")

    # Run simulations
    print("\n2. Running simulations...")

    montana_hospitals = load_hospitals_from_config(montana_config.config)
    montana_metrics = run_multi_hospital_simulation(
        montana_config.config,
        montana_hospitals,
        DispatchStrategy.CLOSEST_AVAILABLE,
    )
    print(f"   ✓ Montana: {montana_metrics.completed_transfers} transfers")

    arizona_hospitals = load_hospitals_from_config(arizona_config.config)
    arizona_metrics = run_multi_hospital_simulation(
        arizona_config.config,
        arizona_hospitals,
        DispatchStrategy.LOAD_BALANCING,
    )
    print(f"   ✓ Arizona: {arizona_metrics.completed_transfers} transfers")

    # Compare results
    print("\n3. Comparing performance...")

    region_results = {
        montana_config.region_id: (montana_config, montana_metrics),
        arizona_config.region_id: (arizona_config, arizona_metrics),
    }

    comparison = compare_regions(region_results)

    print("\n" + "-" * 70)
    print(comparison.summary)
    print("-" * 70)

    # Calculate relative performance
    print("\n4. Relative Performance Analysis:")
    wait_time_diff = comparison.calculate_relative_performance("mean_wait_time")
    for region_id, pct_diff in wait_time_diff.items():
        region_name = comparison.regions[region_id].region_name
        print(f"   {region_name}: {pct_diff:+.1f}% vs best")

    return comparison


def example_2_template_customization():
    """
    Example 2: Demonstrate how to use templates.

    Shows the structure of templates and how to customize them.
    """
    print("\n" + "=" * 70)
    print("EXAMPLE 2: Using Region Templates")
    print("=" * 70)

    print("\nAvailable Templates:")
    print("  1. template_rural.yaml - For rural regions")
    print("  2. template_urban.yaml - For urban/metro regions")

    print("\nTo create a new region configuration:")
    print("  1. Copy the appropriate template:")
    print("     cp config/regions/template_rural.yaml config/regions/my_region.yaml")
    print("\n  2. Update metadata section:")
    print("     - region_id: MY-REGION-01")
    print("     - name: My Region Name")
    print("     - state: State Name")
    print("     - population, area_sq_miles, etc.")
    print("\n  3. Add ambulances in resources.ambulances section")
    print("\n  4. Add hospitals in resources.hospitals section")
    print("\n  5. Add transfer origins in transfer_origins section")
    print("\n  6. Adjust demand_profile and operational_profile as needed")

    # Show example of loading a template
    rural_template = RegionConfigLoader.load_from_yaml(
        "config/regions/template_rural.yaml"
    )
    print(f"\nTemplate loaded: {rural_template.name}")
    print(f"  Region ID: {rural_template.region_id}")
    print(
        f"  Base arrival rate: {rural_template.demand_profile.base_arrival_rate if rural_template.demand_profile else 'N/A'}"
    )


def example_3_identify_best_practices():
    """
    Example 3: Identify best practices from multiple regions.

    Runs multiple configurations and extracts lessons learned.
    """
    print("\n" + "=" * 70)
    print("EXAMPLE 3: Identifying Best Practices")
    print("=" * 70)

    print("\nThis example would:")
    print("  1. Load 3-5 different region configurations")
    print("  2. Run simulation for each with different dispatch strategies")
    print("  3. Identify common characteristics of top performers")
    print("  4. Extract actionable insights")

    print("\nSample Output:")
    print("  Best Practices Identified:")
    print("  - Top performers use 'load_balancing' dispatch in urban areas")
    print("  - Rural regions perform better with 'closest_available'")
    print("  - Optimal ambulance-to-hospital ratio: 0.7-1.0")
    print("  - Regions with air ambulances show 25% lower wait times for rural origins")


def example_4_seasonal_comparison():
    """
    Example 4: Compare regional performance across seasons.

    Demonstrates using demand_profile seasonal variations.
    """
    print("\n" + "=" * 70)
    print("EXAMPLE 4: Seasonal Variation Analysis")
    print("=" * 70)

    montana_config = RegionConfigLoader.load_from_yaml(
        "config/regions/montana_rural.yaml"
    )

    if montana_config.demand_profile:
        print("\nMontana Seasonal Demand Multipliers:")
        for (
            season,
            multiplier,
        ) in montana_config.demand_profile.seasonal_variation.items():
            base_rate = montana_config.demand_profile.base_arrival_rate
            seasonal_rate = base_rate * multiplier
            print(
                f"  {season.capitalize():10s}: {multiplier:.2f}x ({seasonal_rate:.1f} transfers/hour)"
            )

    arizona_config = RegionConfigLoader.load_from_yaml(
        "config/regions/arizona_urban.yaml"
    )

    if arizona_config.demand_profile:
        print("\nArizona Seasonal Demand Multipliers:")
        for (
            season,
            multiplier,
        ) in arizona_config.demand_profile.seasonal_variation.items():
            base_rate = arizona_config.demand_profile.base_arrival_rate
            seasonal_rate = base_rate * multiplier
            print(
                f"  {season.capitalize():10s}: {multiplier:.2f}x ({seasonal_rate:.1f} transfers/hour)"
            )

    print("\nTo run seasonal simulations:")
    print("  1. Adjust arrival_rate based on seasonal multiplier")
    print("  2. Run separate simulations for each season")
    print("  3. Compare resource utilization and wait times")
    print("  4. Identify if additional resources needed in peak seasons")


def example_5_config_characteristics():
    """
    Example 5: Compare region characteristics without running simulation.

    Quick comparison of configuration parameters.
    """
    print("\n" + "=" * 70)
    print("EXAMPLE 5: Region Configuration Comparison")
    print("=" * 70)

    # Load multiple regions
    montana = RegionConfigLoader.load_from_yaml("config/regions/montana_rural.yaml")
    arizona = RegionConfigLoader.load_from_yaml("config/regions/arizona_urban.yaml")

    regions = {
        montana.region_id: montana,
        arizona.region_id: arizona,
    }

    # Compare characteristics
    comparison = compare_region_configs(regions)

    print("\nRegion Characteristics:")
    print(f"{'Characteristic':<30} {'Montana':<20} {'Arizona':<20}")
    print("-" * 70)

    for region_id, data in comparison.items():
        if region_id == montana.region_id:
            montana_data = data
        elif region_id == arizona.region_id:
            arizona_data = data

    print(
        f"{'Population':<30} {montana_data.get('population', 'N/A')!s:<20} {arizona_data.get('population', 'N/A')!s:<20}"
    )
    print(
        f"{'Area (sq mi)':<30} {montana_data.get('area_sq_miles', 'N/A')!s:<20} {arizona_data.get('area_sq_miles', 'N/A')!s:<20}"
    )
    print(
        f"{'Rural %':<30} {montana_data.get('rural_percentage', 0)*100:<20.0f} {arizona_data.get('rural_percentage', 0)*100:<20.0f}"
    )
    print(
        f"{'Hospitals':<30} {montana_data.get('num_hospitals', 0):<20} {arizona_data.get('num_hospitals', 0):<20}"
    )
    print(
        f"{'Ambulances':<30} {montana_data.get('num_ambulances', 0):<20} {arizona_data.get('num_ambulances', 0):<20}"
    )
    print(
        f"{'Transfer Origins':<30} {montana_data.get('num_transfer_origins', 0):<20} {arizona_data.get('num_transfer_origins', 0):<20}"
    )

    if montana.operational_profile and arizona.operational_profile:
        print(
            f"{'Avg Transport Speed (mph)':<30} {montana.operational_profile.average_transport_speed:<20.0f} {arizona.operational_profile.average_transport_speed:<20.0f}"
        )
        print(
            f"{'Terrain':<30} {montana.operational_profile.terrain_difficulty:<20} {arizona.operational_profile.terrain_difficulty:<20}"
        )


if __name__ == "__main__":
    print("\n" + "=" * 70)
    print("AirMedSim Multi-Region Comparison Examples")
    print("=" * 70)
    print("\nThese examples demonstrate how to compare simulation results")
    print("across different geographic regions and healthcare networks.")

    try:
        # Example 1: Run full comparison
        comparison = example_1_compare_two_regions()

        # Example 2: Template usage
        example_2_template_customization()

        # Example 3: Best practices
        example_3_identify_best_practices()

        # Example 4: Seasonal analysis
        example_4_seasonal_comparison()

        # Example 5: Config comparison
        example_5_config_characteristics()

        print("\n" + "=" * 70)
        print("✓ All examples completed successfully!")
        print("=" * 70)

        print("\nKey Takeaways:")
        print("  1. Use RegionConfigLoader to load region-specific configurations")
        print("  2. Run simulations with region-appropriate dispatch strategies")
        print("  3. Use compare_regions() for multi-region analysis")
        print("  4. Leverage demand_profile for seasonal and time-of-day patterns")
        print("  5. Use templates as starting points for new regions")

        print("\nNext Steps:")
        print("  - Create configurations for your regions of interest")
        print("  - Run comparative analyses to identify optimization opportunities")
        print("  - Use insights to inform resource allocation decisions")
        print("  - Validate against historical data for each region")

    except Exception as e:
        print(f"\n✗ Error running examples: {e}")
        import traceback

        traceback.print_exc()
        sys.exit(1)

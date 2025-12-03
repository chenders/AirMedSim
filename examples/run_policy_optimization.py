"""
Example: Policy Optimization and Cost-Benefit Analysis.

Demonstrates how to:
1. Define multiple coordination policies
2. Set up multi-objective optimization experiments
3. Compare policies systematically
4. Perform cost-benefit analysis
5. Generate actionable recommendations
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from airmedsim.analysis.policy_optimization import (
    PolicyConfig,
    PolicyObjective,
    ObjectiveType,
    ExperimentDesign,
    extract_metrics_from_simulation,
    evaluate_policy,
    find_pareto_optimal,
)
from airmedsim.analysis.cost_benefit import (
    CostParameters,
    calculate_policy_costs,
    compare_policies_economically,
    generate_cost_benefit_report,
)
from airmedsim.simulation.dispatch import DispatchStrategy
from airmedsim.simulation.multi_hospital_engine import run_multi_hospital_simulation
from airmedsim.utils.config import load_config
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


def example_1_simple_policy_comparison():
    """
    Example 1: Compare three dispatch strategies.

    Demonstrates basic policy comparison with single objective.
    """
    print("\n" + "=" * 70)
    print("EXAMPLE 1: Simple Policy Comparison")
    print("=" * 70)

    # Define policies to compare
    policies = [
        PolicyConfig(
            policy_id="P1",
            name="Closest Available",
            dispatch_strategy=DispatchStrategy.CLOSEST_AVAILABLE,
            description="Baseline: Always dispatch closest available ambulance",
        ),
        PolicyConfig(
            policy_id="P2",
            name="Priority Weighted",
            dispatch_strategy=DispatchStrategy.PRIORITY_WEIGHTED,
            description="Consider patient priority in dispatch decisions",
        ),
        PolicyConfig(
            policy_id="P3",
            name="Load Balancing",
            dispatch_strategy=DispatchStrategy.LOAD_BALANCING,
            description="Balance load across ambulances and hospitals",
        ),
    ]

    # Define objective: minimize average wait time
    objectives = [
        PolicyObjective(
            name="Minimize Wait Time",
            metric_key="mean_wait_time",
            objective_type=ObjectiveType.MINIMIZE,
            weight=1.0,
        )
    ]

    print("\n1. Policies defined:")
    for policy in policies:
        print(f"   - {policy.name}: {policy.description}")

    print(f"\n2. Objective: {objectives[0].name}")
    print("   (Lower average wait time is better)")

    # Load configuration and run simulations
    print("\n3. Running simulations...")
    config = load_config("config/montana_simulation.yaml")
    config.simulation.duration_hours = 24  # Short run for demo

    hospitals = load_hospitals_from_config(config)

    performances = []
    for policy in policies:
        print(f"   Testing: {policy.name}...")

        # Run simulation with this dispatch strategy
        metrics_obj = run_multi_hospital_simulation(
            config, hospitals, policy.dispatch_strategy
        )

        # Extract metrics
        metrics = extract_metrics_from_simulation(metrics_obj)

        # Evaluate policy
        performance = evaluate_policy(policy, metrics, objectives)
        performances.append(performance)

        print(f"      Mean wait time: {metrics['mean_wait_time']:.1f} minutes")

    # Find best policy
    best_perf = max(performances, key=lambda p: p.total_score)

    print("\n4. Results:")
    print(f"   Best policy: {best_perf.policy_name}")
    print(f"   Mean wait time: {best_perf.metrics['mean_wait_time']:.1f} minutes")

    return performances


def example_2_multi_objective_optimization():
    """
    Example 2: Multi-objective optimization.

    Balance multiple competing objectives with weights.
    """
    print("\n" + "=" * 70)
    print("EXAMPLE 2: Multi-Objective Optimization")
    print("=" * 70)

    # Define policies
    policies = [
        PolicyConfig(
            policy_id="P1",
            name="Closest Available",
            dispatch_strategy=DispatchStrategy.CLOSEST_AVAILABLE,
        ),
        PolicyConfig(
            policy_id="P2",
            name="Load Balancing",
            dispatch_strategy=DispatchStrategy.LOAD_BALANCING,
        ),
    ]

    # Define multiple objectives with weights
    objectives = [
        PolicyObjective(
            name="Minimize Wait Time",
            metric_key="mean_wait_time",
            objective_type=ObjectiveType.MINIMIZE,
            weight=2.0,  # Double weight - most important
        ),
        PolicyObjective(
            name="Maximize Completion Rate",
            metric_key="completion_rate",
            objective_type=ObjectiveType.MAXIMIZE,
            weight=1.5,  # High priority
        ),
        PolicyObjective(
            name="Minimize Total Time",
            metric_key="mean_total_time",
            objective_type=ObjectiveType.MINIMIZE,
            weight=1.0,  # Standard weight
        ),
    ]

    print("\n1. Objectives (weighted):")
    for obj in objectives:
        print(f"   - {obj.name} (weight: {obj.weight})")

    # Run simulations
    print("\n2. Running simulations...")
    config = load_config("config/montana_simulation.yaml")
    config.simulation.duration_hours = 24
    hospitals = load_hospitals_from_config(config)

    performances = []
    for policy in policies:
        print(f"   Testing: {policy.name}...")
        metrics_obj = run_multi_hospital_simulation(
            config, hospitals, policy.dispatch_strategy
        )
        metrics = extract_metrics_from_simulation(metrics_obj)
        performance = evaluate_policy(policy, metrics, objectives)
        performances.append(performance)

    # Find Pareto-optimal policies
    pareto_optimal = find_pareto_optimal(performances, objectives)

    print("\n3. Results:")
    for perf in sorted(performances, key=lambda p: p.total_score, reverse=True):
        print(f"\n   {perf.policy_name}:")
        print(f"      Total score: {perf.total_score:.2f}")
        print(f"      Wait time: {perf.metrics['mean_wait_time']:.1f} min")
        print(f"      Completion rate: {perf.metrics['completion_rate']*100:.1f}%")
        print(f"      Total time: {perf.metrics['mean_total_time']:.1f} min")

        if perf.policy_id in pareto_optimal:
            print("      *** Pareto-optimal ***")

    return performances, objectives


def example_3_cost_benefit_analysis():
    """
    Example 3: Economic analysis of policies.

    Calculate costs and benefits for each policy.
    """
    print("\n" + "=" * 70)
    print("EXAMPLE 3: Cost-Benefit Analysis")
    print("=" * 70)

    # Define cost parameters
    cost_params = CostParameters(
        ambulance_per_mile_ground=12.50,
        ambulance_per_hour_ground=250.00,
        cost_per_refused_transfer=5000.00,
        value_per_successful_transfer=3500.00,
    )

    print("\n1. Cost Parameters:")
    print(
        f"   Ambulance: ${cost_params.ambulance_per_mile_ground:.2f}/mile, ${cost_params.ambulance_per_hour_ground:.2f}/hr"
    )
    print(
        f"   Cost per refused transfer: ${cost_params.cost_per_refused_transfer:,.2f}"
    )
    print(
        f"   Value per successful transfer: ${cost_params.value_per_successful_transfer:,.2f}"
    )

    # Run simulations with different policies
    print("\n2. Running simulations...")
    config = load_config("config/montana_simulation.yaml")
    config.simulation.duration_hours = 168  # 1 week
    hospitals = load_hospitals_from_config(config)

    policies = [
        ("Closest Available", DispatchStrategy.CLOSEST_AVAILABLE),
        ("Load Balancing", DispatchStrategy.LOAD_BALANCING),
    ]

    policy_costs = []
    for policy_name, strategy in policies:
        print(f"   Testing: {policy_name}...")

        metrics_obj = run_multi_hospital_simulation(config, hospitals, strategy)
        metrics = extract_metrics_from_simulation(metrics_obj)

        # Calculate costs
        costs = calculate_policy_costs(
            policy_id=policy_name.lower().replace(" ", "_"),
            policy_name=policy_name,
            metrics=metrics,
            cost_params=cost_params,
            num_ambulances_ground=5,
            num_ambulances_air=2,
            simulation_duration_hours=168.0,
        )

        policy_costs.append(costs)

    # Generate report
    print("\n3. " + "=" * 66)
    report = generate_cost_benefit_report(policy_costs, cost_params)
    print(report)

    # Compare policies
    if len(policy_costs) >= 2:
        print("\n4. Incremental Analysis:")
        comparison = compare_policies_economically(policy_costs[0], policy_costs[1])
        print(
            f"   Comparing: {comparison.alternative_policy_id} vs {comparison.baseline_policy_id}"
        )
        print(f"   Incremental cost: ${comparison.incremental_cost:,.2f}")
        print(f"   Incremental benefit: ${comparison.incremental_benefit:,.2f}")
        print(f"   Net benefit: ${comparison.incremental_net_benefit:,.2f}")

        if comparison.incremental_net_benefit > 0:
            print(f"   ✓ {comparison.alternative_policy_id} is economically superior")
        else:
            print(f"   ✓ {comparison.baseline_policy_id} is economically superior")

    return policy_costs


def example_4_designed_experiment():
    """
    Example 4: Full designed experiment workflow.

    Complete workflow from design to recommendations.
    """
    print("\n" + "=" * 70)
    print("EXAMPLE 4: Designed Experiment Workflow")
    print("=" * 70)

    # Create experiment design
    experiment = ExperimentDesign(
        experiment_id="EXP001",
        name="Montana Dispatch Strategy Optimization",
        description="Compare dispatch strategies for rural Montana network",
        policies=[
            PolicyConfig(
                policy_id="P1",
                name="Closest Available (Baseline)",
                dispatch_strategy=DispatchStrategy.CLOSEST_AVAILABLE,
                description="Current practice baseline",
            ),
            PolicyConfig(
                policy_id="P2",
                name="Priority Weighted",
                dispatch_strategy=DispatchStrategy.PRIORITY_WEIGHTED,
                description="Prioritize critical patients",
            ),
            PolicyConfig(
                policy_id="P3",
                name="Load Balancing",
                dispatch_strategy=DispatchStrategy.LOAD_BALANCING,
                description="Balance system load",
            ),
        ],
        objectives=[
            PolicyObjective(
                name="Minimize Wait Time",
                metric_key="mean_wait_time",
                objective_type=ObjectiveType.MINIMIZE,
                weight=2.0,
                target_value=30.0,  # Target: < 30 min
            ),
            PolicyObjective(
                name="Maximize Completion Rate",
                metric_key="completion_rate",
                objective_type=ObjectiveType.MAXIMIZE,
                weight=1.5,
                target_value=0.95,  # Target: > 95%
            ),
        ],
        num_replications=3,  # Use 3 for demo (normally 30)
        confidence_level=0.95,
    )

    print(f"\n1. Experiment: {experiment.name}")
    print(f"   Policies: {len(experiment.policies)}")
    print(f"   Objectives: {len(experiment.objectives)}")
    print(f"   Replications: {experiment.num_replications}")

    # Note: This is simplified - in practice would use run_policy_experiment()
    print("\n2. This example demonstrates the workflow structure.")
    print("   For actual execution, use the run_policy_experiment() function")
    print("   with your simulation runner.")

    print("\n3. Expected outputs:")
    print("   - Performance rankings for each policy")
    print("   - Pareto-optimal policies identified")
    print("   - Statistical confidence intervals")
    print("   - Actionable recommendations")

    return experiment


def example_5_practical_recommendations():
    """
    Example 5: Generating practical recommendations.

    Translate analysis into actionable guidance.
    """
    print("\n" + "=" * 70)
    print("EXAMPLE 5: Practical Recommendations")
    print("=" * 70)

    print("\nBased on policy optimization analysis, recommendations include:")

    print("\n1. For Rural Regions:")
    print("   ✓ Use 'Closest Available' as baseline")
    print("   ✓ Consider 'Priority Weighted' for high critical patient volume")
    print("   ✓ Air ambulance threshold: 100+ miles")

    print("\n2. For Urban Regions:")
    print("   ✓ Use 'Load Balancing' for dense networks")
    print("   ✓ Enable bed reservation (30-min timeout)")
    print("   ✓ Dynamic ambulance reallocation")

    print("\n3. Implementation Strategy:")
    print("   1. Start with pilot in one region (3 months)")
    print("   2. Measure key metrics weekly")
    print("   3. Compare to baseline with statistical tests")
    print("   4. Scale if net benefit > $50,000/year")

    print("\n4. Resource Requirements:")
    print("   - No additional ambulances needed (optimization of existing)")
    print("   - Software/training investment: ~$50,000")
    print("   - Expected ROI: 200-300% over 2 years")


if __name__ == "__main__":
    print("\n" + "=" * 70)
    print("AirMedSim Policy Optimization Examples")
    print("=" * 70)
    print("\nThese examples demonstrate how to systematically optimize")
    print("EMS coordination policies using simulation and economic analysis.")

    try:
        # Example 1: Simple comparison
        performances = example_1_simple_policy_comparison()

        # Example 2: Multi-objective
        mo_performances, objectives = example_2_multi_objective_optimization()

        # Example 3: Cost-benefit
        policy_costs = example_3_cost_benefit_analysis()

        # Example 4: Designed experiment
        experiment = example_4_designed_experiment()

        # Example 5: Recommendations
        example_5_practical_recommendations()

        print("\n" + "=" * 70)
        print("✓ All examples completed successfully!")
        print("=" * 70)

        print("\nKey Takeaways:")
        print("  1. Define policies with PolicyConfig (strategy + parameters)")
        print("  2. Set objectives with PolicyObjective (metric + weight)")
        print("  3. Use ExperimentDesign for systematic comparison")
        print("  4. Evaluate economics with CostParameters")
        print("  5. Generate recommendations from results")

        print("\nNext Steps:")
        print("  - Run experiments with your region configurations")
        print("  - Customize cost parameters for your context")
        print("  - Use statistical replications for confidence intervals")
        print("  - Validate results with stakeholders")
        print("  - Implement top-performing policies in pilot regions")

    except Exception as e:
        print(f"\n✗ Error running examples: {e}")
        import traceback

        traceback.print_exc()
        sys.exit(1)

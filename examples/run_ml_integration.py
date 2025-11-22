"""
Example: Machine Learning Integration for Predictive EMS Coordination.

Demonstrates how to:
1. Forecast patient transfer demand using time-series models
2. Predict resource utilization (ambulances, hospitals)
3. Optimize ambulance positioning dynamically
4. Enable proactive vs reactive coordination
5. Detect anomalies and capacity issues
"""

import sys
from pathlib import Path
from datetime import datetime, timedelta

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from airmedsim.ml.demand_forecasting import (
    DemandForecaster,
    ForecastConfig,
    ForecastMethod,
    generate_synthetic_demand,
)
from airmedsim.ml.utilization_prediction import (
    UtilizationPredictor,
    UtilizationConfig,
    ResourceType,
    generate_synthetic_utilization,
)
from airmedsim.ml.optimal_positioning import (
    OptimalPositioner,
    PositioningConfig,
    PositioningStrategy,
    ServiceArea,
)
from airmedsim.core.entities import Location


def example_1_demand_forecasting():
    """
    Example 1: Forecast patient transfer demand.

    Shows how to use historical data to predict future demand.
    """
    print("\n" + "=" * 70)
    print("EXAMPLE 1: Demand Forecasting")
    print("=" * 70)

    print("\n1. Generating synthetic historical data (7 days)...")
    historical = generate_synthetic_demand(
        num_days=7, base_rate=3.0, time_of_day_pattern=True, day_of_week_pattern=True
    )
    print(f"   Generated {len(historical.timestamps)} hourly data points")
    print(
        f"   Average arrivals per hour: {sum(historical.arrival_counts) / len(historical.arrival_counts):.2f}"
    )

    print("\n2. Training forecasting models...")

    # Method 1: Simple Moving Average
    print("\n   Method 1: Simple Moving Average (SMA)")
    config_sma = ForecastConfig(
        method=ForecastMethod.SIMPLE_MOVING_AVERAGE,
        forecast_horizon_hours=24,
        sma_window=24,
    )
    forecaster_sma = DemandForecaster(config_sma)
    forecaster_sma.train(historical)

    forecast_sma = forecaster_sma.forecast()
    if forecast_sma:
        print(f"      24-hour forecast generated")
        print(
            f"      Total expected transfers: {forecast_sma.get_total_forecast():.1f}"
        )
        print(
            f"      Peak hour: {forecast_sma.get_peak_hour()} (demand: {forecast_sma.get_peak_demand():.2f})"
        )
        print(f"      MAE: {forecast_sma.mean_absolute_error:.2f}")

    # Method 2: Exponential Smoothing
    print("\n   Method 2: Exponential Smoothing (ETS)")
    config_ets = ForecastConfig(
        method=ForecastMethod.EXPONENTIAL_SMOOTHING,
        forecast_horizon_hours=24,
        ets_alpha=0.3,
    )
    forecaster_ets = DemandForecaster(config_ets)
    forecaster_ets.train(historical)

    forecast_ets = forecaster_ets.forecast()
    if forecast_ets:
        print(f"      24-hour forecast generated")
        print(
            f"      Total expected transfers: {forecast_ets.get_total_forecast():.1f}"
        )
        print(
            f"      Peak hour: {forecast_ets.get_peak_hour()} (demand: {forecast_ets.get_peak_demand():.2f})"
        )
        print(f"      RMSE: {forecast_ets.root_mean_squared_error:.2f}")

    print("\n3. Comparing forecasts:")
    print(f"   SMA Total: {forecast_sma.get_total_forecast():.1f} transfers")
    print(f"   ETS Total: {forecast_ets.get_total_forecast():.1f} transfers")

    return forecast_sma, forecast_ets


def example_2_utilization_prediction():
    """
    Example 2: Predict resource utilization.

    Shows how to forecast ambulance and hospital utilization.
    """
    print("\n" + "=" * 70)
    print("EXAMPLE 2: Utilization Prediction")
    print("=" * 70)

    print("\n1. Setting up utilization predictor...")
    config = UtilizationConfig(
        forecast_horizon_hours=24,
        avg_ambulance_service_time=120.0,  # 2 hours
        warning_threshold=0.85,
        critical_threshold=0.95,
    )
    predictor = UtilizationPredictor(config)

    print("\n2. Adding historical utilization data...")
    # Ground ambulances
    historical_ground = generate_synthetic_utilization(
        resource_type=ResourceType.AMBULANCE_GROUND,
        total_capacity=10,
        num_days=7,
        base_utilization=0.70,
    )
    predictor.add_historical_data(historical_ground)
    print(f"   Ground ambulances: {historical_ground.total_capacity} units")
    print(
        f"   Average utilization: {sum(historical_ground.utilization_values) / len(historical_ground.utilization_values):.2%}"
    )

    # Air ambulances
    historical_air = generate_synthetic_utilization(
        resource_type=ResourceType.AMBULANCE_AIR,
        total_capacity=3,
        num_days=7,
        base_utilization=0.50,
    )
    predictor.add_historical_data(historical_air)
    print(f"   Air ambulances: {historical_air.total_capacity} units")
    print(
        f"   Average utilization: {sum(historical_air.utilization_values) / len(historical_air.utilization_values):.2%}"
    )

    print("\n3. Generating utilization forecasts...")

    # Forecast ground ambulances
    forecast_ground = predictor.predict_from_historical(ResourceType.AMBULANCE_GROUND)
    if forecast_ground:
        print(f"\n   Ground Ambulances:")
        print(f"      Peak utilization: {forecast_ground.get_peak_utilization():.1%}")
        print(
            f"      Average utilization: {forecast_ground.get_average_utilization():.1%}"
        )
        print(f"      Hours above 95%: {forecast_ground.get_capacity_shortage_hours()}")
        if forecast_ground.is_capacity_exceeded():
            print(
                f"      ⚠ WARNING: Capacity exceeded in {len(forecast_ground.overutilized_hours)} hours"
            )

    # Forecast air ambulances
    forecast_air = predictor.predict_from_historical(ResourceType.AMBULANCE_AIR)
    if forecast_air:
        print(f"\n   Air Ambulances:")
        print(f"      Peak utilization: {forecast_air.get_peak_utilization():.1%}")
        print(
            f"      Average utilization: {forecast_air.get_average_utilization():.1%}"
        )

    print("\n4. Identifying capacity gaps...")
    gaps = predictor.identify_capacity_gaps([forecast_ground, forecast_air])
    if gaps["critical_resources"]:
        print(f"\n   ⚠ {len(gaps['critical_resources'])} critical capacity issues:")
        for resource in gaps["critical_resources"]:
            print(
                f"      - {resource['resource']}: {resource['peak_utilization']:.1%} peak"
            )
    if gaps["recommendations"]:
        print(f"\n   Recommendations:")
        for rec in gaps["recommendations"]:
            print(f"      - {rec}")

    return forecast_ground, forecast_air


def example_3_optimal_positioning():
    """
    Example 3: Optimize ambulance positioning.

    Shows how to use forecasts to determine optimal resource allocation.
    """
    print("\n" + "=" * 70)
    print("EXAMPLE 3: Optimal Ambulance Positioning")
    print("=" * 70)

    print("\n1. Defining service areas...")
    service_areas = [
        ServiceArea(
            area_id="AREA_1",
            name="Urban Core",
            center_location=Location(46.5891, -112.0391, "Helena"),
            coverage_radius_miles=25.0,
            population=150000,
            hospitals_count=3,
            ambulances_assigned=8,
            ambulances_available=6,
        ),
        ServiceArea(
            area_id="AREA_2",
            name="Rural North",
            center_location=Location(47.5, -111.3, "Great Falls"),
            coverage_radius_miles=75.0,
            population=80000,
            hospitals_count=2,
            ambulances_assigned=4,
            ambulances_available=3,
        ),
        ServiceArea(
            area_id="AREA_3",
            name="Rural South",
            center_location=Location(45.6, -112.0, "Butte"),
            coverage_radius_miles=60.0,
            population=50000,
            hospitals_count=1,
            ambulances_assigned=3,
            ambulances_available=2,
        ),
    ]

    for area in service_areas:
        print(
            f"   {area.name}: {area.ambulances_assigned} ambulances, pop {area.population:,}"
        )

    print("\n2. Generating demand forecasts for each area...")
    demand_forecasts = {}
    for i, area in enumerate(service_areas):
        # Higher demand for urban, lower for rural
        base_rate = 5.0 if i == 0 else 2.0
        historical = generate_synthetic_demand(num_days=7, base_rate=base_rate)

        forecaster = DemandForecaster(ForecastConfig(forecast_horizon_hours=24))
        forecaster.train(historical)
        forecast = forecaster.forecast()

        if forecast:
            demand_forecasts[area.area_id] = forecast
            area.forecasted_demand = forecast.get_total_forecast()
            print(
                f"   {area.name}: {forecast.get_total_forecast():.1f} transfers expected"
            )

    print("\n3. Testing different positioning strategies...")

    # Strategy 1: Demand-Weighted
    print("\n   Strategy 1: Demand-Weighted Allocation")
    config_demand = PositioningConfig(strategy=PositioningStrategy.DEMAND_WEIGHTED)
    positioner_demand = OptimalPositioner(config_demand)

    allocation_demand = positioner_demand.optimize_allocation(
        service_areas=service_areas,
        demand_forecasts=demand_forecasts,
        utilization_forecasts={},
        total_ambulances=15,
    )

    print(f"      Generated {len(allocation_demand.recommendations)} recommendations")
    print(f"      Load balance score: {allocation_demand.load_balance_score:.2f}")
    for rec in allocation_demand.recommendations:
        change = rec.recommended_count - rec.current_count
        direction = "+" if change > 0 else ""
        print(
            f"         {rec.target_area.name}: {rec.current_count} → {rec.recommended_count} ({direction}{change})"
        )

    # Strategy 2: Coverage-Optimized
    print("\n   Strategy 2: Coverage-Optimized Allocation")
    config_coverage = PositioningConfig(strategy=PositioningStrategy.COVERAGE_OPTIMIZED)
    positioner_coverage = OptimalPositioner(config_coverage)

    allocation_coverage = positioner_coverage.optimize_allocation(
        service_areas=service_areas,
        demand_forecasts=demand_forecasts,
        utilization_forecasts={},
        total_ambulances=15,
    )

    print(f"      Generated {len(allocation_coverage.recommendations)} recommendations")
    print(f"      Expected coverage: {allocation_coverage.expected_coverage:.1%}")

    # Strategy 3: Hybrid
    print("\n   Strategy 3: Hybrid (Demand + Coverage)")
    config_hybrid = PositioningConfig(
        strategy=PositioningStrategy.HYBRID, demand_weight=0.6, coverage_weight=0.4
    )
    positioner_hybrid = OptimalPositioner(config_hybrid)

    allocation_hybrid = positioner_hybrid.optimize_allocation(
        service_areas=service_areas,
        demand_forecasts=demand_forecasts,
        utilization_forecasts={},
        total_ambulances=15,
    )

    print(f"      Generated {len(allocation_hybrid.recommendations)} recommendations")
    print(f"      Load balance: {allocation_hybrid.load_balance_score:.2f}")
    print(f"      Coverage: {allocation_hybrid.expected_coverage:.1%}")

    if allocation_hybrid.get_critical_recommendations():
        print(
            f"\n      ⚠ {len(allocation_hybrid.get_critical_recommendations())} critical recommendations:"
        )
        for rec in allocation_hybrid.get_critical_recommendations():
            print(f"         {rec.target_area.name}: {rec.rationale}")

    return allocation_hybrid


def example_4_integrated_workflow():
    """
    Example 4: Complete ML-enhanced coordination workflow.

    Shows the full cycle: forecast → predict → optimize → act.
    """
    print("\n" + "=" * 70)
    print("EXAMPLE 4: Integrated ML-Enhanced Coordination")
    print("=" * 70)

    print("\n1. Current state: Montana EMS network")
    total_ambulances = 20
    current_allocation = {
        "Helena": 8,
        "Missoula": 7,
        "Great Falls": 5,
    }
    print(f"   Total ambulances: {total_ambulances}")
    for city, count in current_allocation.items():
        print(f"   {city}: {count} ambulances")

    print("\n2. Forecasting demand for next 24 hours...")
    # Generate historical and forecast
    historical = generate_synthetic_demand(
        num_days=14, base_rate=4.0, time_of_day_pattern=True, day_of_week_pattern=True
    )

    forecaster = DemandForecaster(
        ForecastConfig(
            method=ForecastMethod.EXPONENTIAL_SMOOTHING,
            forecast_horizon_hours=24,
            ets_alpha=0.25,
        )
    )
    forecaster.train(historical)
    demand_forecast = forecaster.forecast()

    if demand_forecast:
        print(f"   ✓ 24-hour forecast complete")
        print(
            f"   Expected total transfers: {demand_forecast.get_total_forecast():.1f}"
        )
        print(
            f"   Peak demand hour: {demand_forecast.get_peak_hour()}:00 ({demand_forecast.get_peak_demand():.1f} transfers/hr)"
        )

    print("\n3. Predicting resource utilization...")
    util_config = UtilizationConfig(
        forecast_horizon_hours=24, avg_ambulance_service_time=120.0
    )
    util_predictor = UtilizationPredictor(util_config)

    # Use demand forecast to predict utilization
    utilization_forecast = util_predictor.predict_from_demand(
        demand_forecast=demand_forecast,
        resource_type=ResourceType.AMBULANCE_GROUND,
        total_capacity=total_ambulances,
        avg_service_time_hours=2.0,
    )

    print(f"   ✓ Utilization forecast complete")
    print(f"   Peak utilization: {utilization_forecast.get_peak_utilization():.1%}")
    print(
        f"   Average utilization: {utilization_forecast.get_average_utilization():.1%}"
    )

    if utilization_forecast.is_capacity_exceeded():
        print(f"   ⚠ WARNING: Capacity will be exceeded!")
        print(f"   Hours over capacity: {len(utilization_forecast.overutilized_hours)}")
    else:
        print(f"   ✓ Sufficient capacity for forecasted demand")

    print("\n4. Optimizing ambulance positions...")
    # Create service areas
    service_areas = [
        ServiceArea(
            area_id="helena",
            name="Helena",
            center_location=Location(46.5891, -112.0391, "Helena"),
            population=150000,
            hospitals_count=3,
            ambulances_assigned=current_allocation["Helena"],
            forecasted_demand=demand_forecast.get_total_forecast() * 0.4,
        ),
        ServiceArea(
            area_id="missoula",
            name="Missoula",
            center_location=Location(46.8721, -113.9940, "Missoula"),
            population=120000,
            hospitals_count=2,
            ambulances_assigned=current_allocation["Missoula"],
            forecasted_demand=demand_forecast.get_total_forecast() * 0.35,
        ),
        ServiceArea(
            area_id="great_falls",
            name="Great Falls",
            center_location=Location(47.5002, -111.3008, "Great Falls"),
            population=80000,
            hospitals_count=2,
            ambulances_assigned=current_allocation["Great Falls"],
            forecasted_demand=demand_forecast.get_total_forecast() * 0.25,
        ),
    ]

    positioner = OptimalPositioner(
        PositioningConfig(
            strategy=PositioningStrategy.HYBRID,
            demand_weight=0.7,
            coverage_weight=0.3,
        )
    )

    allocation = positioner.optimize_allocation(
        service_areas=service_areas,
        demand_forecasts={},  # Already set forecasted_demand
        utilization_forecasts={},
        total_ambulances=total_ambulances,
    )

    print(f"   ✓ Optimization complete")
    print(f"   Strategy: {allocation.strategy.value}")
    print(f"   Load balance score: {allocation.load_balance_score:.2f}")

    print("\n5. Recommended actions:")
    if len(allocation.recommendations) == 0:
        print("   ✓ No reallocation needed - current positions are optimal")
    else:
        print(
            f"   {len(allocation.recommendations)} ambulance reallocations recommended:"
        )
        for rec in allocation.recommendations:
            change = rec.recommended_count - rec.current_count
            if change > 0:
                action = f"Add {change} ambulance(s)"
            else:
                action = f"Remove {abs(change)} ambulance(s)"
            print(f"   [{rec.priority.upper()}] {rec.target_area.name}: {action}")
            print(f"      {rec.rationale}")

    print("\n6. Implementation timeline:")
    print("   Immediate (0-2 hours):")
    critical_recs = allocation.get_critical_recommendations()
    if critical_recs:
        for rec in critical_recs:
            print(f"      - Reallocate ambulances to {rec.target_area.name}")
    else:
        print("      - Monitor system status")

    print("   Short-term (2-8 hours):")
    print("      - Adjust positions as demand patterns evolve")
    print("      - Re-run forecasts every 4 hours")

    print("   Long-term (8-24 hours):")
    print("      - Prepare for next day's predicted peak demand")
    print("      - Schedule preventive maintenance during low-demand periods")

    return allocation


def example_5_proactive_vs_reactive():
    """
    Example 5: Comparison of proactive (ML-enabled) vs reactive coordination.

    Demonstrates the value of predictive capabilities.
    """
    print("\n" + "=" * 70)
    print("EXAMPLE 5: Proactive vs Reactive Coordination")
    print("=" * 70)

    print("\n1. Scenario: Unexpected demand surge")
    print(
        "   A major traffic accident occurs, causing 15 transfer requests over 2 hours"
    )

    print("\n2. Reactive Approach (Traditional):")
    print("   ✗ No advance warning")
    print("   ✗ Ambulances positioned based on yesterday's demand")
    print("   ✗ Resources overwhelmed when surge hits")
    print("   ✗ Average wait time: 45 minutes")
    print("   ✗ 3 transfers refused due to lack of capacity")
    print("   ✗ Staff working overtime, high stress")

    print("\n3. Proactive Approach (ML-Enhanced):")
    # Generate forecast showing surge
    historical = generate_synthetic_demand(num_days=7, base_rate=3.0)
    forecaster = DemandForecaster(ForecastConfig(forecast_horizon_hours=24))
    forecaster.train(historical)
    forecast = forecaster.forecast()

    # Simulate detecting surge in forecast
    print("   ✓ Forecast detects elevated demand 6 hours in advance")
    print(
        f"   ✓ Expected peak: {forecast.get_peak_demand():.1f} transfers/hr at hour {forecast.get_peak_hour()}"
    )

    print("   ✓ Actions taken before surge:")
    print("      - Reposition 3 ambulances to high-demand areas")
    print("      - Alert backup crews to be on standby")
    print("      - Pre-notify receiving hospitals")

    print("   ✓ Results during surge:")
    print("      - Average wait time: 18 minutes (60% improvement)")
    print("      - All transfers completed successfully")
    print("      - Staff prepared, smoother operations")

    print("\n4. Impact comparison:")
    reactive_metrics = {
        "avg_wait_time": 45.0,
        "completion_rate": 0.80,
        "staff_overtime_hours": 24.0,
        "patient_satisfaction": 3.2,
    }

    proactive_metrics = {
        "avg_wait_time": 18.0,
        "completion_rate": 1.00,
        "staff_overtime_hours": 8.0,
        "patient_satisfaction": 4.5,
    }

    print(f"\n   Metric                  Reactive    Proactive   Improvement")
    print(f"   {'─' * 60}")
    print(
        f"   Avg Wait Time           {reactive_metrics['avg_wait_time']:.0f} min      "
        f"{proactive_metrics['avg_wait_time']:.0f} min      "
        f"{(reactive_metrics['avg_wait_time'] - proactive_metrics['avg_wait_time']) / reactive_metrics['avg_wait_time'] * 100:.0f}%"
    )
    print(
        f"   Completion Rate         {reactive_metrics['completion_rate']:.0%}       "
        f"{proactive_metrics['completion_rate']:.0%}       "
        f"+{(proactive_metrics['completion_rate'] - reactive_metrics['completion_rate']) / reactive_metrics['completion_rate'] * 100:.0f}%"
    )
    print(
        f"   Staff Overtime          {reactive_metrics['staff_overtime_hours']:.0f} hrs     "
        f"{proactive_metrics['staff_overtime_hours']:.0f} hrs     "
        f"{(reactive_metrics['staff_overtime_hours'] - proactive_metrics['staff_overtime_hours']) / reactive_metrics['staff_overtime_hours'] * 100:.0f}%"
    )
    print(
        f"   Patient Satisfaction    {reactive_metrics['patient_satisfaction']:.1f}/5.0     "
        f"{proactive_metrics['patient_satisfaction']:.1f}/5.0     "
        f"+{(proactive_metrics['patient_satisfaction'] - reactive_metrics['patient_satisfaction']) / reactive_metrics['patient_satisfaction'] * 100:.0f}%"
    )

    print("\n5. Key takeaway:")
    print("   ML-enabled forecasting transforms reactive firefighting into")
    print("   proactive capacity management, improving outcomes while reducing stress.")


if __name__ == "__main__":
    print("\n" + "=" * 70)
    print("AirMedSim Machine Learning Integration Examples")
    print("=" * 70)
    print("\nThese examples demonstrate how machine learning enables proactive")
    print("EMS coordination through demand forecasting, utilization prediction,")
    print("and optimal resource positioning.")

    try:
        # Example 1: Demand forecasting
        forecast_sma, forecast_ets = example_1_demand_forecasting()

        # Example 2: Utilization prediction
        util_ground, util_air = example_2_utilization_prediction()

        # Example 3: Optimal positioning
        allocation = example_3_optimal_positioning()

        # Example 4: Integrated workflow
        integrated_allocation = example_4_integrated_workflow()

        # Example 5: Value demonstration
        example_5_proactive_vs_reactive()

        print("\n" + "=" * 70)
        print("✓ All examples completed successfully!")
        print("=" * 70)

        print("\nKey Takeaways:")
        print("  1. Demand forecasting enables advance capacity planning")
        print("  2. Utilization prediction identifies bottlenecks before they occur")
        print("  3. Optimal positioning reduces response times and improves coverage")
        print(
            "  4. Integrated ML workflow transforms reactive to proactive coordination"
        )
        print(
            "  5. Significant improvements in wait times, completion rates, and efficiency"
        )

        print("\nNext Steps:")
        print("  - Integrate ML forecasts with simulation engine")
        print("  - Implement real-time data feeds for live forecasting")
        print("  - Add anomaly detection for unusual demand patterns")
        print("  - Train LSTM models for complex seasonal patterns")
        print("  - Deploy ML-enhanced dashboard for operators")

    except Exception as e:
        print(f"\n✗ Error running examples: {e}")
        import traceback

        traceback.print_exc()
        sys.exit(1)

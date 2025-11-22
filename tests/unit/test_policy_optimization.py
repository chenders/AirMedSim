"""
Unit tests for policy optimization and cost-benefit analysis.

Tests policy comparison, multi-objective optimization, and economic evaluation.
"""

import pytest
import numpy as np

from airmedsim.analysis.policy_optimization import (
    PolicyConfig,
    PolicyObjective,
    ObjectiveType,
    PolicyPerformance,
    ExperimentDesign,
    ExperimentResults,
    extract_metrics_from_simulation,
    evaluate_policy,
    find_pareto_optimal,
    generate_recommendations,
)
from airmedsim.analysis.cost_benefit import (
    CostParameters,
    CostBreakdown,
    PolicyComparison,
    calculate_policy_costs,
    compare_policies_economically,
    generate_cost_benefit_report,
)
from airmedsim.simulation.dispatch import DispatchStrategy
from airmedsim.simulation.engine import SimulationMetrics, TransferRequest
from airmedsim.core.entities import Patient, Priority


class TestPolicyObjective:
    """Test PolicyObjective functionality."""

    def test_create_objective(self):
        """Should create policy objective with required fields."""
        obj = PolicyObjective(
            name="Minimize Wait Time",
            metric_key="mean_wait_time",
            objective_type=ObjectiveType.MINIMIZE,
            weight=2.0,
        )

        assert obj.name == "Minimize Wait Time"
        assert obj.objective_type == ObjectiveType.MINIMIZE
        assert obj.weight == 2.0

    def test_evaluate_minimize_objective(self):
        """Should evaluate minimization objective correctly."""
        obj = PolicyObjective(
            name="Minimize Wait Time",
            metric_key="mean_wait_time",
            objective_type=ObjectiveType.MINIMIZE,
            weight=1.0,
        )

        metrics = {"mean_wait_time": 25.0}
        value = obj.evaluate(metrics)

        # For minimization, should be negative
        assert value == -25.0

    def test_evaluate_maximize_objective(self):
        """Should evaluate maximization objective correctly."""
        obj = PolicyObjective(
            name="Maximize Completion",
            metric_key="completion_rate",
            objective_type=ObjectiveType.MAXIMIZE,
            weight=1.5,
        )

        metrics = {"completion_rate": 0.95}
        value = obj.evaluate(metrics)

        # For maximization with weight
        assert value == 0.95 * 1.5


class TestPolicyConfig:
    """Test PolicyConfig functionality."""

    def test_create_policy_config(self):
        """Should create policy configuration."""
        policy = PolicyConfig(
            policy_id="P1",
            name="Test Policy",
            dispatch_strategy=DispatchStrategy.CLOSEST_AVAILABLE,
            description="Test description",
        )

        assert policy.policy_id == "P1"
        assert policy.dispatch_strategy == DispatchStrategy.CLOSEST_AVAILABLE

    def test_policy_to_dict(self):
        """Should convert policy to dictionary."""
        policy = PolicyConfig(
            policy_id="P1",
            name="Test Policy",
            dispatch_strategy=DispatchStrategy.LOAD_BALANCING,
            bed_reservation_enabled=True,
        )

        data = policy.to_dict()

        assert data["policy_id"] == "P1"
        assert data["dispatch_strategy"] == "load_balancing"
        assert data["bed_reservation_enabled"] is True


class TestExtractMetrics:
    """Test extract_metrics_from_simulation function."""

    @pytest.fixture
    def sample_simulation_metrics(self):
        """Create sample simulation metrics."""
        metrics = SimulationMetrics()
        metrics.completed_transfers = 95

        # Create transfer requests with times
        for i in range(100):
            patient = Patient(id=f"PT{i}", priority=Priority.URGENT)
            request = TransferRequest(patient=patient, requested_time=0.0)
            request.dispatch_time = 5.0
            request.arrival_at_origin_time = 25.0
            request.arrival_at_destination_time = 75.0
            metrics.transfer_requests.append(request)

        return metrics

    def test_extract_basic_metrics(self, sample_simulation_metrics):
        """Should extract key metrics from simulation."""
        metrics = extract_metrics_from_simulation(sample_simulation_metrics)

        assert "total_transfers" in metrics
        assert "completed_transfers" in metrics
        assert "completion_rate" in metrics
        assert "mean_wait_time" in metrics

    def test_completion_rate_calculation(self, sample_simulation_metrics):
        """Should calculate completion rate correctly."""
        metrics = extract_metrics_from_simulation(sample_simulation_metrics)

        assert metrics["completion_rate"] == 0.95  # 95/100


class TestEvaluatePolicy:
    """Test evaluate_policy function."""

    def test_evaluate_single_objective(self):
        """Should evaluate policy with single objective."""
        policy = PolicyConfig(
            policy_id="P1",
            name="Test Policy",
            dispatch_strategy=DispatchStrategy.CLOSEST_AVAILABLE,
        )

        objectives = [
            PolicyObjective(
                name="Minimize Wait",
                metric_key="mean_wait_time",
                objective_type=ObjectiveType.MINIMIZE,
                weight=1.0,
            )
        ]

        metrics = {"mean_wait_time": 20.0}

        performance = evaluate_policy(policy, metrics, objectives)

        assert performance.policy_id == "P1"
        assert "Minimize Wait" in performance.objective_values
        assert performance.total_score == -20.0  # Minimization

    def test_evaluate_multiple_objectives(self):
        """Should evaluate policy with multiple objectives."""
        policy = PolicyConfig(
            policy_id="P1",
            name="Test",
            dispatch_strategy=DispatchStrategy.CLOSEST_AVAILABLE,
        )

        objectives = [
            PolicyObjective(
                name="Min Wait",
                metric_key="mean_wait_time",
                objective_type=ObjectiveType.MINIMIZE,
                weight=1.0,
            ),
            PolicyObjective(
                name="Max Completion",
                metric_key="completion_rate",
                objective_type=ObjectiveType.MAXIMIZE,
                weight=1.0,
            ),
        ]

        metrics = {"mean_wait_time": 20.0, "completion_rate": 0.95}

        performance = evaluate_policy(policy, metrics, objectives)

        # Total = -20.0 + 0.95 = -19.05
        assert performance.total_score == pytest.approx(-19.05)


class TestFindParetoOptimal:
    """Test find_pareto_optimal function."""

    @pytest.fixture
    def sample_performances(self):
        """Create sample policy performances."""
        return [
            PolicyPerformance(
                policy_id="P1",
                policy_name="Policy 1",
                metrics={},
                objective_values={"obj1": -20.0, "obj2": 0.95},  # Good on both
                total_score=-19.05,
            ),
            PolicyPerformance(
                policy_id="P2",
                policy_name="Policy 2",
                metrics={},
                objective_values={"obj1": -30.0, "obj2": 0.90},  # Worse on both
                total_score=-29.10,
            ),
            PolicyPerformance(
                policy_id="P3",
                policy_name="Policy 3",
                metrics={},
                objective_values={"obj1": -15.0, "obj2": 0.85},  # Trade-off
                total_score=-14.15,
            ),
        ]

    @pytest.fixture
    def sample_objectives(self):
        """Create sample objectives."""
        return [
            PolicyObjective("obj1", "metric1", ObjectiveType.MINIMIZE),
            PolicyObjective("obj2", "metric2", ObjectiveType.MAXIMIZE),
        ]

    def test_find_pareto_optimal_policies(self, sample_performances, sample_objectives):
        """Should identify Pareto-optimal policies."""
        pareto = find_pareto_optimal(sample_performances, sample_objectives)

        # P1 and P3 should be Pareto-optimal (trade-offs)
        # P2 is dominated by P1
        assert "P2" not in pareto
        assert len(pareto) >= 1


class TestExperimentResults:
    """Test ExperimentResults functionality."""

    def test_rank_policies(self):
        """Should rank policies by total score."""
        performances = [
            PolicyPerformance("P1", "Policy 1", {}, {}, total_score=10.0, rank=None),
            PolicyPerformance("P2", "Policy 2", {}, {}, total_score=20.0, rank=None),
            PolicyPerformance("P3", "Policy 3", {}, {}, total_score=15.0, rank=None),
        ]

        results = ExperimentResults(
            experiment_id="EXP1",
            experiment_name="Test",
            policy_performances=performances,
            best_policy_id="",
            pareto_optimal_policies=[],
        )

        results.rank_policies()

        # P2 should be rank 1 (highest score)
        p2 = next(p for p in results.policy_performances if p.policy_id == "P2")
        assert p2.rank == 1
        assert results.best_policy_id == "P2"


class TestCostParameters:
    """Test CostParameters functionality."""

    def test_create_default_cost_params(self):
        """Should create cost parameters with defaults."""
        params = CostParameters()

        assert params.ambulance_per_mile_ground > 0
        assert params.value_per_successful_transfer > 0

    def test_cost_params_to_dict(self):
        """Should convert cost parameters to dictionary."""
        params = CostParameters(ambulance_per_mile_ground=15.00)

        data = params.to_dict()

        assert data["ambulance_per_mile_ground"] == 15.00


class TestCostBreakdown:
    """Test CostBreakdown functionality."""

    def test_calculate_totals(self):
        """Should calculate total costs and benefits correctly."""
        breakdown = CostBreakdown(
            policy_id="P1",
            policy_name="Test",
            ambulance_transport_costs=1000.0,
            ambulance_time_costs=500.0,
            staff_costs=200.0,
            refused_transfer_costs=100.0,
            successful_transfer_value=2000.0,
            time_saved_value=300.0,
        )

        breakdown.calculate_totals()

        assert breakdown.total_costs == 1800.0  # Sum of all costs
        assert breakdown.total_benefits == 2300.0  # Sum of benefits
        assert breakdown.net_benefit == 500.0  # 2300 - 1800

    def test_benefit_cost_ratio(self):
        """Should calculate benefit-cost ratio correctly."""
        breakdown = CostBreakdown(
            policy_id="P1",
            policy_name="Test",
            ambulance_transport_costs=1000.0,
            successful_transfer_value=1500.0,
        )

        breakdown.calculate_totals()

        assert breakdown.benefit_cost_ratio == 1.5  # 1500 / 1000

    def test_roi_calculation(self):
        """Should calculate ROI correctly."""
        breakdown = CostBreakdown(
            policy_id="P1",
            policy_name="Test",
            ambulance_transport_costs=1000.0,
            successful_transfer_value=1200.0,
        )

        breakdown.calculate_totals()

        # ROI = (1200 - 1000) / 1000 * 100 = 20%
        assert breakdown.roi_percent == 20.0


class TestCalculatePolicyCosts:
    """Test calculate_policy_costs function."""

    def test_calculate_basic_costs(self):
        """Should calculate policy costs from metrics."""
        metrics = {
            "total_transfers": 100.0,
            "completed_transfers": 95.0,
            "mean_transport_time": 45.0,  # minutes
            "mean_total_time": 90.0,
            "mean_wait_time": 20.0,
        }

        cost_params = CostParameters()

        breakdown = calculate_policy_costs(
            policy_id="P1",
            policy_name="Test Policy",
            metrics=metrics,
            cost_params=cost_params,
            simulation_duration_hours=168.0,
        )

        assert breakdown.policy_id == "P1"
        assert breakdown.total_costs > 0
        assert breakdown.total_benefits > 0


class TestComparePoliciesEconomically:
    """Test compare_policies_economically function."""

    def test_incremental_analysis(self):
        """Should calculate incremental cost-effectiveness."""
        baseline = CostBreakdown(
            policy_id="baseline",
            policy_name="Baseline",
            ambulance_transport_costs=1000.0,
            successful_transfer_value=1500.0,
        )
        baseline.calculate_totals()

        alternative = CostBreakdown(
            policy_id="alternative",
            policy_name="Alternative",
            ambulance_transport_costs=1200.0,
            successful_transfer_value=1800.0,
        )
        alternative.calculate_totals()

        comparison = compare_policies_economically(baseline, alternative)

        assert comparison.incremental_cost == 200.0  # 1200 - 1000
        assert comparison.incremental_benefit == 300.0  # 1800 - 1500
        assert comparison.incremental_net_benefit == 100.0  # 300 - 200


class TestGenerateRecommendations:
    """Test generate_recommendations function."""

    def test_generate_basic_recommendations(self):
        """Should generate recommendations from results."""
        experiment = ExperimentDesign(
            experiment_id="EXP1",
            name="Test Experiment",
            description="Test",
            policies=[],
            objectives=[
                PolicyObjective(
                    "Min Wait", "wait_time", ObjectiveType.MINIMIZE, weight=1.0
                )
            ],
        )

        performances = [
            PolicyPerformance(
                "P1",
                "Best Policy",
                {"wait_time": 20.0},
                {"Min Wait": -20.0},
                total_score=-20.0,
                rank=1,
            ),
            PolicyPerformance(
                "P2",
                "Worst Policy",
                {"wait_time": 40.0},
                {"Min Wait": -40.0},
                total_score=-40.0,
                rank=2,
            ),
        ]

        results = ExperimentResults(
            experiment_id="EXP1",
            experiment_name="Test",
            policy_performances=performances,
            best_policy_id="P1",
            pareto_optimal_policies=["P1"],
        )

        recommendations = generate_recommendations(experiment, results)

        assert len(recommendations) > 0
        assert any("Best Policy" in rec for rec in recommendations)


class TestGenerateCostBenefitReport:
    """Test generate_cost_benefit_report function."""

    def test_generate_report(self):
        """Should generate readable cost-benefit report."""
        policy_costs = [
            CostBreakdown(
                policy_id="P1",
                policy_name="Policy 1",
                ambulance_transport_costs=1000.0,
                successful_transfer_value=1500.0,
            ),
            CostBreakdown(
                policy_id="P2",
                policy_name="Policy 2",
                ambulance_transport_costs=1200.0,
                successful_transfer_value=1800.0,
            ),
        ]

        for cost in policy_costs:
            cost.calculate_totals()

        cost_params = CostParameters()

        report = generate_cost_benefit_report(policy_costs, cost_params)

        assert "COST-BENEFIT ANALYSIS REPORT" in report
        assert "Policy 1" in report
        assert "Policy 2" in report
        assert "Net Benefit" in report

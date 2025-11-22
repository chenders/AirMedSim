"""
Unit tests for sensitivity analysis module.

Tests replication analysis, parameter sweeps, and statistical comparisons.
"""

import pytest
import numpy as np
from airmedsim.analysis.sensitivity import (
    ReplicationResult,
    ReplicationAnalysis,
    SensitivityResult,
    run_replications,
    analyze_replications,
    parameter_sweep,
    compare_scenarios,
    create_tornado_data,
)
from airmedsim.simulation.engine import SimulationMetrics
from airmedsim.core.entities import (
    Patient,
    TransferRequest,
    Priority,
    TransferState,
)
from airmedsim.utils.config import Config


@pytest.fixture
def sample_replication_results():
    """Create sample replication results for testing."""
    results = []

    for i in range(10):
        result = ReplicationResult(
            replication_id=i,
            random_seed=42 + i,
            parameter_values={},
            total_requests=100 + i,
            completed_transfers=95 + i,
            avg_wait_time=10.0 + i * 0.5,
            avg_transport_time=30.0 + i * 0.3,
            median_wait_time=9.0 + i * 0.5,
            median_transport_time=28.0 + i * 0.3,
        )
        results.append(result)

    return results


@pytest.fixture
def minimal_config():
    """Create minimal test configuration."""
    config_dict = {
        "simulation": {
            "duration_hours": 0.1,
            "warm_up_hours": 0,
            "replications": 1,
            "random_seed": 42,
        },
        "demand": {
            "arrival_rate_per_hour": 10.0,
            "priority_distribution": {"CRITICAL": 0.3, "URGENT": 0.5, "STABLE": 0.2},
            "condition_distribution": {
                "sepsis": 0.2,
                "trauma": 0.3,
                "stroke": 0.2,
                "cardiac": 0.2,
                "general": 0.1,
            },
        },
        "hospitals": [
            {
                "id": "H001",
                "name": "Test Hospital",
                "lat": 46.5,
                "lon": -111.5,
                "total_beds": 100,
                "available_beds": 20,
            }
        ],
        "ambulances": [
            {
                "id": "AMB001",
                "transport_mode": "GROUND_ALS",
                "base_lat": 46.6,
                "base_lon": -111.6,
                "speed_mph": 55.0,
            }
        ],
        "operations": {
            "dispatch_time_mean": 5.0,
            "dispatch_time_std": 2.0,
            "scene_time_mean": 15.0,
            "scene_time_std": 5.0,
            "handoff_time_mean": 10.0,
            "handoff_time_std": 3.0,
        },
    }
    return Config.from_dict(config_dict)


class TestReplicationAnalysis:
    """Test replication analysis functionality."""

    def test_analyze_replications_calculates_mean(self, sample_replication_results):
        """Should calculate mean of metrics across replications."""
        analysis = analyze_replications(sample_replication_results)

        assert "avg_wait_time" in analysis.metrics
        wait_stats = analysis.metrics["avg_wait_time"]

        # Mean should be approximately 10.0 + 4.5*0.5 = 12.25
        expected_mean = 10.0 + (9 / 2) * 0.5
        assert abs(wait_stats["mean"] - expected_mean) < 0.01

    def test_analyze_replications_calculates_confidence_intervals(
        self, sample_replication_results
    ):
        """Should calculate 95% confidence intervals."""
        analysis = analyze_replications(
            sample_replication_results, confidence_level=0.95
        )

        wait_stats = analysis.metrics["avg_wait_time"]

        assert "ci_lower" in wait_stats
        assert "ci_upper" in wait_stats
        assert wait_stats["ci_lower"] < wait_stats["mean"]
        assert wait_stats["ci_upper"] > wait_stats["mean"]

    def test_analyze_replications_calculates_std(self, sample_replication_results):
        """Should calculate standard deviation."""
        analysis = analyze_replications(sample_replication_results)

        wait_stats = analysis.metrics["avg_wait_time"]

        assert "std" in wait_stats
        assert wait_stats["std"] > 0

    def test_analyze_replications_empty_list_raises_error(self):
        """Should raise error for empty results list."""
        with pytest.raises(ValueError, match="No replication results"):
            analyze_replications([])

    def test_analyze_replications_tracks_min_max(self, sample_replication_results):
        """Should track min and max values."""
        analysis = analyze_replications(sample_replication_results)

        wait_stats = analysis.metrics["avg_wait_time"]

        assert wait_stats["min"] == 10.0
        assert wait_stats["max"] == 10.0 + 9 * 0.5


class TestCompareScenarios:
    """Test scenario comparison functionality."""

    def test_compare_scenarios_detects_difference(self):
        """Should detect statistically significant difference."""
        # Create two sets of results with clear difference
        results_a = [
            ReplicationResult(i, 42 + i, {}, 100, 95, 10.0, 30.0) for i in range(30)
        ]
        results_b = [
            ReplicationResult(i, 42 + i, {}, 100, 95, 15.0, 30.0) for i in range(30)
        ]

        comparison = compare_scenarios(
            results_a, results_b, metric="avg_wait_time", alpha=0.05
        )

        assert comparison["scenario_a_mean"] == 10.0
        assert comparison["scenario_b_mean"] == 15.0
        assert comparison["difference"] == -5.0
        assert comparison["significant"]  # Should be significant
        assert comparison["p_value"] < 0.05

    def test_compare_scenarios_calculates_effect_size(self):
        """Should calculate Cohen's d effect size."""
        results_a = [
            ReplicationResult(i, 42 + i, {}, 100, 95, 10.0, 30.0) for i in range(30)
        ]
        results_b = [
            ReplicationResult(i, 42 + i, {}, 100, 95, 11.0, 30.0) for i in range(30)
        ]

        comparison = compare_scenarios(results_a, results_b, metric="avg_wait_time")

        assert "cohens_d" in comparison
        assert "effect_size" in comparison
        assert comparison["effect_size"] in ["small", "medium", "large"]

    def test_compare_scenarios_calculates_percent_change(self):
        """Should calculate percent change correctly."""
        results_a = [
            ReplicationResult(i, 42 + i, {}, 100, 95, 12.0, 30.0) for i in range(10)
        ]
        results_b = [
            ReplicationResult(i, 42 + i, {}, 100, 95, 10.0, 30.0) for i in range(10)
        ]

        comparison = compare_scenarios(results_a, results_b, metric="avg_wait_time")

        # (12-10)/10 * 100 = 20%
        assert abs(comparison["percent_change"] - 20.0) < 0.01


class TestTornadoDiagram:
    """Test tornado diagram data generation."""

    def test_create_tornado_data_sorts_by_sensitivity(self):
        """Should sort parameters by sensitivity (largest impact first)."""
        # Create mock sensitivity results
        results = [
            SensitivityResult(
                parameter_name="param_a",
                base_value=5.0,
                varied_values=[4.0, 5.0, 6.0],
                base_metrics={"avg_wait_time": 10.0},
                varied_metrics=[
                    {"avg_wait_time": 9.0},
                    {"avg_wait_time": 10.0},
                    {"avg_wait_time": 11.0},
                ],
                sensitivity_index=0.2,
            ),
            SensitivityResult(
                parameter_name="param_b",
                base_value=10.0,
                varied_values=[8.0, 10.0, 12.0],
                base_metrics={"avg_wait_time": 10.0},
                varied_metrics=[
                    {"avg_wait_time": 5.0},
                    {"avg_wait_time": 10.0},
                    {"avg_wait_time": 15.0},
                ],
                sensitivity_index=1.0,
            ),
        ]

        tornado_data = create_tornado_data(results, metric="avg_wait_time")

        # param_b should be first (larger range)
        assert tornado_data[0]["parameter"] == "param_b"
        assert tornado_data[1]["parameter"] == "param_a"

    def test_create_tornado_data_calculates_percent_changes(self):
        """Should calculate percent changes from base value."""
        results = [
            SensitivityResult(
                parameter_name="test_param",
                base_value=5.0,
                varied_values=[4.0, 5.0, 6.0],
                base_metrics={"avg_wait_time": 10.0},
                varied_metrics=[
                    {"avg_wait_time": 8.0},  # -20%
                    {"avg_wait_time": 10.0},  # 0%
                    {"avg_wait_time": 12.0},  # +20%
                ],
                sensitivity_index=0.4,
            )
        ]

        tornado_data = create_tornado_data(results, metric="avg_wait_time")

        item = tornado_data[0]
        assert abs(item["low_change"] - (-20.0)) < 0.1
        assert abs(item["high_change"] - 20.0) < 0.1
        assert abs(item["range"] - 40.0) < 0.1


class TestRunReplications:
    """Test running multiple replications."""

    def test_run_replications_uses_different_seeds(self, minimal_config):
        """Should use different random seeds for each replication."""

        def mock_simulation(config):
            """Mock simulation that returns seed."""
            metrics = SimulationMetrics()
            # Store seed in a dummy event
            metrics.record_event(
                "test", timestamp=0.0, seed=config.simulation.random_seed
            )
            return metrics

        results = run_replications(mock_simulation, minimal_config, num_replications=5)

        assert len(results) == 5

        # Check seeds are different
        seeds = [r.random_seed for r in results]
        assert len(set(seeds)) == 5  # All unique
        assert seeds == [42, 43, 44, 45, 46]

    def test_run_replications_returns_correct_structure(self, minimal_config):
        """Should return list of ReplicationResult objects."""

        def mock_simulation(config):
            metrics = SimulationMetrics()
            # Add a completed transfer
            patient = Patient(priority=Priority.URGENT)
            transfer = TransferRequest(patient=patient, requested_time=0.0)
            transfer.update_state(TransferState.DISPATCHED, 5.0)
            transfer.update_state(TransferState.COMPLETED, 60.0)
            metrics.add_transfer(transfer)
            return metrics

        results = run_replications(mock_simulation, minimal_config, num_replications=3)

        assert len(results) == 3
        for result in results:
            assert isinstance(result, ReplicationResult)
            assert result.completed_transfers == 1
            assert result.avg_wait_time == 5.0


class TestParameterSweep:
    """Test parameter sweep functionality."""

    def test_parameter_sweep_varies_parameter(self, minimal_config):
        """Should vary parameter across specified values."""
        call_count = {"count": 0}
        tested_values = []

        def mock_simulation(config):
            call_count["count"] += 1
            tested_values.append(config.demand.arrival_rate_per_hour)

            metrics = SimulationMetrics()
            # Return metrics proportional to arrival rate
            patient = Patient(priority=Priority.URGENT)
            transfer = TransferRequest(patient=patient, requested_time=0.0)
            transfer.update_state(TransferState.DISPATCHED, 5.0)
            transfer.update_state(TransferState.COMPLETED, 60.0)
            metrics.add_transfer(transfer)
            return metrics

        def set_arrival_rate(cfg, value):
            cfg.demand.arrival_rate_per_hour = value

        result = parameter_sweep(
            mock_simulation,
            minimal_config,
            "arrival_rate",
            [5.0, 10.0, 15.0],
            set_arrival_rate,
            num_replications=2,
        )

        # Should run 3 values × 2 replications = 6 simulations
        assert call_count["count"] == 6
        assert result.parameter_name == "arrival_rate"
        assert len(result.varied_metrics) == 3

    def test_parameter_sweep_calculates_sensitivity_index(self, minimal_config):
        """Should calculate sensitivity index based on metric range."""

        def mock_simulation(config):
            metrics = SimulationMetrics()
            # Create wait time proportional to arrival rate
            rate = config.demand.arrival_rate_per_hour
            patient = Patient(priority=Priority.URGENT)
            transfer = TransferRequest(patient=patient, requested_time=0.0)
            transfer.update_state(
                TransferState.DISPATCHED, rate
            )  # Use rate as wait time
            transfer.update_state(TransferState.COMPLETED, rate + 50.0)
            metrics.add_transfer(transfer)
            return metrics

        def set_arrival_rate(cfg, value):
            cfg.demand.arrival_rate_per_hour = value

        result = parameter_sweep(
            mock_simulation,
            minimal_config,
            "arrival_rate",
            [5.0, 10.0, 15.0],
            set_arrival_rate,
            num_replications=1,
        )

        # Sensitivity should be (15-5)/5 = 2.0
        assert result.sensitivity_index > 0

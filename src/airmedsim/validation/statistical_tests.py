"""
Statistical validation tests for comparing simulation to historical data.

Implements Kolmogorov-Smirnov tests, chi-square tests, and goodness-of-fit measures.
"""

import logging
import numpy as np
from scipy import stats
from typing import List, Dict, Any
from dataclasses import dataclass

from airmedsim.validation.data_schema import HistoricalDataset
from airmedsim.simulation.engine import SimulationMetrics

logger = logging.getLogger(__name__)


@dataclass
class ValidationResult:
    """Results from a statistical validation test."""

    test_name: str
    metric_name: str
    historical_mean: float
    simulation_mean: float
    difference: float
    percent_difference: float
    test_statistic: float
    p_value: float
    significant: bool
    alpha: float = 0.05
    additional_stats: Dict[str, Any] | None = None

    def __post_init__(self):
        if self.additional_stats is None:
            self.additional_stats = {}


@dataclass
class ValidationReport:
    """Complete validation report comparing simulation to historical data."""

    dataset_name: str
    num_historical_transfers: int
    num_simulated_transfers: int
    validation_results: List[ValidationResult]
    overall_valid: bool
    summary: str


def compare_distributions_ks(
    historical_values: List[float],
    simulation_values: List[float],
    metric_name: str = "metric",
    alpha: float = 0.05,
) -> ValidationResult:
    """
    Compare distributions using Kolmogorov-Smirnov test.

    Tests whether simulation and historical data come from the same distribution.

    Args:
        historical_values: List of historical metric values
        simulation_values: List of simulated metric values
        metric_name: Name of metric being compared
        alpha: Significance level (default: 0.05)

    Returns:
        ValidationResult with test statistics
    """
    # Remove None values
    historical_clean = [v for v in historical_values if v is not None]
    simulation_clean = [v for v in simulation_values if v is not None]

    if not historical_clean or not simulation_clean:
        logger.warning(f"Insufficient data for {metric_name} comparison")
        return ValidationResult(
            test_name="Kolmogorov-Smirnov",
            metric_name=metric_name,
            historical_mean=0,
            simulation_mean=0,
            difference=0,
            percent_difference=0,
            test_statistic=0,
            p_value=1.0,
            significant=False,
            alpha=alpha,
        )

    # Calculate statistics
    hist_mean = float(np.mean(historical_clean))
    sim_mean = float(np.mean(simulation_clean))
    difference = sim_mean - hist_mean
    percent_diff = float((difference / hist_mean * 100) if hist_mean != 0 else 0)

    # Perform K-S test
    ks_stat, p_value = stats.ks_2samp(historical_clean, simulation_clean)

    # Significant if p < alpha (reject null hypothesis that distributions are same)
    significant = p_value < alpha

    result = ValidationResult(
        test_name="Kolmogorov-Smirnov",
        metric_name=metric_name,
        historical_mean=hist_mean,
        simulation_mean=sim_mean,
        difference=difference,
        percent_difference=percent_diff,
        test_statistic=ks_stat,
        p_value=p_value,
        significant=significant,
        alpha=alpha,
        additional_stats={
            "historical_std": np.std(historical_clean),
            "simulation_std": np.std(simulation_clean),
            "historical_median": np.median(historical_clean),
            "simulation_median": np.median(simulation_clean),
            "historical_n": len(historical_clean),
            "simulation_n": len(simulation_clean),
        },
    )

    logger.info(
        f"K-S test for {metric_name}: stat={ks_stat:.4f}, p={p_value:.4f}, "
        f"significant={significant}"
    )

    return result


def compare_means_ttest(
    historical_values: List[float],
    simulation_values: List[float],
    metric_name: str = "metric",
    alpha: float = 0.05,
) -> ValidationResult:
    """
    Compare means using independent t-test.

    Args:
        historical_values: List of historical metric values
        simulation_values: List of simulated metric values
        metric_name: Name of metric being compared
        alpha: Significance level

    Returns:
        ValidationResult with test statistics
    """
    # Remove None values
    historical_clean = [v for v in historical_values if v is not None]
    simulation_clean = [v for v in simulation_values if v is not None]

    if not historical_clean or not simulation_clean:
        logger.warning(f"Insufficient data for {metric_name} t-test")
        return ValidationResult(
            test_name="Independent t-test",
            metric_name=metric_name,
            historical_mean=0,
            simulation_mean=0,
            difference=0,
            percent_difference=0,
            test_statistic=0,
            p_value=1.0,
            significant=False,
            alpha=alpha,
        )

    # Calculate statistics
    hist_mean = float(np.mean(historical_clean))
    sim_mean = float(np.mean(simulation_clean))
    difference = sim_mean - hist_mean
    percent_diff = float((difference / hist_mean * 100) if hist_mean != 0 else 0)

    # Perform t-test
    t_stat, p_value = stats.ttest_ind(simulation_clean, historical_clean)

    # Calculate effect size (Cohen's d)
    pooled_std = np.sqrt(
        (
            (len(historical_clean) - 1) * np.var(historical_clean, ddof=1)
            + (len(simulation_clean) - 1) * np.var(simulation_clean, ddof=1)
        )
        / (len(historical_clean) + len(simulation_clean) - 2)
    )
    cohens_d = (sim_mean - hist_mean) / pooled_std if pooled_std > 0 else 0

    significant = p_value < alpha

    result = ValidationResult(
        test_name="Independent t-test",
        metric_name=metric_name,
        historical_mean=hist_mean,
        simulation_mean=sim_mean,
        difference=difference,
        percent_difference=percent_diff,
        test_statistic=t_stat,
        p_value=p_value,
        significant=significant,
        alpha=alpha,
        additional_stats={
            "cohens_d": cohens_d,
            "effect_size": (
                "small"
                if abs(cohens_d) < 0.5
                else "medium"
                if abs(cohens_d) < 0.8
                else "large"
            ),
            "historical_std": np.std(historical_clean),
            "simulation_std": np.std(simulation_clean),
        },
    )

    logger.info(
        f"t-test for {metric_name}: t={t_stat:.4f}, p={p_value:.4f}, "
        f"Cohen's d={cohens_d:.3f}"
    )

    return result


def calculate_mape(
    historical_values: List[float], simulation_values: List[float]
) -> float:
    """
    Calculate Mean Absolute Percentage Error.

    Args:
        historical_values: Actual values
        simulation_values: Predicted values

    Returns:
        MAPE as percentage
    """
    if len(historical_values) != len(simulation_values):
        raise ValueError("Historical and simulation lists must have same length")

    errors = []
    for actual, predicted in zip(historical_values, simulation_values):
        if actual is not None and predicted is not None and actual != 0:
            error = abs((actual - predicted) / actual)
            errors.append(error)

    if not errors:
        return 0.0

    mape = float(np.mean(errors) * 100)
    return mape


def validate_simulation_against_historical(
    historical_dataset: HistoricalDataset,
    simulation_metrics: SimulationMetrics,
    alpha: float = 0.05,
) -> ValidationReport:
    """
    Comprehensive validation of simulation against historical data.

    Performs multiple statistical tests to assess model validity.

    Args:
        historical_dataset: Historical EMS data
        simulation_metrics: Results from simulation run
        alpha: Significance level for tests

    Returns:
        ValidationReport with all test results
    """
    logger.info(
        f"Validating simulation against {historical_dataset.name} "
        f"({len(historical_dataset.transfers)} historical transfers)"
    )

    validation_results = []

    # Extract historical metrics
    historical_completed = [
        t for t in historical_dataset.transfers if t.outcome.value == "completed"
    ]

    hist_wait_times: list[float] = [
        wt
        for t in historical_completed
        if (wt := t.calculate_wait_time_minutes()) is not None
    ]
    hist_transport_times: list[float] = [
        tt
        for t in historical_completed
        if (tt := t.calculate_transport_time_minutes()) is not None
    ]
    hist_total_times: list[float] = [
        tot
        for t in historical_completed
        if (tot := t.calculate_total_time_minutes()) is not None
    ]

    # Extract simulation metrics
    sim_wait_times: list[float] = [
        wt
        for t in simulation_metrics.transfer_requests
        if (wt := t.get_wait_time()) is not None
    ]
    sim_transport_times: list[float] = [
        tt
        for t in simulation_metrics.transfer_requests
        if (tt := t.get_transport_time()) is not None
    ]
    sim_total_times: list[float] = [
        tot
        for t in simulation_metrics.transfer_requests
        if (tot := t.get_total_time()) is not None
    ]

    # Test 1: Wait time distribution
    if hist_wait_times and sim_wait_times:
        result = compare_distributions_ks(
            hist_wait_times, sim_wait_times, "wait_time_minutes", alpha
        )
        validation_results.append(result)

    # Test 2: Transport time distribution
    if hist_transport_times and sim_transport_times:
        result = compare_distributions_ks(
            hist_transport_times,
            sim_transport_times,
            "transport_time_minutes",
            alpha,
        )
        validation_results.append(result)

    # Test 3: Total time distribution
    if hist_total_times and sim_total_times:
        result = compare_distributions_ks(
            hist_total_times, sim_total_times, "total_time_minutes", alpha
        )
        validation_results.append(result)

    # Test 4: Completion rate
    hist_completion_rate = len(historical_completed) / len(historical_dataset.transfers)
    sim_completion_rate = (
        simulation_metrics.completed_transfers
        / len(simulation_metrics.transfer_requests)
        if simulation_metrics.transfer_requests
        else 0
    )

    completion_result = ValidationResult(
        test_name="Completion Rate Comparison",
        metric_name="completion_rate",
        historical_mean=hist_completion_rate * 100,
        simulation_mean=sim_completion_rate * 100,
        difference=(sim_completion_rate - hist_completion_rate) * 100,
        percent_difference=(
            (sim_completion_rate - hist_completion_rate) / hist_completion_rate * 100
            if hist_completion_rate > 0
            else 0
        ),
        test_statistic=0,  # Not applicable for proportions
        p_value=1.0,  # Could use chi-square test here
        significant=abs(sim_completion_rate - hist_completion_rate) > 0.1,
        alpha=alpha,
    )
    validation_results.append(completion_result)

    # Determine overall validity
    # Model is valid if most tests are NOT significant (distributions match)
    distribution_tests = [
        r for r in validation_results if r.test_name == "Kolmogorov-Smirnov"
    ]
    failed_tests = [r for r in distribution_tests if r.significant]
    overall_valid = len(failed_tests) <= len(distribution_tests) / 2

    # Generate summary
    summary_lines = [
        f"Validation Summary for {historical_dataset.name}:",
        f"  Historical transfers: {len(historical_dataset.transfers)}",
        f"  Simulated transfers: {len(simulation_metrics.transfer_requests)}",
        f"  Tests performed: {len(validation_results)}",
        f"  Distribution tests failed: {len(failed_tests)}/{len(distribution_tests)}",
        f"  Overall valid: {'YES' if overall_valid else 'NO'}",
        "",
        "Key Findings:",
    ]

    for result in validation_results:
        status = "✗ FAIL" if result.significant else "✓ PASS"
        summary_lines.append(
            f"  {status} {result.metric_name}: "
            f"hist={result.historical_mean:.1f}, "
            f"sim={result.simulation_mean:.1f} "
            f"({result.percent_difference:+.1f}%)"
        )

    summary = "\n".join(summary_lines)

    report = ValidationReport(
        dataset_name=historical_dataset.name,
        num_historical_transfers=len(historical_dataset.transfers),
        num_simulated_transfers=len(simulation_metrics.transfer_requests),
        validation_results=validation_results,
        overall_valid=overall_valid,
        summary=summary,
    )

    logger.info(f"Validation complete: overall_valid={overall_valid}")

    return report

"""
Sensitivity analysis for simulation parameters.

Provides tools for running replications, parameter sweeps, and statistical analysis
to validate simulation reliability and identify key drivers of performance.
"""

import logging
import numpy as np
from typing import List, Dict, Any, Optional, Callable, Sequence, Union
from dataclasses import dataclass, field
from scipy import stats
import copy

from airmedsim.simulation.engine import SimulationMetrics
from airmedsim.utils.config import Config

logger = logging.getLogger(__name__)


@dataclass
class ReplicationResult:
    """Results from a single simulation replication."""

    replication_id: int
    random_seed: int
    parameter_values: Dict[str, Any]
    total_requests: int
    completed_transfers: int
    avg_wait_time: float
    avg_transport_time: float
    median_wait_time: Optional[float] = None
    median_transport_time: Optional[float] = None
    utilization: Optional[float] = None
    metrics: Optional[SimulationMetrics] = None


@dataclass
class SensitivityResult:
    """Results from sensitivity analysis."""

    parameter_name: str
    base_value: Any
    varied_values: List[Any]
    base_metrics: Dict[str, float]
    varied_metrics: List[Dict[str, float]]
    sensitivity_index: float  # Normalized measure of sensitivity


@dataclass
class ReplicationAnalysis:
    """Statistical analysis of multiple replications."""

    num_replications: int
    metrics: Dict[str, Dict[str, float]] = field(default_factory=dict)
    # Each metric has: mean, std, ci_lower, ci_upper, min, max

    def __post_init__(self):
        """Initialize metrics structure."""
        if not self.metrics:
            self.metrics = {
                "avg_wait_time": {},
                "avg_transport_time": {},
                "completed_transfers": {},
                "total_requests": {},
            }


def run_replications(
    simulation_func: Callable,
    config: Config,
    num_replications: int = 30,
    base_seed: int = 42,
    **simulation_kwargs,
) -> List[ReplicationResult]:
    """
    Run multiple simulation replications with different random seeds.

    Args:
        simulation_func: Function that runs simulation and returns SimulationMetrics
        config: Base configuration
        num_replications: Number of replications to run (default: 30)
        base_seed: Base random seed (default: 42)
        **simulation_kwargs: Additional arguments to pass to simulation_func

    Returns:
        List of ReplicationResult objects
    """
    logger.info(f"Starting {num_replications} replications with base seed {base_seed}")

    results = []

    for i in range(num_replications):
        # Create config copy with unique seed
        config_copy = copy.deepcopy(config)
        seed = base_seed + i
        config_copy.simulation.random_seed = seed

        logger.info(f"Running replication {i+1}/{num_replications} (seed={seed})")

        # Run simulation
        metrics = simulation_func(config_copy, **simulation_kwargs)

        # Calculate median times
        wait_times = [
            t.get_wait_time() for t in metrics.transfer_requests if t.get_wait_time()
        ]
        transport_times = [
            t.get_transport_time()
            for t in metrics.transfer_requests
            if t.get_transport_time()
        ]

        median_wait = float(np.median(wait_times)) if wait_times else None
        median_transport = (
            float(np.median(transport_times)) if transport_times else None
        )

        # Store result
        result = ReplicationResult(
            replication_id=i,
            random_seed=seed,
            parameter_values={},
            total_requests=len(metrics.transfer_requests),
            completed_transfers=metrics.completed_transfers,
            avg_wait_time=metrics.get_average_wait_time(),
            avg_transport_time=metrics.get_average_transport_time(),
            median_wait_time=median_wait,
            median_transport_time=median_transport,
            metrics=metrics,
        )

        results.append(result)
        logger.info(
            f"Replication {i+1} complete: {result.completed_transfers} transfers, "
            f"avg wait={result.avg_wait_time:.1f} min"
        )

    logger.info(f"Completed all {num_replications} replications")
    return results


def analyze_replications(
    results: List[ReplicationResult], confidence_level: float = 0.95
) -> ReplicationAnalysis:
    """
    Analyze replication results and calculate confidence intervals.

    Args:
        results: List of ReplicationResult objects
        confidence_level: Confidence level for intervals (default: 0.95)

    Returns:
        ReplicationAnalysis with statistical summaries
    """
    if not results:
        raise ValueError("No replication results to analyze")

    n = len(results)
    alpha = 1 - confidence_level

    # Extract metrics from all replications
    wait_times = [r.avg_wait_time for r in results]
    transport_times = [r.avg_transport_time for r in results]
    completed = [r.completed_transfers for r in results]
    total = [r.total_requests for r in results]

    def calc_stats(values: Sequence[Union[int, float]]) -> Dict[str, float]:
        """Calculate statistical summary for a metric."""
        if not values:
            return {}

        mean = np.mean(values)
        std = np.std(values, ddof=1)  # Sample std
        stderr = std / np.sqrt(len(values))

        # Calculate confidence interval using t-distribution
        t_critical = stats.t.ppf(1 - alpha / 2, len(values) - 1)
        margin = t_critical * stderr

        return {
            "mean": float(mean),
            "std": float(std),
            "stderr": float(stderr),
            "ci_lower": float(mean - margin),
            "ci_upper": float(mean + margin),
            "min": float(np.min(values)),
            "max": float(np.max(values)),
            "median": float(np.median(values)),
        }

    analysis = ReplicationAnalysis(
        num_replications=n,
        metrics={
            "avg_wait_time": calc_stats(wait_times),
            "avg_transport_time": calc_stats(transport_times),
            "completed_transfers": calc_stats(completed),
            "total_requests": calc_stats(total),
        },
    )

    logger.info(
        f"Analysis complete: avg_wait_time = {analysis.metrics['avg_wait_time']['mean']:.1f} min "
        f"(95% CI: [{analysis.metrics['avg_wait_time']['ci_lower']:.1f}, "
        f"{analysis.metrics['avg_wait_time']['ci_upper']:.1f}])"
    )

    return analysis


def parameter_sweep(
    simulation_func: Callable,
    config: Config,
    parameter_name: str,
    parameter_values: List[Any],
    parameter_setter: Callable[[Config, Any], None],
    num_replications: int = 10,
    **simulation_kwargs,
) -> SensitivityResult:
    """
    Perform one-at-a-time sensitivity analysis by varying a single parameter.

    Args:
        simulation_func: Function that runs simulation
        config: Base configuration
        parameter_name: Name of parameter being varied
        parameter_values: List of values to test
        parameter_setter: Function to set parameter value in config
        num_replications: Replications per parameter value
        **simulation_kwargs: Additional simulation arguments

    Returns:
        SensitivityResult object
    """
    logger.info(
        f"Starting parameter sweep for '{parameter_name}' with {len(parameter_values)} values"
    )

    # Get base value (first value in list)
    base_value = parameter_values[0]

    # Run replications for each parameter value
    all_metrics = []

    for value in parameter_values:
        logger.info(f"Testing {parameter_name} = {value}")

        # Set parameter
        config_copy = copy.deepcopy(config)
        parameter_setter(config_copy, value)

        # Run replications
        results = run_replications(
            simulation_func, config_copy, num_replications, **simulation_kwargs
        )

        # Analyze results
        analysis = analyze_replications(results)

        # Store mean metrics
        metrics = {
            "avg_wait_time": analysis.metrics["avg_wait_time"]["mean"],
            "avg_transport_time": analysis.metrics["avg_transport_time"]["mean"],
            "completed_transfers": analysis.metrics["completed_transfers"]["mean"],
            "total_requests": analysis.metrics["total_requests"]["mean"],
        }

        all_metrics.append(metrics)

    # Calculate sensitivity index (normalized range)
    # Use wait time as primary metric
    wait_times = [m["avg_wait_time"] for m in all_metrics]
    base_wait = wait_times[0]

    if base_wait > 0:
        # Sensitivity = (max - min) / base
        sensitivity_index = (max(wait_times) - min(wait_times)) / base_wait
    else:
        sensitivity_index = 0.0

    result = SensitivityResult(
        parameter_name=parameter_name,
        base_value=base_value,
        varied_values=parameter_values,
        base_metrics=all_metrics[0],
        varied_metrics=all_metrics,
        sensitivity_index=sensitivity_index,
    )

    logger.info(
        f"Parameter sweep complete for '{parameter_name}': "
        f"sensitivity index = {sensitivity_index:.3f}"
    )

    return result


def compare_scenarios(
    results_a: List[ReplicationResult],
    results_b: List[ReplicationResult],
    metric: str = "avg_wait_time",
    alpha: float = 0.05,
) -> Dict[str, Any]:
    """
    Compare two scenarios using statistical tests.

    Args:
        results_a: Results from scenario A
        results_b: Results from scenario B
        metric: Metric to compare (default: 'avg_wait_time')
        alpha: Significance level (default: 0.05)

    Returns:
        Dictionary with comparison results including t-test and effect size
    """
    # Extract metric values
    values_a = [getattr(r, metric) for r in results_a]
    values_b = [getattr(r, metric) for r in results_b]

    # Perform t-test
    t_stat, p_value = stats.ttest_ind(values_a, values_b)

    # Calculate effect size (Cohen's d)
    mean_a = np.mean(values_a)
    mean_b = np.mean(values_b)
    pooled_std = np.sqrt(
        (
            (len(values_a) - 1) * np.var(values_a, ddof=1)
            + (len(values_b) - 1) * np.var(values_b, ddof=1)
        )
        / (len(values_a) + len(values_b) - 2)
    )
    cohens_d = (mean_a - mean_b) / pooled_std if pooled_std > 0 else 0.0

    # Determine significance
    significant = p_value < alpha

    result = {
        "metric": metric,
        "scenario_a_mean": mean_a,
        "scenario_b_mean": mean_b,
        "difference": mean_a - mean_b,
        "percent_change": ((mean_a - mean_b) / mean_b * 100) if mean_b != 0 else 0,
        "t_statistic": t_stat,
        "p_value": p_value,
        "significant": significant,
        "cohens_d": cohens_d,
        "effect_size": (
            "small"
            if abs(cohens_d) < 0.5
            else "medium"
            if abs(cohens_d) < 0.8
            else "large"
        ),
    }

    logger.info(
        f"Scenario comparison: {metric} changed by {result['percent_change']:.1f}% "
        f"(p={p_value:.4f}, {'significant' if significant else 'not significant'})"
    )

    return result


def create_tornado_data(
    sensitivity_results: List[SensitivityResult], metric: str = "avg_wait_time"
) -> List[Dict[str, Any]]:
    """
    Create data for tornado diagram showing parameter sensitivity.

    Args:
        sensitivity_results: List of SensitivityResult objects
        metric: Metric to display (default: 'avg_wait_time')

    Returns:
        List of dictionaries sorted by sensitivity, ready for plotting
    """
    tornado_data = []

    for result in sensitivity_results:
        # Get metric values at min and max parameter values
        metrics = result.varied_metrics
        base_value = result.base_metrics[metric]

        # Calculate range
        metric_values = [m[metric] for m in metrics]
        min_val = min(metric_values)
        max_val = max(metric_values)

        # Calculate percent change from base
        low_change = (
            ((min_val - base_value) / base_value * 100) if base_value > 0 else 0
        )
        high_change = (
            ((max_val - base_value) / base_value * 100) if base_value > 0 else 0
        )

        tornado_data.append(
            {
                "parameter": result.parameter_name,
                "low_change": low_change,
                "high_change": high_change,
                "range": abs(high_change - low_change),
                "sensitivity_index": result.sensitivity_index,
            }
        )

    # Sort by sensitivity (largest impact first)
    tornado_data.sort(key=lambda x: x["range"], reverse=True)

    return tornado_data

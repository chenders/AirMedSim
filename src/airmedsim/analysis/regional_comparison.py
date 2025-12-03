"""
Regional comparison and analysis tools.

Compare simulation results across different geographic regions to identify
best practices, regional variations, and optimization opportunities.
"""

import logging
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
import numpy as np

from airmedsim.utils.region_config import RegionConfig
from airmedsim.simulation.engine import SimulationMetrics

logger = logging.getLogger(__name__)


@dataclass
class RegionPerformanceMetrics:
    """Performance metrics for a single region."""

    region_id: str
    region_name: str

    # Volume metrics
    total_transfers: int
    completed_transfers: int
    refused_transfers: int
    completion_rate: float

    # Time metrics (minutes)
    mean_wait_time: float
    median_wait_time: float
    p95_wait_time: float
    mean_transport_time: float
    median_transport_time: float
    mean_total_time: float

    # Utilization metrics
    ambulance_utilization: float
    hospital_utilization: float

    # Distance metrics
    mean_distance_miles: float
    median_distance_miles: float

    # Additional statistics
    std_wait_time: float = 0.0
    std_transport_time: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "region_id": self.region_id,
            "region_name": self.region_name,
            "total_transfers": self.total_transfers,
            "completed_transfers": self.completed_transfers,
            "refused_transfers": self.refused_transfers,
            "completion_rate": self.completion_rate,
            "mean_wait_time": self.mean_wait_time,
            "median_wait_time": self.median_wait_time,
            "p95_wait_time": self.p95_wait_time,
            "mean_transport_time": self.mean_transport_time,
            "median_transport_time": self.median_transport_time,
            "mean_total_time": self.mean_total_time,
            "ambulance_utilization": self.ambulance_utilization,
            "hospital_utilization": self.hospital_utilization,
            "mean_distance_miles": self.mean_distance_miles,
            "median_distance_miles": self.median_distance_miles,
            "std_wait_time": self.std_wait_time,
            "std_transport_time": self.std_transport_time,
        }


@dataclass
class RegionalComparison:
    """Comparison results across multiple regions."""

    regions: Dict[str, RegionPerformanceMetrics]
    comparison_date: str
    summary: str = ""
    rankings: Dict[str, List[str]] = field(default_factory=dict)

    def rank_by_metric(self, metric: str, lower_is_better: bool = True):
        """
        Rank regions by a specific metric.

        Args:
            metric: Metric name to rank by (e.g., 'mean_wait_time')
            lower_is_better: If True, lower values are ranked higher
        """
        # Extract metric values
        values = []
        for region_id, metrics in self.regions.items():
            value = getattr(metrics, metric, None)
            if value is not None:
                values.append((region_id, value))

        # Sort
        values.sort(key=lambda x: x[1], reverse=not lower_is_better)

        # Store ranking
        self.rankings[metric] = [region_id for region_id, _ in values]

        return self.rankings[metric]

    def get_best_region(self, metric: str, lower_is_better: bool = True) -> str | None:
        """
        Get the best-performing region for a specific metric.

        Args:
            metric: Metric name
            lower_is_better: If True, lower values are better

        Returns:
            Region ID of best performer
        """
        if metric not in self.rankings:
            self.rank_by_metric(metric, lower_is_better)
        return self.rankings[metric][0] if self.rankings[metric] else None

    def calculate_relative_performance(
        self, metric: str, baseline_region_id: Optional[str] = None
    ) -> Dict[str, float]:
        """
        Calculate relative performance vs baseline.

        Args:
            metric: Metric to compare
            baseline_region_id: Region to use as baseline (None = use best)

        Returns:
            Dictionary mapping region_id to percent difference from baseline
        """
        if baseline_region_id is None:
            # Use best-performing region as baseline
            baseline_region_id = self.get_best_region(metric, lower_is_better=True)

        if baseline_region_id is None:
            return {}  # No regions to compare

        baseline_value = getattr(self.regions[baseline_region_id], metric)

        relative_perf = {}
        for region_id, metrics in self.regions.items():
            value = getattr(metrics, metric)
            if baseline_value != 0:
                pct_diff = ((value - baseline_value) / baseline_value) * 100
                relative_perf[region_id] = pct_diff
            else:
                relative_perf[region_id] = 0.0

        return relative_perf

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "regions": {
                region_id: metrics.to_dict()
                for region_id, metrics in self.regions.items()
            },
            "comparison_date": self.comparison_date,
            "summary": self.summary,
            "rankings": self.rankings,
        }


def calculate_region_metrics(
    region_config: RegionConfig, simulation_metrics: SimulationMetrics
) -> RegionPerformanceMetrics:
    """
    Calculate performance metrics for a single region.

    Args:
        region_config: Region configuration
        simulation_metrics: Results from simulation run

    Returns:
        RegionPerformanceMetrics with calculated statistics
    """
    # Extract time metrics
    wait_times: list[float] = [
        wt
        for t in simulation_metrics.transfer_requests
        if (wt := t.get_wait_time()) is not None
    ]

    transport_times: list[float] = [
        tt
        for t in simulation_metrics.transfer_requests
        if (tt := t.get_transport_time()) is not None
    ]

    total_times: list[float] = [
        tot
        for t in simulation_metrics.transfer_requests
        if (tot := t.get_total_time()) is not None
    ]

    distances: list[float] = [
        t.distance_miles
        for t in simulation_metrics.transfer_requests
        if hasattr(t, "distance_miles") and t.distance_miles is not None
    ]

    # Calculate completion rate
    total = len(simulation_metrics.transfer_requests)
    completed = simulation_metrics.completed_transfers
    refused = total - completed
    completion_rate = completed / total if total > 0 else 0.0

    # Calculate utilization (approximation based on busy time)
    # This would need more detailed tracking in actual implementation
    ambulance_util = min(
        (
            simulation_metrics.avg_ambulance_utilization
            if hasattr(simulation_metrics, "avg_ambulance_utilization")
            else 0.6
        ),
        1.0,
    )

    hospital_util = min(
        (
            simulation_metrics.avg_hospital_utilization
            if hasattr(simulation_metrics, "avg_hospital_utilization")
            else 0.7
        ),
        1.0,
    )

    return RegionPerformanceMetrics(
        region_id=region_config.region_id,
        region_name=region_config.name,
        total_transfers=total,
        completed_transfers=completed,
        refused_transfers=refused,
        completion_rate=completion_rate,
        mean_wait_time=float(np.mean(wait_times)) if wait_times else 0.0,
        median_wait_time=float(np.median(wait_times)) if wait_times else 0.0,
        p95_wait_time=float(np.percentile(wait_times, 95)) if wait_times else 0.0,
        mean_transport_time=float(np.mean(transport_times)) if transport_times else 0.0,
        median_transport_time=(
            float(np.median(transport_times)) if transport_times else 0.0
        ),
        mean_total_time=float(np.mean(total_times)) if total_times else 0.0,
        ambulance_utilization=ambulance_util,
        hospital_utilization=hospital_util,
        mean_distance_miles=float(np.mean(distances)) if distances else 0.0,
        median_distance_miles=float(np.median(distances)) if distances else 0.0,
        std_wait_time=float(np.std(wait_times)) if wait_times else 0.0,
        std_transport_time=float(np.std(transport_times)) if transport_times else 0.0,
    )


def compare_regions(
    region_results: Dict[str, tuple[RegionConfig, SimulationMetrics]],
) -> RegionalComparison:
    """
    Compare performance across multiple regions.

    Args:
        region_results: Dict mapping region_id to (RegionConfig, SimulationMetrics)

    Returns:
        RegionalComparison with comparative analysis
    """
    from datetime import datetime

    logger.info(f"Comparing {len(region_results)} regions")

    # Calculate metrics for each region
    region_metrics: Dict[str, RegionPerformanceMetrics] = {}
    for region_id, (config, sim_metrics) in region_results.items():
        region_metrics[region_id] = calculate_region_metrics(config, sim_metrics)

    # Create comparison
    comparison = RegionalComparison(
        regions=region_metrics, comparison_date=datetime.now().isoformat()
    )

    # Rank by key metrics
    comparison.rank_by_metric("mean_wait_time", lower_is_better=True)
    comparison.rank_by_metric("completion_rate", lower_is_better=False)
    comparison.rank_by_metric("mean_total_time", lower_is_better=True)
    comparison.rank_by_metric("ambulance_utilization", lower_is_better=False)

    # Generate summary
    summary_lines = [
        f"Regional Comparison - {len(region_results)} regions analyzed",
        "",
        "Best Performers:",
        f"  Lowest Wait Time: {comparison.get_best_region('mean_wait_time')}",
        f"  Highest Completion Rate: {comparison.get_best_region('completion_rate', lower_is_better=False)}",
        f"  Best Utilization: {comparison.get_best_region('ambulance_utilization', lower_is_better=False)}",
        "",
        "Key Metrics by Region:",
    ]

    for region_id, metrics in region_metrics.items():
        summary_lines.append(
            f"  {metrics.region_name}: "
            f"wait={metrics.mean_wait_time:.1f}min, "
            f"completion={metrics.completion_rate*100:.1f}%, "
            f"util={metrics.ambulance_utilization*100:.0f}%"
        )

    comparison.summary = "\n".join(summary_lines)

    logger.info(f"Comparison complete")
    return comparison


def identify_best_practices(
    comparison: RegionalComparison, region_configs: Dict[str, RegionConfig]
) -> Dict[str, Any]:
    """
    Identify best practices from top-performing regions.

    Args:
        comparison: Regional comparison results
        region_configs: Region configurations

    Returns:
        Dictionary with identified best practices
    """
    best_practices: Dict[str, Any] = {
        "wait_time_leaders": [],
        "completion_rate_leaders": [],
        "common_characteristics": [],
    }

    # Identify top performers for each metric
    wait_time_ranking = comparison.rankings.get("mean_wait_time", [])
    if wait_time_ranking:
        top_3_wait = wait_time_ranking[:3]
        for region_id in top_3_wait:
            config = region_configs[region_id]
            metrics = comparison.regions[region_id]
            best_practices["wait_time_leaders"].append(
                {
                    "region": config.name,
                    "mean_wait_time": metrics.mean_wait_time,
                    "dispatch_strategy": config.config.to_dict()
                    .get("dispatch", {})
                    .get("strategy", "unknown"),
                    "ambulances": len(config.config.ambulances),
                    "hospitals": len(config.config.hospitals),
                }
            )

    completion_ranking = comparison.rankings.get("completion_rate", [])
    if completion_ranking:
        top_3_completion = completion_ranking[:3]
        for region_id in top_3_completion:
            config = region_configs[region_id]
            metrics = comparison.regions[region_id]
            best_practices["completion_rate_leaders"].append(
                {
                    "region": config.name,
                    "completion_rate": metrics.completion_rate,
                    "total_beds": sum(
                        h.get("total_beds", 0) for h in config.config.hospitals
                    ),
                    "avg_available_beds": (
                        sum(h.get("available_beds", 0) for h in config.config.hospitals)
                        / len(config.config.hospitals)
                        if config.config.hospitals
                        else 0
                    ),
                }
            )

    # Look for common characteristics in top performers
    top_performers = set(wait_time_ranking[:2] if wait_time_ranking else [])
    if top_performers:
        dispatch_strategies = [
            region_configs[rid].config.to_dict().get("dispatch", {}).get("strategy")
            for rid in top_performers
        ]
        if dispatch_strategies and len(set(dispatch_strategies)) == 1:
            best_practices["common_characteristics"].append(
                f"Top performers use '{dispatch_strategies[0]}' dispatch strategy"
            )

    return best_practices

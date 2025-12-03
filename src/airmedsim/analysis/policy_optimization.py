"""
Policy optimization and comparison framework.

Enables systematic testing of coordination policies across different scenarios
and regions to identify optimal strategies.
"""

import logging
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from enum import Enum
import numpy as np

from airmedsim.simulation.dispatch import DispatchStrategy
from airmedsim.simulation.engine import SimulationMetrics
from airmedsim.utils.region_config import RegionConfig

logger = logging.getLogger(__name__)


class ObjectiveType(Enum):
    """Optimization objective types."""

    MINIMIZE = "minimize"
    MAXIMIZE = "maximize"


@dataclass
class PolicyObjective:
    """Single optimization objective."""

    name: str
    metric_key: str  # Key to extract from metrics
    objective_type: ObjectiveType
    weight: float = 1.0  # Weight in multi-objective optimization
    target_value: Optional[float] = None  # Target for constraint

    def evaluate(self, metrics: Dict[str, float]) -> float:
        """
        Evaluate objective value from metrics.

        Args:
            metrics: Dictionary of performance metrics

        Returns:
            Objective value (higher is better after normalization)
        """
        value = metrics.get(self.metric_key, 0.0)

        # Normalize: convert to "higher is better"
        if self.objective_type == ObjectiveType.MINIMIZE:
            # For minimization, use negative value
            return -value * self.weight
        else:
            # For maximization, use positive value
            return value * self.weight


@dataclass
class PolicyConfig:
    """Configuration for a coordination policy."""

    policy_id: str
    name: str
    dispatch_strategy: DispatchStrategy
    description: str = ""
    parameters: Dict[str, Any] = field(default_factory=dict)

    # Optional policy-specific settings
    ambulance_allocation: Optional[str] = None  # "fixed", "dynamic", "predictive"
    bed_reservation_enabled: bool = False
    bed_reservation_timeout_minutes: float = 30.0
    air_ambulance_threshold_miles: Optional[float] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "policy_id": self.policy_id,
            "name": self.name,
            "dispatch_strategy": self.dispatch_strategy.value,
            "description": self.description,
            "parameters": self.parameters,
            "ambulance_allocation": self.ambulance_allocation,
            "bed_reservation_enabled": self.bed_reservation_enabled,
            "bed_reservation_timeout_minutes": self.bed_reservation_timeout_minutes,
            "air_ambulance_threshold_miles": self.air_ambulance_threshold_miles,
        }


@dataclass
class PolicyPerformance:
    """Performance results for a single policy."""

    policy_id: str
    policy_name: str
    metrics: Dict[str, float]  # All performance metrics
    objective_values: Dict[str, float]  # Evaluated objective values
    total_score: float  # Combined multi-objective score
    rank: Optional[int] = None
    notes: str = ""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "policy_id": self.policy_id,
            "policy_name": self.policy_name,
            "metrics": self.metrics,
            "objective_values": self.objective_values,
            "total_score": self.total_score,
            "rank": self.rank,
            "notes": self.notes,
        }


@dataclass
class ExperimentDesign:
    """Designed experiment for policy comparison."""

    experiment_id: str
    name: str
    description: str
    policies: List[PolicyConfig]
    objectives: List[PolicyObjective]
    region_config: Optional[RegionConfig] = None
    num_replications: int = 30  # For statistical validity
    confidence_level: float = 0.95

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "experiment_id": self.experiment_id,
            "name": self.name,
            "description": self.description,
            "policies": [p.to_dict() for p in self.policies],
            "objectives": [
                {
                    "name": obj.name,
                    "metric_key": obj.metric_key,
                    "objective_type": obj.objective_type.value,
                    "weight": obj.weight,
                    "target_value": obj.target_value,
                }
                for obj in self.objectives
            ],
            "num_replications": self.num_replications,
            "confidence_level": self.confidence_level,
        }


@dataclass
class ExperimentResults:
    """Results from policy comparison experiment."""

    experiment_id: str
    experiment_name: str
    policy_performances: List[PolicyPerformance]
    best_policy_id: str
    pareto_optimal_policies: List[str]  # Policies on Pareto frontier
    summary: str = ""
    recommendations: List[str] = field(default_factory=list)

    def rank_policies(self):
        """Rank policies by total score."""
        sorted_performances = sorted(
            self.policy_performances, key=lambda p: p.total_score, reverse=True
        )

        for rank, perf in enumerate(sorted_performances, start=1):
            perf.rank = rank

        # Update best policy
        if sorted_performances:
            self.best_policy_id = sorted_performances[0].policy_id

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "experiment_id": self.experiment_id,
            "experiment_name": self.experiment_name,
            "policy_performances": [p.to_dict() for p in self.policy_performances],
            "best_policy_id": self.best_policy_id,
            "pareto_optimal_policies": self.pareto_optimal_policies,
            "summary": self.summary,
            "recommendations": self.recommendations,
        }


def extract_metrics_from_simulation(
    simulation_metrics: SimulationMetrics,
) -> Dict[str, float]:
    """
    Extract relevant metrics from simulation results.

    Args:
        simulation_metrics: Results from simulation run

    Returns:
        Dictionary of performance metrics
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

    # Calculate metrics
    total_requests = len(simulation_metrics.transfer_requests)
    completed = simulation_metrics.completed_transfers
    completion_rate = completed / total_requests if total_requests > 0 else 0.0

    metrics = {
        "total_transfers": float(total_requests),
        "completed_transfers": float(completed),
        "completion_rate": completion_rate,
        "mean_wait_time": float(np.mean(wait_times)) if wait_times else 0.0,
        "median_wait_time": float(np.median(wait_times)) if wait_times else 0.0,
        "p95_wait_time": float(np.percentile(wait_times, 95)) if wait_times else 0.0,
        "std_wait_time": float(np.std(wait_times)) if wait_times else 0.0,
        "mean_transport_time": (
            float(np.mean(transport_times)) if transport_times else 0.0
        ),
        "median_transport_time": (
            float(np.median(transport_times)) if transport_times else 0.0
        ),
        "mean_total_time": float(np.mean(total_times)) if total_times else 0.0,
        "p95_total_time": float(np.percentile(total_times, 95)) if total_times else 0.0,
    }

    # Add utilization if available
    if hasattr(simulation_metrics, "avg_ambulance_utilization"):
        metrics["ambulance_utilization"] = simulation_metrics.avg_ambulance_utilization

    if hasattr(simulation_metrics, "avg_hospital_utilization"):
        metrics["hospital_utilization"] = simulation_metrics.avg_hospital_utilization

    return metrics


def evaluate_policy(
    policy: PolicyConfig, metrics: Dict[str, float], objectives: List[PolicyObjective]
) -> PolicyPerformance:
    """
    Evaluate policy performance against objectives.

    Args:
        policy: Policy configuration
        metrics: Performance metrics from simulation
        objectives: List of optimization objectives

    Returns:
        PolicyPerformance with evaluated objectives and score
    """
    objective_values = {}
    total_score = 0.0

    for objective in objectives:
        value = objective.evaluate(metrics)
        objective_values[objective.name] = value
        total_score += value

    return PolicyPerformance(
        policy_id=policy.policy_id,
        policy_name=policy.name,
        metrics=metrics,
        objective_values=objective_values,
        total_score=total_score,
    )


def find_pareto_optimal(
    performances: List[PolicyPerformance], objectives: List[PolicyObjective]
) -> List[str]:
    """
    Identify Pareto-optimal policies.

    A policy is Pareto-optimal if no other policy is strictly better on all objectives.

    Args:
        performances: List of policy performances
        objectives: List of objectives

    Returns:
        List of policy IDs that are Pareto-optimal
    """
    pareto_optimal = []

    for i, perf_i in enumerate(performances):
        is_dominated = False

        for j, perf_j in enumerate(performances):
            if i == j:
                continue

            # Check if perf_j dominates perf_i
            # (better on all objectives)
            dominates = True
            for obj in objectives:
                val_i = perf_i.objective_values.get(obj.name, 0.0)
                val_j = perf_j.objective_values.get(obj.name, 0.0)

                if val_j <= val_i:  # Not strictly better
                    dominates = False
                    break

            if dominates:
                is_dominated = True
                break

        if not is_dominated:
            pareto_optimal.append(perf_i.policy_id)

    return pareto_optimal


def generate_recommendations(
    experiment: ExperimentDesign, results: ExperimentResults
) -> List[str]:
    """
    Generate policy recommendations based on experiment results.

    Args:
        experiment: Experiment design
        results: Experiment results

    Returns:
        List of recommendation strings
    """
    recommendations = []

    # Get best overall policy
    best_perf = next(
        (
            p
            for p in results.policy_performances
            if p.policy_id == results.best_policy_id
        ),
        None,
    )

    if best_perf:
        recommendations.append(
            f"Overall best policy: '{best_perf.policy_name}' "
            f"(score: {best_perf.total_score:.2f})"
        )

        # Highlight key strengths
        for obj in experiment.objectives:
            obj_value = best_perf.metrics.get(obj.metric_key, 0.0)
            recommendations.append(
                f"  - {obj.name}: {obj_value:.2f} "
                f"({'minimized' if obj.objective_type == ObjectiveType.MINIMIZE else 'maximized'})"
            )

    # Identify Pareto-optimal policies
    if len(results.pareto_optimal_policies) > 1:
        recommendations.append(
            f"{len(results.pareto_optimal_policies)} policies are Pareto-optimal "
            "(no single best choice - trade-offs exist)"
        )

        for policy_id in results.pareto_optimal_policies:
            perf = next(
                (p for p in results.policy_performances if p.policy_id == policy_id),
                None,
            )
            if perf and perf.policy_id != results.best_policy_id:
                recommendations.append(f"  - Alternative: '{perf.policy_name}'")

    # Identify worst performer
    worst_perf = min(results.policy_performances, key=lambda p: p.total_score)
    if worst_perf.policy_id != results.best_policy_id:
        recommendations.append(
            f"Avoid: '{worst_perf.policy_name}' "
            f"(score: {worst_perf.total_score:.2f})"
        )

    return recommendations


def run_policy_experiment(
    experiment: ExperimentDesign,
    simulation_runner: Any,  # Function to run simulation with policy
) -> ExperimentResults:
    """
    Run designed experiment comparing policies.

    Args:
        experiment: Experiment design with policies and objectives
        simulation_runner: Function that takes (policy, region_config) and returns SimulationMetrics

    Returns:
        ExperimentResults with performance comparison
    """
    logger.info(f"Running policy experiment: {experiment.name}")
    logger.info(f"Comparing {len(experiment.policies)} policies")

    performances = []

    for policy in experiment.policies:
        logger.info(f"Testing policy: {policy.name}")

        # Run simulation with this policy
        # In practice, would run multiple replications
        metrics_list = []
        for rep in range(experiment.num_replications):
            sim_metrics = simulation_runner(policy, experiment.region_config)
            metrics = extract_metrics_from_simulation(sim_metrics)
            metrics_list.append(metrics)

        # Average metrics across replications
        averaged_metrics = {}
        for key in metrics_list[0].keys():
            values = [m[key] for m in metrics_list]
            averaged_metrics[key] = float(np.mean(values))

        # Evaluate policy
        performance = evaluate_policy(policy, averaged_metrics, experiment.objectives)
        performances.append(performance)

    # Find Pareto-optimal policies
    pareto_optimal = find_pareto_optimal(performances, experiment.objectives)

    # Create results
    results = ExperimentResults(
        experiment_id=experiment.experiment_id,
        experiment_name=experiment.name,
        policy_performances=performances,
        best_policy_id="",  # Will be set by rank_policies
        pareto_optimal_policies=pareto_optimal,
    )

    # Rank policies
    results.rank_policies()

    # Generate recommendations
    results.recommendations = generate_recommendations(experiment, results)

    # Generate summary
    summary_lines = [
        f"Policy Optimization Experiment: {experiment.name}",
        f"Policies tested: {len(experiment.policies)}",
        f"Replications per policy: {experiment.num_replications}",
        "",
        "Rankings:",
    ]

    for perf in sorted(
        results.policy_performances,
        key=lambda p: p.rank if p.rank is not None else float("inf"),
    ):
        summary_lines.append(
            f"  {perf.rank}. {perf.policy_name} (score: {perf.total_score:.2f})"
        )

    summary_lines.append("")
    summary_lines.append("Recommendations:")
    for rec in results.recommendations:
        summary_lines.append(f"  {rec}")

    results.summary = "\n".join(summary_lines)

    logger.info("Policy experiment complete")
    return results

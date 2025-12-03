"""
Cost-benefit analysis for EMS coordination policies.

Provides economic evaluation of different coordination strategies based on
operational costs, patient outcomes, and resource utilization.
"""

import logging
from typing import Dict, List, Any
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class CostParameters:
    """Cost parameters for economic analysis."""

    # Per-transfer costs
    ambulance_per_mile_ground: float = 12.50  # $ per mile
    ambulance_per_mile_air: float = 45.00  # $ per mile
    ambulance_per_hour_ground: float = 250.00  # $ per hour
    ambulance_per_hour_air: float = 2500.00  # $ per hour

    # Staff costs
    dispatcher_hourly_rate: float = 35.00  # $ per hour
    paramedic_hourly_rate: float = 28.00  # $ per hour
    emt_hourly_rate: float = 18.00  # $ per hour

    # Outcome costs
    cost_per_refused_transfer: float = 5000.00  # Administrative burden, patient risk
    cost_per_hour_delay: float = 1200.00  # Patient outcome degradation
    cost_per_adverse_event: float = 25000.00  # Medical complications

    # Benefits
    value_per_successful_transfer: float = 3500.00  # Appropriate care delivered
    value_per_hour_saved: float = 800.00  # Improved outcomes

    # Resource costs
    annual_cost_per_ambulance_ground: float = 150000.00  # Depreciation, maintenance
    annual_cost_per_ambulance_air: float = 1500000.00  # Much higher for helicopters

    def to_dict(self) -> Dict[str, float]:
        """Convert to dictionary."""
        return {
            "ambulance_per_mile_ground": self.ambulance_per_mile_ground,
            "ambulance_per_mile_air": self.ambulance_per_mile_air,
            "ambulance_per_hour_ground": self.ambulance_per_hour_ground,
            "ambulance_per_hour_air": self.ambulance_per_hour_air,
            "dispatcher_hourly_rate": self.dispatcher_hourly_rate,
            "paramedic_hourly_rate": self.paramedic_hourly_rate,
            "emt_hourly_rate": self.emt_hourly_rate,
            "cost_per_refused_transfer": self.cost_per_refused_transfer,
            "cost_per_hour_delay": self.cost_per_hour_delay,
            "cost_per_adverse_event": self.cost_per_adverse_event,
            "value_per_successful_transfer": self.value_per_successful_transfer,
            "value_per_hour_saved": self.value_per_hour_saved,
            "annual_cost_per_ambulance_ground": self.annual_cost_per_ambulance_ground,
            "annual_cost_per_ambulance_air": self.annual_cost_per_ambulance_air,
        }


@dataclass
class CostBreakdown:
    """Detailed cost breakdown for a policy."""

    policy_id: str
    policy_name: str

    # Operational costs
    ambulance_transport_costs: float = 0.0
    ambulance_time_costs: float = 0.0
    staff_costs: float = 0.0

    # Outcome costs (penalties)
    refused_transfer_costs: float = 0.0
    delay_costs: float = 0.0
    adverse_event_costs: float = 0.0

    # Benefits (negative costs)
    successful_transfer_value: float = 0.0
    time_saved_value: float = 0.0

    # Totals
    total_costs: float = 0.0
    total_benefits: float = 0.0
    net_benefit: float = 0.0  # benefits - costs
    benefit_cost_ratio: float = 0.0  # benefits / costs
    roi_percent: float = 0.0  # (net_benefit / costs) * 100

    def calculate_totals(self):
        """Calculate total costs, benefits, and derived metrics."""
        self.total_costs = (
            self.ambulance_transport_costs
            + self.ambulance_time_costs
            + self.staff_costs
            + self.refused_transfer_costs
            + self.delay_costs
            + self.adverse_event_costs
        )

        self.total_benefits = self.successful_transfer_value + self.time_saved_value

        self.net_benefit = self.total_benefits - self.total_costs

        if self.total_costs > 0:
            self.benefit_cost_ratio = self.total_benefits / self.total_costs
            self.roi_percent = (self.net_benefit / self.total_costs) * 100
        else:
            self.benefit_cost_ratio = 0.0
            self.roi_percent = 0.0

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "policy_id": self.policy_id,
            "policy_name": self.policy_name,
            "costs": {
                "ambulance_transport": self.ambulance_transport_costs,
                "ambulance_time": self.ambulance_time_costs,
                "staff": self.staff_costs,
                "refused_transfers": self.refused_transfer_costs,
                "delays": self.delay_costs,
                "adverse_events": self.adverse_event_costs,
                "total": self.total_costs,
            },
            "benefits": {
                "successful_transfers": self.successful_transfer_value,
                "time_saved": self.time_saved_value,
                "total": self.total_benefits,
            },
            "summary": {
                "net_benefit": self.net_benefit,
                "benefit_cost_ratio": self.benefit_cost_ratio,
                "roi_percent": self.roi_percent,
            },
        }


@dataclass
class PolicyComparison:
    """Economic comparison between policies."""

    baseline_policy_id: str
    alternative_policy_id: str
    baseline_costs: CostBreakdown
    alternative_costs: CostBreakdown

    incremental_cost: float = 0.0  # alternative - baseline
    incremental_benefit: float = 0.0
    incremental_net_benefit: float = 0.0
    cost_effectiveness_ratio: float = 0.0  # cost per unit improvement

    def calculate_incremental_analysis(self, _effectiveness_metric: str = "transfers"):
        """
        Calculate incremental cost-effectiveness.

        Args:
            effectiveness_metric: Metric for effectiveness (e.g., "transfers", "lives")
        """
        self.incremental_cost = (
            self.alternative_costs.total_costs - self.baseline_costs.total_costs
        )
        self.incremental_benefit = (
            self.alternative_costs.total_benefits - self.baseline_costs.total_benefits
        )
        self.incremental_net_benefit = self.incremental_benefit - self.incremental_cost

        # Calculate cost-effectiveness ratio
        # (cost per additional unit of effectiveness)
        if self.incremental_benefit > 0:
            self.cost_effectiveness_ratio = (
                self.incremental_cost / self.incremental_benefit
            )
        else:
            self.cost_effectiveness_ratio = float("inf")

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "baseline_policy": self.baseline_policy_id,
            "alternative_policy": self.alternative_policy_id,
            "incremental_analysis": {
                "incremental_cost": self.incremental_cost,
                "incremental_benefit": self.incremental_benefit,
                "incremental_net_benefit": self.incremental_net_benefit,
                "cost_effectiveness_ratio": self.cost_effectiveness_ratio,
            },
            "baseline_costs": self.baseline_costs.to_dict(),
            "alternative_costs": self.alternative_costs.to_dict(),
        }


def calculate_policy_costs(
    policy_id: str,
    policy_name: str,
    metrics: Dict[str, float],
    cost_params: CostParameters,
    num_ambulances_ground: int = 5,  # noqa: ARG001 reserved for future use
    num_ambulances_air: int = 2,  # noqa: ARG001 reserved for future use
    simulation_duration_hours: float = 168.0,
) -> CostBreakdown:
    """
    Calculate detailed cost breakdown for a policy.

    Args:
        policy_id: Policy identifier
        policy_name: Policy name
        metrics: Performance metrics from simulation
        cost_params: Cost parameters
        num_ambulances_ground: Number of ground ambulances
        num_ambulances_air: Number of air ambulances
        simulation_duration_hours: Length of simulation

    Returns:
        CostBreakdown with detailed cost analysis
    """
    breakdown = CostBreakdown(policy_id=policy_id, policy_name=policy_name)

    # Estimate ambulance costs based on utilization and average times
    total_transfers = metrics.get("total_transfers", 0)
    completed_transfers = metrics.get("completed_transfers", 0)
    mean_transport_time = metrics.get("mean_transport_time", 0.0)  # minutes
    mean_total_time = metrics.get("mean_total_time", 0.0)  # minutes

    # Assume average distance based on transport time (rough estimate)
    # Ground: 45 mph, Air: 150 mph
    avg_ground_distance = (mean_transport_time / 60.0) * 45.0  # miles
    avg_air_distance = (mean_transport_time / 60.0) * 150.0  # miles

    # Estimate split between ground and air (rough: 80% ground, 20% air for rural)
    ground_transfers = completed_transfers * 0.8
    air_transfers = completed_transfers * 0.2

    # Transport costs (distance-based)
    breakdown.ambulance_transport_costs = (
        ground_transfers * avg_ground_distance * cost_params.ambulance_per_mile_ground
        + air_transfers * avg_air_distance * cost_params.ambulance_per_mile_air
    )

    # Time costs (hourly)
    total_hours_ground = (ground_transfers * mean_total_time) / 60.0
    total_hours_air = (air_transfers * mean_total_time) / 60.0

    breakdown.ambulance_time_costs = (
        total_hours_ground * cost_params.ambulance_per_hour_ground
        + total_hours_air * cost_params.ambulance_per_hour_air
    )

    # Staff costs (simplified: dispatcher always working, crews per transfer)
    breakdown.staff_costs = (
        simulation_duration_hours * cost_params.dispatcher_hourly_rate
        + total_hours_ground * 2 * cost_params.paramedic_hourly_rate  # 2 paramedics
        + total_hours_air * 3 * cost_params.paramedic_hourly_rate  # 3 crew for air
    )

    # Refused transfer costs
    refused_transfers = total_transfers - completed_transfers
    breakdown.refused_transfer_costs = (
        refused_transfers * cost_params.cost_per_refused_transfer
    )

    # Delay costs (based on mean wait time)
    mean_wait_time = metrics.get("mean_wait_time", 0.0)  # minutes

    # Penalize delays beyond threshold (e.g., 30 minutes)
    threshold_wait_minutes = 30.0
    if mean_wait_time > threshold_wait_minutes:
        excess_wait_hours = (
            (mean_wait_time - threshold_wait_minutes) * total_transfers
        ) / 60.0
        breakdown.delay_costs = excess_wait_hours * cost_params.cost_per_hour_delay
    else:
        breakdown.delay_costs = 0.0

    # Adverse event costs (rough estimate based on long waits)
    # Assume 1% adverse event rate for waits > 60 min
    if mean_wait_time > 60.0:
        adverse_events = total_transfers * 0.01
        breakdown.adverse_event_costs = (
            adverse_events * cost_params.cost_per_adverse_event
        )
    else:
        breakdown.adverse_event_costs = 0.0

    # Benefits - successful transfers
    breakdown.successful_transfer_value = (
        completed_transfers * cost_params.value_per_successful_transfer
    )

    # Benefits - time saved (compared to worst case of 4 hours total)
    worst_case_hours = 4.0
    actual_avg_hours = mean_total_time / 60.0
    if actual_avg_hours < worst_case_hours:
        hours_saved_per_transfer = worst_case_hours - actual_avg_hours
        total_hours_saved = hours_saved_per_transfer * completed_transfers
        breakdown.time_saved_value = (
            total_hours_saved * cost_params.value_per_hour_saved
        )
    else:
        breakdown.time_saved_value = 0.0

    # Calculate totals
    breakdown.calculate_totals()

    return breakdown


def compare_policies_economically(
    baseline_breakdown: CostBreakdown,
    alternative_breakdown: CostBreakdown,
) -> PolicyComparison:
    """
    Perform incremental cost-effectiveness analysis.

    Args:
        baseline_breakdown: Cost breakdown for baseline policy
        alternative_breakdown: Cost breakdown for alternative policy

    Returns:
        PolicyComparison with incremental analysis
    """
    comparison = PolicyComparison(
        baseline_policy_id=baseline_breakdown.policy_id,
        alternative_policy_id=alternative_breakdown.policy_id,
        baseline_costs=baseline_breakdown,
        alternative_costs=alternative_breakdown,
    )

    comparison.calculate_incremental_analysis()

    return comparison


def generate_cost_benefit_report(
    policy_costs: List[CostBreakdown],
    cost_params: CostParameters,
) -> str:
    """
    Generate human-readable cost-benefit analysis report.

    Args:
        policy_costs: List of cost breakdowns for policies
        cost_params: Cost parameters used

    Returns:
        Formatted report string
    """
    lines = [
        "=" * 70,
        "COST-BENEFIT ANALYSIS REPORT",
        "=" * 70,
        "",
        f"Policies analyzed: {len(policy_costs)}",
        "",
        "=" * 70,
        "COST PARAMETERS",
        "=" * 70,
        f"Ambulance (ground): ${cost_params.ambulance_per_mile_ground:.2f}/mile, "
        f"${cost_params.ambulance_per_hour_ground:.2f}/hr",
        f"Ambulance (air): ${cost_params.ambulance_per_mile_air:.2f}/mile, "
        f"${cost_params.ambulance_per_hour_air:.2f}/hr",
        f"Cost per refused transfer: ${cost_params.cost_per_refused_transfer:,.2f}",
        f"Cost per hour delay: ${cost_params.cost_per_hour_delay:,.2f}",
        f"Value per successful transfer: ${cost_params.value_per_successful_transfer:,.2f}",
        "",
    ]

    # Sort by net benefit (highest first)
    sorted_costs = sorted(policy_costs, key=lambda x: x.net_benefit, reverse=True)

    lines.append("=" * 70)
    lines.append("POLICY RANKINGS (by Net Benefit)")
    lines.append("=" * 70)
    lines.append("")

    for rank, cost in enumerate(sorted_costs, 1):
        lines.append(f"{rank}. {cost.policy_name}")
        lines.append(f"   Total Costs: ${cost.total_costs:,.2f}")
        lines.append(f"   Total Benefits: ${cost.total_benefits:,.2f}")
        lines.append(f"   Net Benefit: ${cost.net_benefit:,.2f}")
        lines.append(f"   B/C Ratio: {cost.benefit_cost_ratio:.2f}")
        lines.append(f"   ROI: {cost.roi_percent:.1f}%")
        lines.append("")

    # Detailed breakdown for best policy
    if sorted_costs:
        best = sorted_costs[0]
        lines.append("=" * 70)
        lines.append(f"DETAILED BREAKDOWN - {best.policy_name}")
        lines.append("=" * 70)
        lines.append("")
        lines.append("Costs:")
        lines.append(f"  Ambulance transport: ${best.ambulance_transport_costs:,.2f}")
        lines.append(f"  Ambulance time: ${best.ambulance_time_costs:,.2f}")
        lines.append(f"  Staff: ${best.staff_costs:,.2f}")
        lines.append(f"  Refused transfers: ${best.refused_transfer_costs:,.2f}")
        lines.append(f"  Delays: ${best.delay_costs:,.2f}")
        lines.append(f"  Adverse events: ${best.adverse_event_costs:,.2f}")
        lines.append("")
        lines.append("Benefits:")
        lines.append(f"  Successful transfers: ${best.successful_transfer_value:,.2f}")
        lines.append(f"  Time saved: ${best.time_saved_value:,.2f}")

    return "\n".join(lines)

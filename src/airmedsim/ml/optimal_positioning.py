"""
Optimal resource positioning for EMS coordination.

Uses forecasted demand and utilization to determine optimal ambulance positioning
and dynamic resource allocation strategies.
"""

import logging
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import numpy as np

from airmedsim.core.entities import Location
from airmedsim.ml.demand_forecasting import DemandForecast
from airmedsim.ml.utilization_prediction import UtilizationForecast, ResourceType

logger = logging.getLogger(__name__)


class PositioningStrategy(Enum):
    """Strategies for resource positioning."""

    STATIC = "static"  # Fixed positions
    DEMAND_WEIGHTED = "demand_weighted"  # Position based on forecasted demand
    COVERAGE_OPTIMIZED = "coverage_optimized"  # Maximize geographic coverage
    HYBRID = "hybrid"  # Combination of demand and coverage


@dataclass
class ServiceArea:
    """Geographic service area with demand characteristics."""

    area_id: str
    name: str
    center_location: Location
    coverage_radius_miles: float = 50.0

    # Demand characteristics
    forecasted_demand: float = 0.0  # Expected transfers in forecast period
    population: Optional[int] = None
    hospitals_count: int = 0

    # Current resources
    ambulances_assigned: int = 0
    ambulances_available: int = 0


@dataclass
class PositioningRecommendation:
    """Recommendation for resource positioning."""

    resource_type: ResourceType
    target_area: ServiceArea
    recommended_count: int
    current_count: int
    priority: str  # "critical", "high", "medium", "low"
    rationale: str
    expected_improvement: Optional[float] = None  # Expected reduction in response time


@dataclass
class ResourceAllocation:
    """Resource allocation plan across service areas."""

    allocation_time: datetime
    strategy: PositioningStrategy
    service_areas: List[ServiceArea]
    recommendations: List[PositioningRecommendation]
    total_resources: Dict[ResourceType, int] = field(default_factory=dict)

    # Metrics
    expected_coverage: float = 0.0  # % of population covered within target time
    load_balance_score: float = 0.0  # How evenly distributed (0-1, 1=perfect)

    def get_critical_recommendations(self) -> List[PositioningRecommendation]:
        """Get critical priority recommendations."""
        return [r for r in self.recommendations if r.priority == "critical"]

    def get_reallocation_count(self) -> int:
        """Get total number of resources needing reallocation."""
        return sum(
            abs(r.recommended_count - r.current_count) for r in self.recommendations
        )

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "allocation_time": self.allocation_time.isoformat(),
            "strategy": self.strategy.value,
            "service_areas": [
                {
                    "area_id": area.area_id,
                    "name": area.name,
                    "forecasted_demand": area.forecasted_demand,
                    "ambulances_assigned": area.ambulances_assigned,
                }
                for area in self.service_areas
            ],
            "recommendations": [
                {
                    "resource_type": r.resource_type.value,
                    "target_area": r.target_area.area_id,
                    "recommended_count": r.recommended_count,
                    "current_count": r.current_count,
                    "priority": r.priority,
                    "rationale": r.rationale,
                }
                for r in self.recommendations
            ],
            "total_resources": {k.value: v for k, v in self.total_resources.items()},
            "expected_coverage": self.expected_coverage,
            "load_balance_score": self.load_balance_score,
            "critical_recommendations": len(self.get_critical_recommendations()),
            "reallocation_count": self.get_reallocation_count(),
        }


@dataclass
class PositioningConfig:
    """Configuration for resource positioning."""

    strategy: PositioningStrategy = PositioningStrategy.HYBRID
    target_response_time_minutes: float = 30.0
    target_coverage_percent: float = 90.0

    # Load balancing parameters
    max_utilization_variance: float = 0.15  # Max difference in utilization

    # Demand weighting parameters
    demand_weight: float = 0.6  # Weight for demand in hybrid strategy
    coverage_weight: float = 0.4  # Weight for coverage

    # Reallocation constraints
    min_reallocation_threshold: int = 2  # Don't move if difference < threshold
    max_reallocations_per_period: int = 3  # Limit disruption


class OptimalPositioner:
    """Optimizer for resource positioning."""

    def __init__(self, config: PositioningConfig):
        """
        Initialize positioner.

        Args:
            config: Positioning configuration
        """
        self.config = config

    def optimize_allocation(
        self,
        service_areas: List[ServiceArea],
        demand_forecasts: Dict[str, DemandForecast],  # area_id -> forecast
        utilization_forecasts: Dict[
            str, UtilizationForecast
        ],  # noqa: ARG002 area_id -> forecast (reserved for future use)
        total_ambulances: int,
        allocation_time: Optional[datetime] = None,
    ) -> ResourceAllocation:
        """
        Determine optimal resource allocation.

        Args:
            service_areas: List of service areas
            demand_forecasts: Forecasted demand by area
            utilization_forecasts: Forecasted utilization by area
            total_ambulances: Total ambulances available
            allocation_time: Time of allocation (default: now)

        Returns:
            ResourceAllocation with recommendations
        """
        if allocation_time is None:
            allocation_time = datetime.now()

        logger.info(
            f"Optimizing allocation of {total_ambulances} ambulances "
            f"across {len(service_areas)} areas using {self.config.strategy.value}"
        )

        # Update demand forecasts in service areas
        for area in service_areas:
            if area.area_id in demand_forecasts:
                forecast = demand_forecasts[area.area_id]
                area.forecasted_demand = forecast.get_total_forecast()

        # Optimize based on strategy
        if self.config.strategy == PositioningStrategy.DEMAND_WEIGHTED:
            allocation = self._optimize_demand_weighted(
                service_areas, total_ambulances, allocation_time
            )
        elif self.config.strategy == PositioningStrategy.COVERAGE_OPTIMIZED:
            allocation = self._optimize_coverage(
                service_areas, total_ambulances, allocation_time
            )
        elif self.config.strategy == PositioningStrategy.HYBRID:
            allocation = self._optimize_hybrid(
                service_areas, total_ambulances, allocation_time
            )
        else:  # STATIC
            allocation = self._maintain_static(
                service_areas, total_ambulances, allocation_time
            )

        # Calculate metrics
        allocation.load_balance_score = self._calculate_load_balance(service_areas)
        allocation.expected_coverage = self._estimate_coverage(service_areas)

        logger.info(
            f"Generated {len(allocation.recommendations)} recommendations "
            f"({len(allocation.get_critical_recommendations())} critical)"
        )

        return allocation

    def _optimize_demand_weighted(
        self,
        service_areas: List[ServiceArea],
        total_ambulances: int,
        allocation_time: datetime,
    ) -> ResourceAllocation:
        """
        Allocate resources proportional to forecasted demand.

        Args:
            service_areas: Service areas
            total_ambulances: Total ambulances
            allocation_time: Allocation time

        Returns:
            ResourceAllocation
        """
        # Calculate total demand
        total_demand = sum(area.forecasted_demand for area in service_areas)

        if total_demand == 0:
            # Equal distribution if no demand forecast
            per_area = total_ambulances // len(service_areas)
            allocations = [per_area] * len(service_areas)
        else:
            # Proportional allocation
            allocations = []
            for area in service_areas:
                proportion = area.forecasted_demand / total_demand
                allocated = int(np.round(proportion * total_ambulances))
                allocations.append(max(1, allocated))  # Minimum 1 per area

        # Adjust to match total
        diff = total_ambulances - sum(allocations)
        if diff > 0:
            # Add extras to highest demand areas
            demand_sorted = sorted(
                range(len(service_areas)),
                key=lambda i: service_areas[i].forecasted_demand,
                reverse=True,
            )
            for i in range(diff):
                allocations[demand_sorted[i % len(demand_sorted)]] += 1
        elif diff < 0:
            # Remove from lowest demand areas
            demand_sorted = sorted(
                range(len(service_areas)),
                key=lambda i: service_areas[i].forecasted_demand,
            )
            for i in range(abs(diff)):
                idx = demand_sorted[i % len(demand_sorted)]
                if allocations[idx] > 1:
                    allocations[idx] -= 1

        # Generate recommendations
        recommendations = []
        for area, recommended in zip(service_areas, allocations):
            current = area.ambulances_assigned
            if abs(recommended - current) >= self.config.min_reallocation_threshold:
                # Determine priority based on demand and current deficit
                if area.forecasted_demand > 0:
                    utilization = current / (
                        area.forecasted_demand / 3.0
                    )  # Rough estimate
                    if utilization < 0.5:
                        priority = "critical"
                    elif utilization < 0.8:
                        priority = "high"
                    else:
                        priority = "medium"
                else:
                    priority = "low"

                rationale = (
                    f"Forecasted demand: {area.forecasted_demand:.1f} transfers, "
                    f"recommended {recommended} ambulances (currently {current})"
                )

                recommendations.append(
                    PositioningRecommendation(
                        resource_type=ResourceType.AMBULANCE_GROUND,
                        target_area=area,
                        recommended_count=recommended,
                        current_count=current,
                        priority=priority,
                        rationale=rationale,
                    )
                )

        return ResourceAllocation(
            allocation_time=allocation_time,
            strategy=PositioningStrategy.DEMAND_WEIGHTED,
            service_areas=service_areas,
            recommendations=recommendations,
            total_resources={ResourceType.AMBULANCE_GROUND: total_ambulances},
        )

    def _optimize_coverage(
        self,
        service_areas: List[ServiceArea],
        total_ambulances: int,
        allocation_time: datetime,
    ) -> ResourceAllocation:
        """
        Allocate resources to maximize geographic coverage.

        Args:
            service_areas: Service areas
            total_ambulances: Total ambulances
            allocation_time: Allocation time

        Returns:
            ResourceAllocation
        """
        # Simple coverage optimization: weight by area and population
        weights = []
        for area in service_areas:
            # Weight by population if available, otherwise by hospital count
            weight = (
                area.population if area.population else area.hospitals_count * 50000
            )
            weights.append(weight)

        total_weight = sum(weights)

        if total_weight == 0:
            # Equal distribution
            allocations = [total_ambulances // len(service_areas)] * len(service_areas)
        else:
            allocations = []
            for weight in weights:
                proportion = weight / total_weight
                allocated = int(np.round(proportion * total_ambulances))
                allocations.append(max(1, allocated))

        # Adjust to match total (similar to demand-weighted)
        diff = total_ambulances - sum(allocations)
        if diff != 0:
            sorted_idx = sorted(
                range(len(weights)), key=lambda i: weights[i], reverse=True
            )
            for i in range(abs(diff)):
                if diff > 0:
                    allocations[sorted_idx[i % len(sorted_idx)]] += 1
                else:
                    idx = sorted_idx[-(i % len(sorted_idx)) - 1]
                    if allocations[idx] > 1:
                        allocations[idx] -= 1

        # Generate recommendations
        recommendations = []
        for area, recommended in zip(service_areas, allocations):
            current = area.ambulances_assigned
            if abs(recommended - current) >= self.config.min_reallocation_threshold:
                rationale = (
                    f"Coverage optimization for population {area.population or 'N/A'}"
                )
                recommendations.append(
                    PositioningRecommendation(
                        resource_type=ResourceType.AMBULANCE_GROUND,
                        target_area=area,
                        recommended_count=recommended,
                        current_count=current,
                        priority="medium",
                        rationale=rationale,
                    )
                )

        return ResourceAllocation(
            allocation_time=allocation_time,
            strategy=PositioningStrategy.COVERAGE_OPTIMIZED,
            service_areas=service_areas,
            recommendations=recommendations,
            total_resources={ResourceType.AMBULANCE_GROUND: total_ambulances},
        )

    def _optimize_hybrid(
        self,
        service_areas: List[ServiceArea],
        total_ambulances: int,
        allocation_time: datetime,
    ) -> ResourceAllocation:
        """
        Hybrid allocation combining demand and coverage.

        Args:
            service_areas: Service areas
            total_ambulances: Total ambulances
            allocation_time: Allocation time

        Returns:
            ResourceAllocation
        """
        # Get both allocations
        demand_alloc = self._optimize_demand_weighted(
            service_areas, total_ambulances, allocation_time
        )
        coverage_alloc = self._optimize_coverage(
            service_areas, total_ambulances, allocation_time
        )

        # Blend the two strategies
        demand_weight = self.config.demand_weight
        coverage_weight = self.config.coverage_weight

        allocations = []
        for i in range(len(service_areas)):
            # Get recommended counts from each strategy
            demand_rec = total_ambulances // len(service_areas)  # Default
            coverage_rec = total_ambulances // len(service_areas)

            # Find recommendations for this area
            for rec in demand_alloc.recommendations:
                if rec.target_area.area_id == service_areas[i].area_id:
                    demand_rec = rec.recommended_count
                    break

            for rec in coverage_alloc.recommendations:
                if rec.target_area.area_id == service_areas[i].area_id:
                    coverage_rec = rec.recommended_count
                    break

            # Weighted average
            blended = int(
                np.round(demand_weight * demand_rec + coverage_weight * coverage_rec)
            )
            allocations.append(max(1, blended))

        # Adjust to match total
        diff = total_ambulances - sum(allocations)
        if diff != 0:
            # Adjust highest demand areas first
            sorted_idx = sorted(
                range(len(service_areas)),
                key=lambda i: service_areas[i].forecasted_demand,
                reverse=True,
            )
            for i in range(abs(diff)):
                if diff > 0:
                    allocations[sorted_idx[i % len(sorted_idx)]] += 1
                else:
                    idx = sorted_idx[i % len(sorted_idx)]
                    if allocations[idx] > 1:
                        allocations[idx] -= 1

        # Generate recommendations
        recommendations = []
        for area, recommended in zip(service_areas, allocations):
            current = area.ambulances_assigned
            if abs(recommended - current) >= self.config.min_reallocation_threshold:
                # Determine priority
                demand_ratio = (
                    area.forecasted_demand / max(current, 1) if current > 0 else 999
                )
                if demand_ratio > 5:
                    priority = "critical"
                elif demand_ratio > 3:
                    priority = "high"
                else:
                    priority = "medium"

                rationale = (
                    f"Hybrid optimization: demand={area.forecasted_demand:.1f}, "
                    f"population={area.population or 'N/A'}"
                )

                recommendations.append(
                    PositioningRecommendation(
                        resource_type=ResourceType.AMBULANCE_GROUND,
                        target_area=area,
                        recommended_count=recommended,
                        current_count=current,
                        priority=priority,
                        rationale=rationale,
                    )
                )

        return ResourceAllocation(
            allocation_time=allocation_time,
            strategy=PositioningStrategy.HYBRID,
            service_areas=service_areas,
            recommendations=recommendations,
            total_resources={ResourceType.AMBULANCE_GROUND: total_ambulances},
        )

    def _maintain_static(
        self,
        service_areas: List[ServiceArea],
        total_ambulances: int,
        allocation_time: datetime,
    ) -> ResourceAllocation:
        """Maintain current static allocation."""
        return ResourceAllocation(
            allocation_time=allocation_time,
            strategy=PositioningStrategy.STATIC,
            service_areas=service_areas,
            recommendations=[],  # No changes
            total_resources={ResourceType.AMBULANCE_GROUND: total_ambulances},
        )

    def _calculate_load_balance(self, service_areas: List[ServiceArea]) -> float:
        """
        Calculate load balance score.

        Args:
            service_areas: Service areas

        Returns:
            Score from 0 (unbalanced) to 1 (perfectly balanced)
        """
        if len(service_areas) == 0:
            return 1.0

        # Calculate utilization for each area
        utilizations = []
        for area in service_areas:
            if area.ambulances_assigned > 0 and area.forecasted_demand > 0:
                util = area.forecasted_demand / (area.ambulances_assigned * 3.0)
                utilizations.append(util)

        if len(utilizations) == 0:
            return 1.0

        # Calculate variance
        variance = float(np.var(utilizations))

        # Convert to score (lower variance = higher score)
        # Max variance ~0.2 for reasonable systems
        score = max(0.0, 1.0 - variance / 0.2)

        return score

    def _estimate_coverage(self, service_areas: List[ServiceArea]) -> float:
        """
        Estimate population coverage.

        Args:
            service_areas: Service areas

        Returns:
            Estimated coverage percentage (0-1)
        """
        total_pop = sum(area.population for area in service_areas if area.population)
        covered_pop = 0.0

        for area in service_areas:
            if area.population and area.ambulances_assigned > 0:
                # Simple model: each ambulance covers proportional population
                coverage_ratio = min(
                    1.0, area.ambulances_assigned / max(1, area.forecasted_demand / 3.0)
                )
                covered_pop += area.population * coverage_ratio

        if total_pop == 0:
            return 0.9  # Assume good coverage if no population data

        return covered_pop / total_pop

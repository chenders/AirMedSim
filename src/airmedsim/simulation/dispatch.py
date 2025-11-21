"""
Dispatch algorithms for patient transfer coordination.

This module implements various strategies for assigning ambulances to transfer
requests and selecting destination hospitals.
"""

from typing import List, Optional, Protocol
from enum import Enum
import logging

from airmedsim.core.entities import (
    Hospital,
    Ambulance,
    TransferRequest,
    Patient,
    Location,
)
from airmedsim.utils.routing import RoutingService, RouteInfo

logger = logging.getLogger(__name__)


class DispatchStrategy(Enum):
    """Available dispatch strategies."""

    CLOSEST_AVAILABLE = "closest_available"
    PRIORITY_WEIGHTED = "priority_weighted"
    LOAD_BALANCING = "load_balancing"


class DispatchAlgorithm(Protocol):
    """Protocol for dispatch algorithms."""

    def select_ambulance(
        self,
        request: TransferRequest,
        available_ambulances: List[Ambulance],
        origin: Location,
        routing: RoutingService,
    ) -> Optional[Ambulance]:
        """Select best ambulance for this transfer request."""
        ...

    def select_destination(
        self,
        request: TransferRequest,
        available_hospitals: List[Hospital],
        origin: Location,
        routing: RoutingService,
    ) -> Optional[Hospital]:
        """Select best destination hospital for this patient."""
        ...


class ClosestAvailableDispatch:
    """
    Closest-available dispatch algorithm (baseline).

    Selects:
    - Ambulance: Closest to origin hospital
    - Hospital: Closest with available capacity and appropriate capabilities
    """

    def select_ambulance(
        self,
        request: TransferRequest,
        available_ambulances: List[Ambulance],
        origin: Location,
        routing: RoutingService,
    ) -> Optional[Ambulance]:
        """
        Select closest available ambulance.

        Args:
            request: Transfer request to fulfill
            available_ambulances: List of available ambulances
            origin: Origin location (where patient is)
            routing: Routing service for distance calculations

        Returns:
            Selected ambulance, or None if none available
        """
        if not available_ambulances:
            return None

        # Calculate distance from each ambulance to origin
        best_ambulance = None
        best_distance = float("inf")

        for ambulance in available_ambulances:
            route = routing.get_route(
                ambulance.current_location, origin, speed_mph=ambulance.speed_mph
            )

            if route.distance_km < best_distance:
                best_distance = route.distance_km
                best_ambulance = ambulance

        if best_ambulance:
            logger.debug(
                f"Selected ambulance {best_ambulance.id} "
                f"(distance: {best_distance:.1f} km)"
            )

        return best_ambulance

    def select_destination(
        self,
        request: TransferRequest,
        available_hospitals: List[Hospital],
        origin: Location,
        routing: RoutingService,
    ) -> Optional[Hospital]:
        """
        Select closest hospital with capacity and appropriate capabilities.

        Args:
            request: Transfer request with patient information
            available_hospitals: List of hospitals to consider
            origin: Origin location
            routing: Routing service

        Returns:
            Selected hospital, or None if none suitable
        """
        if not available_hospitals:
            return None

        patient = request.patient

        # Filter hospitals by capacity and capabilities
        suitable_hospitals = [
            h
            for h in available_hospitals
            if h.has_capacity() and self._is_suitable_for_patient(h, patient)
        ]

        if not suitable_hospitals:
            logger.warning(
                f"No suitable hospitals found for patient {patient.id} "
                f"(priority: {patient.priority.name}, condition: {patient.condition})"
            )
            return None

        # Select closest suitable hospital
        best_hospital = None
        best_distance = float("inf")

        for hospital in suitable_hospitals:
            route = routing.get_route(origin, hospital.location)

            if route.distance_km < best_distance:
                best_distance = route.distance_km
                best_hospital = hospital

        if best_hospital:
            logger.debug(
                f"Selected hospital {best_hospital.name} "
                f"(distance: {best_distance:.1f} km, "
                f"beds available: {best_hospital.available_beds})"
            )

        return best_hospital

    def _is_suitable_for_patient(self, hospital: Hospital, patient: Patient) -> bool:
        """
        Check if hospital is suitable for patient's condition.

        For Phase 2, simple rules:
        - Critical patients need trauma centers (Level 1-3) or large facilities
        - All hospitals can handle urgent/stable patients

        Args:
            hospital: Hospital to evaluate
            patient: Patient requiring transfer

        Returns:
            True if hospital is suitable
        """
        from airmedsim.core.entities import Priority

        # Critical patients
        if patient.priority == Priority.CRITICAL:
            # Prefer trauma centers
            if hospital.trauma_level and hospital.trauma_level <= 3:
                return True
            # Or large acute care facilities
            if hospital.total_beds >= 50 and hospital.type == "Acute Care Hospitals":
                return True
            # Critical access hospitals as last resort
            return hospital.has_emergency

        # Urgent and stable patients can go anywhere with emergency services
        return hospital.has_emergency if hasattr(hospital, "has_emergency") else True


class PriorityWeightedDispatch(ClosestAvailableDispatch):
    """
    Priority-weighted dispatch algorithm.

    Considers both distance AND patient priority when selecting resources.
    Higher priority patients get preference for closer ambulances/hospitals.
    """

    def select_ambulance(
        self,
        request: TransferRequest,
        available_ambulances: List[Ambulance],
        origin: Location,
        routing: RoutingService,
    ) -> Optional[Ambulance]:
        """
        Select ambulance weighted by distance and patient priority.

        Critical patients get the absolute closest ambulance.
        Lower priority patients may get slightly farther ambulances
        to save closer ones for potential critical cases.
        """
        if not available_ambulances:
            return None

        from airmedsim.core.entities import Priority

        # For critical patients, use closest-available
        if request.patient.priority == Priority.CRITICAL:
            return super().select_ambulance(
                request, available_ambulances, origin, routing
            )

        # For non-critical, add some randomness/flexibility
        # (Phase 3 enhancement: implement proper priority queue)
        return super().select_ambulance(request, available_ambulances, origin, routing)


class LoadBalancingDispatch(ClosestAvailableDispatch):
    """
    Load-balancing dispatch algorithm.

    Distributes patients across multiple hospitals to avoid overloading
    any single facility (inspired by Arizona Surge Line).
    """

    def select_destination(
        self,
        request: TransferRequest,
        available_hospitals: List[Hospital],
        origin: Location,
        routing: RoutingService,
    ) -> Optional[Hospital]:
        """
        Select hospital balancing distance and current load.

        Prefers hospitals with more available capacity, but doesn't
        send patients excessively far just for load balancing.
        """
        if not available_hospitals:
            return None

        patient = request.patient

        # Filter suitable hospitals
        suitable_hospitals = [
            h
            for h in available_hospitals
            if h.has_capacity() and self._is_suitable_for_patient(h, patient)
        ]

        if not suitable_hospitals:
            return None

        # Score each hospital by distance and capacity
        best_hospital = None
        best_score = float("inf")

        for hospital in suitable_hospitals:
            route = routing.get_route(origin, hospital.location)
            distance_km = route.distance_km

            # Calculate occupancy rate
            occupancy = hospital.occupancy_rate() / 100.0  # 0-1 scale

            # Score: weighted combination of distance and occupancy
            # Lower score is better
            distance_weight = 0.7
            occupancy_weight = 0.3

            score = (
                distance_weight * distance_km + occupancy_weight * occupancy * 500
            )  # Normalize occupancy impact

            if score < best_score:
                best_score = score
                best_hospital = hospital

        if best_hospital:
            logger.debug(
                f"Selected hospital {best_hospital.name} "
                f"(score: {best_score:.1f}, "
                f"occupancy: {best_hospital.occupancy_rate():.1f}%)"
            )

        return best_hospital


def get_dispatch_algorithm(strategy: DispatchStrategy) -> DispatchAlgorithm:
    """
    Factory function to get dispatch algorithm by strategy.

    Args:
        strategy: Dispatch strategy enum

    Returns:
        Instance of appropriate dispatch algorithm
    """
    algorithms = {
        DispatchStrategy.CLOSEST_AVAILABLE: ClosestAvailableDispatch(),
        DispatchStrategy.PRIORITY_WEIGHTED: PriorityWeightedDispatch(),
        DispatchStrategy.LOAD_BALANCING: LoadBalancingDispatch(),
    }

    return algorithms.get(strategy, ClosestAvailableDispatch())

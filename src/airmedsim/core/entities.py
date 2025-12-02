"""
Core entity definitions for the simulation.

This module defines the fundamental entities in the patient transfer system:
patients, hospitals, ambulances, and transfer requests.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import TYPE_CHECKING, Optional
import uuid

if TYPE_CHECKING:
    import numpy as np


class Priority(Enum):
    """Patient transfer priority levels."""

    CRITICAL = 1  # Life-threatening, needs immediate transfer
    URGENT = 2  # Serious condition, transfer within hours
    STABLE = 3  # Non-emergency, can wait


class TransportMode(Enum):
    """Types of transport vehicles."""

    GROUND_BLS = "ground_bls"  # Basic Life Support
    GROUND_ALS = "ground_als"  # Advanced Life Support
    GROUND_CCT = "ground_cct"  # Critical Care Transport
    AIR = "air"  # Helicopter (rotor-wing)
    AIR_FIXED_WING = "air_fixed_wing"  # Fixed-wing aircraft (e.g., King Air)

    def is_air_transport(self) -> bool:
        """Check if this transport mode is an aircraft (helicopter or fixed-wing)."""
        return self in (TransportMode.AIR, TransportMode.AIR_FIXED_WING)


class TransferState(Enum):
    """States a transfer request can be in."""

    REQUESTED = "requested"
    DISPATCHED = "dispatched"
    ARRIVED_AT_ORIGIN = "arrived_at_origin"
    IN_TRANSIT = "in_transit"
    DELIVERED = "delivered"
    COMPLETED = "completed"


@dataclass
class Location:
    """Geographic location with coordinates."""

    latitude: float
    longitude: float
    name: Optional[str] = None
    id: Optional[str] = None  # Optional ID for cache lookups (e.g., hospital ID)

    def __post_init__(self):
        """Validate coordinates."""
        if not -90 <= self.latitude <= 90:
            raise ValueError(f"Invalid latitude: {self.latitude}")
        if not -180 <= self.longitude <= 180:
            raise ValueError(f"Invalid longitude: {self.longitude}")


@dataclass
class Patient:
    """Patient requiring inter-hospital transfer."""

    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    priority: Priority = Priority.STABLE
    condition: str = "general"  # e.g., "sepsis", "trauma", "stroke", "STEMI"
    arrival_time: Optional[float] = None  # Simulation time when request arrives
    age: Optional[int] = None

    def __repr__(self) -> str:
        return f"Patient(id={self.id[:8]}..., priority={self.priority.name}, condition={self.condition})"


@dataclass
class Hospital:
    """Hospital facility with capacity and capabilities."""

    id: str
    name: str
    location: Location
    total_beds: int
    available_beds: int
    trauma_level: Optional[int] = None  # 1 (highest) to 4, or None
    specialties: list[str] = field(
        default_factory=list
    )  # e.g., ["cardiac", "neuro", "burn"]

    def __post_init__(self):
        """Validate bed counts."""
        if self.total_beds < 0 or self.available_beds < 0:
            raise ValueError("Bed counts cannot be negative")
        if self.available_beds > self.total_beds:
            raise ValueError(
                f"Available beds ({self.available_beds}) exceeds total beds ({self.total_beds})"
            )

    def has_capacity(self) -> bool:
        """Check if hospital has available beds."""
        return self.available_beds > 0

    def admit_patient(self) -> bool:
        """
        Admit a patient, reducing available beds.

        Returns:
            True if admission successful, False if no capacity.
        """
        if self.has_capacity():
            self.available_beds -= 1
            return True
        return False

    def discharge_patient(self) -> bool:
        """
        Discharge a patient, increasing available beds.

        Returns:
            True if discharge successful, False if already at capacity.
        """
        if self.available_beds < self.total_beds:
            self.available_beds += 1
            return True
        return False

    def occupancy_rate(self) -> float:
        """Calculate current occupancy as percentage."""
        return ((self.total_beds - self.available_beds) / self.total_beds) * 100

    def __repr__(self) -> str:
        return f"Hospital(id={self.id}, name={self.name}, beds={self.available_beds}/{self.total_beds})"


class ServiceType(Enum):
    """Service type for ambulances."""

    DEDICATED = "dedicated"  # Dedicated interfacility transport
    DUAL_USE = "dual_use"  # Also handles 911 calls (limited availability)


class ShiftPattern(Enum):
    """Crew shift patterns for EMS workforce scheduling."""

    SHIFT_24 = "24_hour"  # 24-hour shifts (e.g., 24 on / 48 off) - common in rural/fire
    SHIFT_12 = "12_hour"  # 12-hour shifts (day/night) - common in urban high-volume
    SHIFT_48_96 = "48_96"  # 48 hours on / 96 hours off - popular in fire-based EMS
    CONTINUOUS = "continuous"  # 24/7 coverage assumed (no shift modeling)


@dataclass
class CrewSchedule:
    """
    Crew scheduling parameters for workforce modeling.

    Models real-world EMS staffing constraints:
    - Shift patterns (24-hour, 12-hour, etc.)
    - Crew requirements per unit
    - Staffing levels accounting for sick days, training, vacation
    """

    shift_pattern: ShiftPattern = ShiftPattern.CONTINUOUS
    shift_start_hour: int = 8  # Hour of day shift starts (0-23)
    crews_assigned: int = 3  # Number of crews assigned to this unit (for rotation)
    min_crew_size: int = 2  # Minimum crew required to operate (driver + medic)
    staffing_factor: float = 0.90  # Account for sick days, training, vacation (0.0-1.0)
    shift_change_minutes: int = 30  # Duration of shift change (reduced availability)

    def is_crew_available(
        self, simulation_time_minutes: float, rng: "np.random.Generator"  # type: ignore[name-defined]
    ) -> bool:
        """
        Check if crew is available at the given simulation time.

        Args:
            simulation_time_minutes: Current simulation time in minutes
            rng: Random number generator for probabilistic checks

        Returns:
            True if crew is available, False otherwise
        """
        # Continuous coverage means always available
        if self.shift_pattern == ShiftPattern.CONTINUOUS:
            return True

        # Apply staffing factor (sick days, training, etc.)
        if float(rng.random()) > self.staffing_factor:
            return False  # Crew unavailable due to staffing shortage

        # Check if we're in shift change period
        current_hour = (simulation_time_minutes / 60) % 24
        shift_change_start = self.shift_start_hour
        shift_change_end_minutes = self.shift_change_minutes

        # During shift change, there's reduced availability
        minutes_into_hour = simulation_time_minutes % 60
        if int(current_hour) == shift_change_start:
            if minutes_into_hour < shift_change_end_minutes:
                # 50% chance of availability during shift change
                return bool(float(rng.random()) < 0.5)

        return True


@dataclass
class Ambulance:
    """Transport vehicle for patient transfers."""

    id: str
    transport_mode: TransportMode
    base_location: Location
    current_location: Location = field(init=False)
    speed_mph: float = 50.0  # Average speed
    max_range_miles: Optional[float] = None  # For air ambulances
    available: bool = True
    # Dual-use ambulance modeling
    service_type: ServiceType = ServiceType.DEDICATED
    availability_factor: float = 1.0  # 0.0-1.0, for dual-use ambulances
    operator: Optional[str] = None  # Service operator name
    # Crew scheduling
    crew_schedule: Optional[CrewSchedule] = None  # Workforce scheduling parameters

    def __post_init__(self):
        """Initialize current location to base."""
        self.current_location = self.base_location

    def __repr__(self) -> str:
        return f"Ambulance(id={self.id}, mode={self.transport_mode.value}, available={self.available})"


@dataclass
class TransferRequest:
    """A request to transfer a patient between hospitals."""

    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    patient: Patient = field(default_factory=Patient)
    origin_hospital: Optional[Hospital] = None
    destination_hospital: Optional[Hospital] = None
    requested_time: Optional[float] = None  # Simulation time
    state: TransferState = TransferState.REQUESTED
    assigned_ambulance: Optional[Ambulance] = None

    # Timestamps for state transitions (simulation time)
    dispatch_time: Optional[float] = None
    arrival_at_origin_time: Optional[float] = None
    departure_from_origin_time: Optional[float] = None
    arrival_at_destination_time: Optional[float] = None
    completion_time: Optional[float] = None

    def update_state(self, new_state: TransferState, timestamp: float):
        """
        Update transfer state and record timestamp.

        Args:
            new_state: New state to transition to
            timestamp: Simulation time of state change
        """
        self.state = new_state

        if new_state == TransferState.DISPATCHED:
            self.dispatch_time = timestamp
        elif new_state == TransferState.ARRIVED_AT_ORIGIN:
            self.arrival_at_origin_time = timestamp
        elif new_state == TransferState.IN_TRANSIT:
            self.departure_from_origin_time = timestamp
        elif new_state == TransferState.DELIVERED:
            self.arrival_at_destination_time = timestamp
        elif new_state == TransferState.COMPLETED:
            self.completion_time = timestamp

    def get_wait_time(self) -> Optional[float]:
        """Calculate time from request to dispatch."""
        if self.requested_time is not None and self.dispatch_time is not None:
            return self.dispatch_time - self.requested_time
        return None

    def get_response_time(self) -> Optional[float]:
        """Calculate time from dispatch to arrival at origin."""
        if self.dispatch_time is not None and self.arrival_at_origin_time is not None:
            return self.arrival_at_origin_time - self.dispatch_time
        return None

    def get_transport_time(self) -> Optional[float]:
        """Calculate time from origin departure to destination arrival."""
        if (
            self.departure_from_origin_time is not None
            and self.arrival_at_destination_time is not None
        ):
            return self.arrival_at_destination_time - self.departure_from_origin_time
        return None

    def get_total_time(self) -> Optional[float]:
        """Calculate total time from request to completion."""
        if self.requested_time is not None and self.completion_time is not None:
            return self.completion_time - self.requested_time
        return None

    def __repr__(self) -> str:
        return f"TransferRequest(id={self.id[:8]}..., patient={self.patient.id[:8]}..., state={self.state.name})"

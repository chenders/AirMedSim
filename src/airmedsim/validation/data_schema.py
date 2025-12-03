"""
Data schema for historical EMS transfer data.

Defines standard format for importing and validating against real-world data.
Based on NEMSIS standards and common EMS reporting requirements.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List
from enum import Enum


class PatientAcuity(Enum):
    """Patient acuity levels (aligned with simulation Priority)."""

    CRITICAL = "critical"
    URGENT = "urgent"
    STABLE = "stable"
    UNKNOWN = "unknown"


class TransferOutcome(Enum):
    """Outcome of transfer attempt."""

    COMPLETED = "completed"
    REFUSED = "refused"  # No destination found
    CANCELLED = "cancelled"  # Cancelled before dispatch
    DIVERTED = "diverted"  # Sent to different hospital


@dataclass
class HistoricalTransfer:
    """
    Single historical transfer record.

    Represents a real patient transfer with timestamps and outcomes.
    Follows NEMSIS standard event times where possible.
    """

    # Identifiers
    incident_id: str
    patient_id: Optional[str] = None  # May be anonymized
    ambulance_id: Optional[str] = None

    # Timestamps (all datetime objects)
    call_received_time: Optional[datetime] = None  # When transfer request received
    dispatch_time: Optional[datetime] = None  # When ambulance dispatched
    enroute_time: Optional[datetime] = None  # When ambulance departed base
    arrived_at_scene_time: Optional[datetime] = None  # Arrived at origin hospital
    departed_scene_time: Optional[datetime] = None  # Left origin with patient
    arrived_at_destination_time: Optional[datetime] = None  # Arrived at destination
    transfer_complete_time: Optional[datetime] = None  # Patient handed off
    available_time: Optional[datetime] = None  # Ambulance back in service

    # Locations
    origin_facility_id: Optional[str] = None
    origin_facility_name: Optional[str] = None
    origin_lat: Optional[float] = None
    origin_lon: Optional[float] = None

    destination_facility_id: Optional[str] = None
    destination_facility_name: Optional[str] = None
    destination_lat: Optional[float] = None
    destination_lon: Optional[float] = None

    # Patient information
    patient_acuity: PatientAcuity = PatientAcuity.UNKNOWN
    patient_chief_complaint: Optional[str] = None
    patient_age_category: Optional[str] = None  # e.g., "adult", "pediatric"

    # Transfer details
    transport_mode: Optional[str] = None  # "ground", "air", etc.
    outcome: TransferOutcome = TransferOutcome.COMPLETED
    refusal_reason: Optional[str] = None

    # Distance and route
    distance_miles: Optional[float] = None
    route_description: Optional[str] = None

    # Metadata
    source_system: Optional[str] = None  # e.g., "NEMSIS", "CAD system"
    import_date: Optional[datetime] = None

    def calculate_wait_time_minutes(self) -> Optional[float]:
        """
        Calculate wait time (call to dispatch).

        Returns:
            Wait time in minutes, or None if timestamps missing
        """
        if self.call_received_time and self.dispatch_time:
            delta = self.dispatch_time - self.call_received_time
            return delta.total_seconds() / 60.0
        return None

    def calculate_response_time_minutes(self) -> Optional[float]:
        """
        Calculate response time (dispatch to arrival at scene).

        Returns:
            Response time in minutes, or None if timestamps missing
        """
        if self.dispatch_time and self.arrived_at_scene_time:
            delta = self.arrived_at_scene_time - self.dispatch_time
            return delta.total_seconds() / 60.0
        return None

    def calculate_transport_time_minutes(self) -> Optional[float]:
        """
        Calculate transport time (departed scene to arrived at destination).

        Returns:
            Transport time in minutes, or None if timestamps missing
        """
        if self.departed_scene_time and self.arrived_at_destination_time:
            delta = self.arrived_at_destination_time - self.departed_scene_time
            return delta.total_seconds() / 60.0
        return None

    def calculate_total_time_minutes(self) -> Optional[float]:
        """
        Calculate total time (call received to transfer complete).

        Returns:
            Total time in minutes, or None if timestamps missing
        """
        if self.call_received_time and self.transfer_complete_time:
            delta = self.transfer_complete_time - self.call_received_time
            return delta.total_seconds() / 60.0
        return None

    def calculate_scene_time_minutes(self) -> Optional[float]:
        """
        Calculate scene time (arrived at scene to departed scene).

        Returns:
            Scene time in minutes, or None if timestamps missing
        """
        if self.arrived_at_scene_time and self.departed_scene_time:
            delta = self.departed_scene_time - self.arrived_at_scene_time
            return delta.total_seconds() / 60.0
        return None

    def is_valid(self) -> bool:
        """
        Check if transfer has minimum required data for validation.

        Returns:
            True if has sufficient data for analysis
        """
        # Must have incident ID and outcome
        if not self.incident_id or not self.outcome:
            return False

        # For completed transfers, must have key timestamps
        if self.outcome == TransferOutcome.COMPLETED:
            return bool(
                self.call_received_time
                and self.dispatch_time
                and self.arrived_at_destination_time
            )

        return True

    def to_dict(self) -> dict:
        """Convert to dictionary for storage/export."""
        return {
            "incident_id": self.incident_id,
            "patient_id": self.patient_id,
            "ambulance_id": self.ambulance_id,
            "call_received_time": (
                self.call_received_time.isoformat() if self.call_received_time else None
            ),
            "dispatch_time": (
                self.dispatch_time.isoformat() if self.dispatch_time else None
            ),
            "arrived_at_destination_time": (
                self.arrived_at_destination_time.isoformat()
                if self.arrived_at_destination_time
                else None
            ),
            "origin_facility_id": self.origin_facility_id,
            "destination_facility_id": self.destination_facility_id,
            "patient_acuity": self.patient_acuity.value,
            "outcome": self.outcome.value,
            "wait_time_minutes": self.calculate_wait_time_minutes(),
            "transport_time_minutes": self.calculate_transport_time_minutes(),
            "total_time_minutes": self.calculate_total_time_minutes(),
        }


@dataclass
class HistoricalDataset:
    """
    Collection of historical transfers for validation.

    Represents a dataset from a specific time period and region.
    """

    name: str
    description: str
    start_date: datetime
    end_date: datetime
    region: str  # e.g., "Montana", "Rural Montana"
    transfers: List[HistoricalTransfer] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)

    def add_transfer(self, transfer: HistoricalTransfer):
        """Add a transfer to the dataset."""
        if transfer.is_valid():
            self.transfers.append(transfer)

    def filter_by_outcome(self, outcome: TransferOutcome) -> "HistoricalDataset":
        """Filter transfers by outcome."""
        filtered = HistoricalDataset(
            name=f"{self.name} ({outcome.value})",
            description=f"Filtered for {outcome.value} transfers",
            start_date=self.start_date,
            end_date=self.end_date,
            region=self.region,
            transfers=[t for t in self.transfers if t.outcome == outcome],
            metadata=self.metadata.copy(),
        )
        return filtered

    def filter_by_acuity(self, acuity: PatientAcuity) -> "HistoricalDataset":
        """Filter transfers by patient acuity."""
        filtered = HistoricalDataset(
            name=f"{self.name} ({acuity.value})",
            description=f"Filtered for {acuity.value} patients",
            start_date=self.start_date,
            end_date=self.end_date,
            region=self.region,
            transfers=[t for t in self.transfers if t.patient_acuity == acuity],
            metadata=self.metadata.copy(),
        )
        return filtered

    def get_summary_statistics(self) -> dict:
        """Calculate summary statistics for the dataset."""
        completed = [
            t for t in self.transfers if t.outcome == TransferOutcome.COMPLETED
        ]

        if not completed:
            return {"total_transfers": len(self.transfers), "completed_transfers": 0}

        wait_times_raw = [t.calculate_wait_time_minutes() for t in completed]
        wait_times: list[float] = [w for w in wait_times_raw if w is not None]

        transport_times_raw = [t.calculate_transport_time_minutes() for t in completed]
        transport_times: list[float] = [t for t in transport_times_raw if t is not None]

        import numpy as np

        return {
            "total_transfers": len(self.transfers),
            "completed_transfers": len(completed),
            "completion_rate": (
                len(completed) / len(self.transfers) if self.transfers else 0
            ),
            "avg_wait_time_minutes": np.mean(wait_times) if wait_times else None,
            "median_wait_time_minutes": np.median(wait_times) if wait_times else None,
            "std_wait_time_minutes": np.std(wait_times) if wait_times else None,
            "avg_transport_time_minutes": (
                np.mean(transport_times) if transport_times else None
            ),
            "median_transport_time_minutes": (
                np.median(transport_times) if transport_times else None
            ),
            "std_transport_time_minutes": (
                np.std(transport_times) if transport_times else None
            ),
            "date_range_days": (self.end_date - self.start_date).days,
        }

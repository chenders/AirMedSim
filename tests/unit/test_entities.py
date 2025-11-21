"""
Unit tests for core entities.
"""

import pytest
from airmedsim.core.entities import (
    Location,
    Patient,
    Hospital,
    Ambulance,
    TransferRequest,
    Priority,
    TransportMode,
    TransferState,
)


class TestLocation:
    """Tests for Location entity."""

    def test_valid_location(self):
        """Test creating a valid location."""
        loc = Location(latitude=46.8721, longitude=-113.9940, name="Test")
        assert loc.latitude == 46.8721
        assert loc.longitude == -113.9940
        assert loc.name == "Test"

    def test_invalid_latitude(self):
        """Test that invalid latitude raises ValueError."""
        with pytest.raises(ValueError, match="Invalid latitude"):
            Location(latitude=91.0, longitude=0.0)

        with pytest.raises(ValueError, match="Invalid latitude"):
            Location(latitude=-91.0, longitude=0.0)

    def test_invalid_longitude(self):
        """Test that invalid longitude raises ValueError."""
        with pytest.raises(ValueError, match="Invalid longitude"):
            Location(latitude=0.0, longitude=181.0)

        with pytest.raises(ValueError, match="Invalid longitude"):
            Location(latitude=0.0, longitude=-181.0)


class TestPatient:
    """Tests for Patient entity."""

    def test_patient_creation(self):
        """Test creating a patient."""
        patient = Patient(priority=Priority.CRITICAL, condition="sepsis")
        assert patient.priority == Priority.CRITICAL
        assert patient.condition == "sepsis"
        assert patient.id is not None  # UUID generated

    def test_patient_defaults(self):
        """Test patient with default values."""
        patient = Patient()
        assert patient.priority == Priority.STABLE
        assert patient.condition == "general"


class TestHospital:
    """Tests for Hospital entity."""

    def test_hospital_creation(self):
        """Test creating a hospital."""
        loc = Location(46.8721, -113.9940)
        hospital = Hospital(
            id="H001",
            name="Test Hospital",
            location=loc,
            total_beds=100,
            available_beds=75,
            trauma_level=2,
        )
        assert hospital.id == "H001"
        assert hospital.total_beds == 100
        assert hospital.available_beds == 75
        assert hospital.trauma_level == 2

    def test_has_capacity(self):
        """Test capacity checking."""
        loc = Location(46.8721, -113.9940)
        hospital = Hospital("H001", "Test", loc, 100, 50)
        assert hospital.has_capacity() is True

        hospital.available_beds = 0
        assert hospital.has_capacity() is False

    def test_admit_patient(self):
        """Test admitting a patient."""
        loc = Location(46.8721, -113.9940)
        hospital = Hospital("H001", "Test", loc, 100, 50)

        result = hospital.admit_patient()
        assert result is True
        assert hospital.available_beds == 49

    def test_admit_patient_no_capacity(self):
        """Test admitting when no capacity."""
        loc = Location(46.8721, -113.9940)
        hospital = Hospital("H001", "Test", loc, 100, 0)

        result = hospital.admit_patient()
        assert result is False
        assert hospital.available_beds == 0

    def test_discharge_patient(self):
        """Test discharging a patient."""
        loc = Location(46.8721, -113.9940)
        hospital = Hospital("H001", "Test", loc, 100, 50)

        result = hospital.discharge_patient()
        assert result is True
        assert hospital.available_beds == 51

    def test_occupancy_rate(self):
        """Test occupancy rate calculation."""
        loc = Location(46.8721, -113.9940)
        hospital = Hospital("H001", "Test", loc, 100, 50)

        assert hospital.occupancy_rate() == 50.0

        hospital.available_beds = 25
        assert hospital.occupancy_rate() == 75.0

    def test_invalid_bed_counts(self):
        """Test that invalid bed counts raise errors."""
        loc = Location(46.8721, -113.9940)

        with pytest.raises(ValueError, match="exceeds total beds"):
            Hospital("H001", "Test", loc, 100, 150)

        with pytest.raises(ValueError, match="cannot be negative"):
            Hospital("H001", "Test", loc, -10, 0)


class TestAmbulance:
    """Tests for Ambulance entity."""

    def test_ambulance_creation(self):
        """Test creating an ambulance."""
        loc = Location(46.8721, -113.9940)
        amb = Ambulance(
            id="A001",
            transport_mode=TransportMode.GROUND_ALS,
            base_location=loc,
            speed_mph=55.0,
        )
        assert amb.id == "A001"
        assert amb.transport_mode == TransportMode.GROUND_ALS
        assert amb.speed_mph == 55.0
        assert amb.available is True

    def test_ambulance_current_location_initialized(self):
        """Test that current location is initialized to base."""
        loc = Location(46.8721, -113.9940)
        amb = Ambulance(
            id="A001", transport_mode=TransportMode.GROUND_ALS, base_location=loc
        )
        assert amb.current_location == amb.base_location


class TestTransferRequest:
    """Tests for TransferRequest entity."""

    def test_transfer_creation(self):
        """Test creating a transfer request."""
        patient = Patient(priority=Priority.URGENT)
        transfer = TransferRequest(patient=patient, requested_time=0.0)

        assert transfer.patient == patient
        assert transfer.requested_time == 0.0
        assert transfer.state == TransferState.REQUESTED

    def test_state_transitions(self):
        """Test state transitions and timestamp recording."""
        transfer = TransferRequest(requested_time=0.0)

        transfer.update_state(TransferState.DISPATCHED, 5.0)
        assert transfer.state == TransferState.DISPATCHED
        assert transfer.dispatch_time == 5.0

        transfer.update_state(TransferState.ARRIVED_AT_ORIGIN, 25.0)
        assert transfer.arrival_at_origin_time == 25.0

        transfer.update_state(TransferState.IN_TRANSIT, 40.0)
        assert transfer.departure_from_origin_time == 40.0

        transfer.update_state(TransferState.DELIVERED, 70.0)
        assert transfer.arrival_at_destination_time == 70.0

        transfer.update_state(TransferState.COMPLETED, 80.0)
        assert transfer.completion_time == 80.0

    def test_time_calculations(self):
        """Test time calculation methods."""
        transfer = TransferRequest(requested_time=0.0)
        transfer.update_state(TransferState.DISPATCHED, 5.0)
        transfer.update_state(TransferState.ARRIVED_AT_ORIGIN, 25.0)
        transfer.update_state(TransferState.IN_TRANSIT, 40.0)
        transfer.update_state(TransferState.DELIVERED, 70.0)
        transfer.update_state(TransferState.COMPLETED, 80.0)

        assert transfer.get_wait_time() == 5.0
        assert transfer.get_response_time() == 20.0
        assert transfer.get_transport_time() == 30.0
        assert transfer.get_total_time() == 80.0

    def test_time_calculations_incomplete(self):
        """Test time calculations return None when incomplete."""
        transfer = TransferRequest(requested_time=0.0)

        assert transfer.get_wait_time() is None
        assert transfer.get_total_time() is None

"""
Unit tests for historical data validation module.

Tests data import, schema validation, and statistical tests.
"""

import pytest
import numpy as np
from datetime import datetime, timedelta

from airmedsim.validation.data_schema import (
    HistoricalTransfer,
    HistoricalDataset,
    PatientAcuity,
    TransferOutcome,
)
from airmedsim.validation.data_import import create_sample_dataset
from airmedsim.validation.statistical_tests import (
    compare_distributions_ks,
    compare_means_ttest,
    calculate_mape,
    ValidationResult,
)


class TestHistoricalTransfer:
    """Test HistoricalTransfer data structure."""

    def test_create_transfer_with_required_fields(self):
        """Should create transfer with minimum required fields."""
        transfer = HistoricalTransfer(
            incident_id="INC001",
            call_received_time=datetime(2024, 1, 1, 10, 0),
            dispatch_time=datetime(2024, 1, 1, 10, 5),
            arrived_at_destination_time=datetime(2024, 1, 1, 11, 0),
        )

        assert transfer.incident_id == "INC001"
        assert transfer.outcome == TransferOutcome.COMPLETED

    def test_calculate_wait_time(self):
        """Should calculate wait time correctly."""
        transfer = HistoricalTransfer(
            incident_id="INC001",
            call_received_time=datetime(2024, 1, 1, 10, 0),
            dispatch_time=datetime(2024, 1, 1, 10, 5),
        )

        wait_time = transfer.calculate_wait_time_minutes()
        assert wait_time == 5.0

    def test_calculate_transport_time(self):
        """Should calculate transport time correctly."""
        transfer = HistoricalTransfer(
            incident_id="INC001",
            departed_scene_time=datetime(2024, 1, 1, 10, 30),
            arrived_at_destination_time=datetime(2024, 1, 1, 11, 0),
        )

        transport_time = transfer.calculate_transport_time_minutes()
        assert transport_time == 30.0

    def test_calculate_total_time(self):
        """Should calculate total time correctly."""
        transfer = HistoricalTransfer(
            incident_id="INC001",
            call_received_time=datetime(2024, 1, 1, 10, 0),
            transfer_complete_time=datetime(2024, 1, 1, 11, 30),
        )

        total_time = transfer.calculate_total_time_minutes()
        assert total_time == 90.0

    def test_is_valid_with_complete_data(self):
        """Should validate transfer with complete data."""
        transfer = HistoricalTransfer(
            incident_id="INC001",
            call_received_time=datetime(2024, 1, 1, 10, 0),
            dispatch_time=datetime(2024, 1, 1, 10, 5),
            arrived_at_destination_time=datetime(2024, 1, 1, 11, 0),
            outcome=TransferOutcome.COMPLETED,
        )

        assert transfer.is_valid()

    def test_is_invalid_without_incident_id(self):
        """Should be invalid without incident ID."""
        transfer = HistoricalTransfer(
            incident_id="",
            call_received_time=datetime(2024, 1, 1, 10, 0),
        )

        assert not transfer.is_valid()

    def test_is_invalid_without_timestamps(self):
        """Should be invalid without required timestamps."""
        transfer = HistoricalTransfer(
            incident_id="INC001", outcome=TransferOutcome.COMPLETED
        )

        assert not transfer.is_valid()

    def test_to_dict_conversion(self):
        """Should convert to dictionary."""
        transfer = HistoricalTransfer(
            incident_id="INC001",
            call_received_time=datetime(2024, 1, 1, 10, 0),
            dispatch_time=datetime(2024, 1, 1, 10, 5),
            patient_acuity=PatientAcuity.URGENT,
        )

        data = transfer.to_dict()

        assert data["incident_id"] == "INC001"
        assert data["patient_acuity"] == "urgent"
        assert data["wait_time_minutes"] == 5.0


class TestHistoricalDataset:
    """Test HistoricalDataset functionality."""

    def test_create_dataset(self):
        """Should create empty dataset."""
        dataset = HistoricalDataset(
            name="Test Dataset",
            description="Test",
            start_date=datetime(2024, 1, 1),
            end_date=datetime(2024, 12, 31),
            region="Test",
        )

        assert dataset.name == "Test Dataset"
        assert len(dataset.transfers) == 0

    def test_add_valid_transfer(self):
        """Should add valid transfer to dataset."""
        dataset = HistoricalDataset(
            name="Test",
            description="Test",
            start_date=datetime(2024, 1, 1),
            end_date=datetime(2024, 12, 31),
            region="Test",
        )

        transfer = HistoricalTransfer(
            incident_id="INC001",
            call_received_time=datetime(2024, 1, 1, 10, 0),
            dispatch_time=datetime(2024, 1, 1, 10, 5),
            arrived_at_destination_time=datetime(2024, 1, 1, 11, 0),
        )

        dataset.add_transfer(transfer)
        assert len(dataset.transfers) == 1

    def test_filter_by_outcome(self):
        """Should filter transfers by outcome."""
        dataset = HistoricalDataset(
            name="Test",
            description="Test",
            start_date=datetime(2024, 1, 1),
            end_date=datetime(2024, 12, 31),
            region="Test",
        )

        # Add completed transfer
        dataset.add_transfer(
            HistoricalTransfer(
                incident_id="INC001",
                call_received_time=datetime(2024, 1, 1, 10, 0),
                dispatch_time=datetime(2024, 1, 1, 10, 5),
                arrived_at_destination_time=datetime(2024, 1, 1, 11, 0),
                outcome=TransferOutcome.COMPLETED,
            )
        )

        # Add refused transfer
        dataset.add_transfer(
            HistoricalTransfer(
                incident_id="INC002",
                call_received_time=datetime(2024, 1, 1, 12, 0),
                dispatch_time=datetime(2024, 1, 1, 12, 5),
                arrived_at_destination_time=datetime(2024, 1, 1, 13, 0),
                outcome=TransferOutcome.REFUSED,
            )
        )

        filtered = dataset.filter_by_outcome(TransferOutcome.COMPLETED)
        assert len(filtered.transfers) == 1
        assert filtered.transfers[0].outcome == TransferOutcome.COMPLETED

    def test_get_summary_statistics(self):
        """Should calculate summary statistics."""
        dataset = create_sample_dataset(num_transfers=50)
        stats = dataset.get_summary_statistics()

        assert "total_transfers" in stats
        assert "completed_transfers" in stats
        assert "avg_wait_time_minutes" in stats
        assert stats["total_transfers"] == 50
        assert stats["completed_transfers"] > 0


class TestStatisticalTests:
    """Test statistical validation functions."""

    def test_compare_distributions_ks_identical(self):
        """Should not find difference in identical distributions."""
        values_a = [10.0, 12.0, 11.0, 13.0, 9.0] * 10
        values_b = [10.0, 12.0, 11.0, 13.0, 9.0] * 10

        result = compare_distributions_ks(values_a, values_b, "test_metric")

        assert not result.significant  # Should NOT be significant
        assert result.p_value > 0.05

    def test_compare_distributions_ks_different(self):
        """Should detect difference in different distributions."""
        values_a = [10.0] * 50  # All 10
        values_b = [20.0] * 50  # All 20

        result = compare_distributions_ks(values_a, values_b, "test_metric")

        assert result.significant  # Should be significant
        assert result.p_value < 0.05

    def test_compare_distributions_calculates_percent_diff(self):
        """Should calculate percent difference correctly."""
        values_a = [10.0] * 10  # Mean = 10
        values_b = [12.0] * 10  # Mean = 12

        result = compare_distributions_ks(values_a, values_b, "test_metric")

        # (12-10)/10 * 100 = 20%
        assert abs(result.percent_difference - 20.0) < 0.1

    def test_compare_means_ttest(self):
        """Should perform t-test correctly."""
        values_a = [10.0, 11.0, 9.0, 12.0, 10.0] * 10
        values_b = [15.0, 16.0, 14.0, 17.0, 15.0] * 10

        result = compare_means_ttest(values_a, values_b, "test_metric")

        assert result.significant  # Should detect difference
        assert result.historical_mean < result.simulation_mean
        assert "cohens_d" in result.additional_stats

    def test_calculate_mape(self):
        """Should calculate MAPE correctly."""
        actual = [100.0, 200.0, 300.0]
        predicted = [110.0, 190.0, 310.0]

        mape = calculate_mape(actual, predicted)

        # Average error: (10/100 + 10/200 + 10/300) / 3 = 0.0611 = 6.11%
        assert 6.0 < mape < 6.2

    def test_compare_distributions_with_none_values(self):
        """Should handle None values gracefully."""
        values_a = [10.0, None, 12.0, None, 11.0]
        values_b = [10.0, 12.0, 11.0]

        result = compare_distributions_ks(values_a, values_b, "test_metric")

        assert result.additional_stats["historical_n"] == 3
        assert result.additional_stats["simulation_n"] == 3

    def test_compare_distributions_with_empty_lists(self):
        """Should handle empty lists gracefully."""
        result = compare_distributions_ks([], [], "test_metric")

        assert result.p_value == 1.0
        assert not result.significant


class TestSampleDataset:
    """Test sample dataset generation."""

    def test_create_sample_dataset(self):
        """Should create valid sample dataset."""
        dataset = create_sample_dataset(num_transfers=100)

        assert len(dataset.transfers) == 100
        assert dataset.name == "Sample Dataset"
        assert all(t.is_valid() for t in dataset.transfers)

    def test_sample_dataset_has_variety(self):
        """Should have variety in acuity levels."""
        dataset = create_sample_dataset(num_transfers=100)

        acuities = {t.patient_acuity for t in dataset.transfers}
        assert len(acuities) > 1  # Should have multiple acuity levels

    def test_sample_dataset_times_logical(self):
        """Should have logical time progression."""
        dataset = create_sample_dataset(num_transfers=10)

        for transfer in dataset.transfers:
            # Call should be before dispatch
            assert transfer.call_received_time < transfer.dispatch_time
            # Dispatch should be before scene arrival
            assert transfer.dispatch_time < transfer.arrived_at_scene_time
            # Scene arrival before departure
            assert transfer.arrived_at_scene_time < transfer.departed_scene_time
            # Depart scene before arrive destination
            assert transfer.departed_scene_time < transfer.arrived_at_destination_time

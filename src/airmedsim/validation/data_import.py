"""
Data import utilities for historical EMS transfer data.

Supports importing from CSV, Excel, and JSON formats with flexible column mapping.
"""

import logging
import pandas as pd
from datetime import datetime
from typing import Dict, Optional

from airmedsim.validation.data_schema import (
    HistoricalTransfer,
    HistoricalDataset,
    PatientAcuity,
    TransferOutcome,
)

logger = logging.getLogger(__name__)


class DataImporter:
    """
    Flexible importer for historical EMS data.

    Supports multiple file formats and custom column mapping.
    """

    def __init__(self, column_mapping: Optional[Dict[str, str]] = None):
        """
        Initialize importer with optional column mapping.

        Args:
            column_mapping: Dict mapping standard field names to actual column names
                          e.g., {"incident_id": "Incident_Number", "dispatch_time": "Dispatch_DateTime"}
        """
        self.column_mapping = column_mapping or {}

    def import_from_csv(
        self,
        file_path: str,
        dataset_name: str,
        dataset_description: str,
        region: str = "Unknown",
        date_format: str = "%Y-%m-%d %H:%M:%S",
    ) -> HistoricalDataset:
        """
        Import historical data from CSV file.

        Args:
            file_path: Path to CSV file
            dataset_name: Name for the dataset
            dataset_description: Description of the dataset
            region: Geographic region (e.g., "Montana")
            date_format: strptime format string for datetime columns

        Returns:
            HistoricalDataset with imported transfers
        """
        logger.info(f"Importing data from {file_path}")

        # Load CSV
        df = pd.read_csv(file_path)
        logger.info(f"Loaded {len(df)} rows from CSV")

        return self._import_from_dataframe(
            df, dataset_name, dataset_description, region, date_format
        )

    def import_from_excel(
        self,
        file_path: str,
        dataset_name: str,
        dataset_description: str,
        region: str = "Unknown",
        sheet_name: str | int = 0,
        date_format: str = "%Y-%m-%d %H:%M:%S",
    ) -> HistoricalDataset:
        """Import historical data from Excel file."""
        logger.info(f"Importing data from {file_path}, sheet: {sheet_name}")

        df = pd.read_excel(file_path, sheet_name=sheet_name)
        logger.info(f"Loaded {len(df)} rows from Excel")

        return self._import_from_dataframe(
            df, dataset_name, dataset_description, region, date_format
        )

    def _import_from_dataframe(
        self,
        df: pd.DataFrame,
        dataset_name: str,
        dataset_description: str,
        region: str,
        date_format: str,
    ) -> HistoricalDataset:
        """Internal method to import from DataFrame."""
        # Apply column mapping
        if self.column_mapping:
            df = df.rename(columns={v: k for k, v in self.column_mapping.items()})

        # Determine date range
        if "call_received_time" in df.columns:
            dates = pd.to_datetime(
                df["call_received_time"], format=date_format, errors="coerce"
            )
            start_date = dates.min()
            end_date = dates.max()
        else:
            start_date = datetime.now()
            end_date = datetime.now()

        # Create dataset
        dataset = HistoricalDataset(
            name=dataset_name,
            description=dataset_description,
            start_date=start_date,
            end_date=end_date,
            region=region,
            metadata={
                "source_file": str(df),
                "row_count": len(df),
                "import_date": datetime.now().isoformat(),
            },
        )

        # Import each row
        successful = 0
        failed = 0

        for idx, row in df.iterrows():
            try:
                transfer = self._row_to_transfer(row, date_format)
                if transfer.is_valid():
                    dataset.add_transfer(transfer)
                    successful += 1
                else:
                    failed += 1
            except Exception as e:
                logger.warning(f"Failed to import row {idx}: {e}")
                failed += 1

        logger.info(
            f"Import complete: {successful} successful, {failed} failed/invalid"
        )

        return dataset

    def _row_to_transfer(self, row: pd.Series, date_format: str) -> HistoricalTransfer:
        """Convert DataFrame row to HistoricalTransfer."""

        def parse_datetime(value, fmt: str) -> Optional[datetime]:
            """Parse datetime with error handling."""
            if pd.isna(value):
                return None
            try:
                if isinstance(value, datetime):
                    return value
                return datetime.strptime(str(value), fmt)
            except (ValueError, TypeError):
                return None

        def parse_acuity(value: str) -> PatientAcuity:
            """Parse patient acuity."""
            if pd.isna(value):
                return PatientAcuity.UNKNOWN

            value_lower = str(value).lower()
            if "critical" in value_lower or "emergent" in value_lower:
                return PatientAcuity.CRITICAL
            elif "urgent" in value_lower:
                return PatientAcuity.URGENT
            elif "stable" in value_lower or "routine" in value_lower:
                return PatientAcuity.STABLE
            else:
                return PatientAcuity.UNKNOWN

        def parse_outcome(value: str) -> TransferOutcome:
            """Parse transfer outcome."""
            if pd.isna(value):
                return TransferOutcome.COMPLETED  # Default

            value_lower = str(value).lower()
            if "refused" in value_lower or "no bed" in value_lower:
                return TransferOutcome.REFUSED
            elif "cancelled" in value_lower or "cancel" in value_lower:
                return TransferOutcome.CANCELLED
            elif "diverted" in value_lower:
                return TransferOutcome.DIVERTED
            else:
                return TransferOutcome.COMPLETED

        # Create transfer object
        transfer = HistoricalTransfer(
            incident_id=str(row.get("incident_id", f"unknown_{row.name}")),
            patient_id=str(row.get("patient_id")) if "patient_id" in row else None,
            ambulance_id=(
                str(row.get("ambulance_id")) if "ambulance_id" in row else None
            ),
            # Timestamps
            call_received_time=parse_datetime(
                row.get("call_received_time"), date_format
            ),
            dispatch_time=parse_datetime(row.get("dispatch_time"), date_format),
            enroute_time=parse_datetime(row.get("enroute_time"), date_format),
            arrived_at_scene_time=parse_datetime(
                row.get("arrived_at_scene_time"), date_format
            ),
            departed_scene_time=parse_datetime(
                row.get("departed_scene_time"), date_format
            ),
            arrived_at_destination_time=parse_datetime(
                row.get("arrived_at_destination_time"), date_format
            ),
            transfer_complete_time=parse_datetime(
                row.get("transfer_complete_time"), date_format
            ),
            available_time=parse_datetime(row.get("available_time"), date_format),
            # Locations
            origin_facility_id=(
                str(row.get("origin_facility_id"))
                if "origin_facility_id" in row
                else None
            ),
            origin_facility_name=(
                str(row.get("origin_facility_name"))
                if "origin_facility_name" in row
                else None
            ),
            origin_lat=(
                float(row.get("origin_lat"))
                if "origin_lat" in row and pd.notna(row.get("origin_lat"))
                else None
            ),
            origin_lon=(
                float(row.get("origin_lon"))
                if "origin_lon" in row and pd.notna(row.get("origin_lon"))
                else None
            ),
            destination_facility_id=(
                str(row.get("destination_facility_id"))
                if "destination_facility_id" in row
                else None
            ),
            destination_facility_name=(
                str(row.get("destination_facility_name"))
                if "destination_facility_name" in row
                else None
            ),
            destination_lat=(
                float(row.get("destination_lat"))
                if "destination_lat" in row and pd.notna(row.get("destination_lat"))
                else None
            ),
            destination_lon=(
                float(row.get("destination_lon"))
                if "destination_lon" in row and pd.notna(row.get("destination_lon"))
                else None
            ),
            # Patient info
            patient_acuity=parse_acuity(row.get("patient_acuity")),
            patient_chief_complaint=(
                str(row.get("patient_chief_complaint"))
                if "patient_chief_complaint" in row
                else None
            ),
            # Transfer details
            transport_mode=(
                str(row.get("transport_mode")) if "transport_mode" in row else None
            ),
            outcome=parse_outcome(row.get("outcome")),
            distance_miles=(
                float(row.get("distance_miles"))
                if "distance_miles" in row and pd.notna(row.get("distance_miles"))
                else None
            ),
        )

        return transfer


def create_sample_dataset(num_transfers: int = 100) -> HistoricalDataset:
    """
    Create a sample historical dataset for testing.

    Args:
        num_transfers: Number of sample transfers to generate

    Returns:
        HistoricalDataset with synthetic data
    """
    import numpy as np

    dataset = HistoricalDataset(
        name="Sample Dataset",
        description="Synthetic data for testing",
        start_date=datetime(2024, 1, 1),
        end_date=datetime(2024, 12, 31),
        region="Test Region",
    )

    for i in range(num_transfers):
        # Generate realistic timestamps with positive time deltas
        call_time = datetime(2024, 1, 1) + pd.Timedelta(hours=i * 2)
        dispatch_time = call_time + pd.Timedelta(minutes=abs(np.random.normal(5, 2)))
        scene_arrival = dispatch_time + pd.Timedelta(
            minutes=abs(np.random.normal(20, 5))
        )
        scene_depart = scene_arrival + pd.Timedelta(
            minutes=abs(np.random.normal(15, 3))
        )
        dest_arrival = scene_depart + pd.Timedelta(
            minutes=abs(np.random.normal(30, 10))
        )
        complete = dest_arrival + pd.Timedelta(minutes=abs(np.random.normal(10, 2)))

        transfer = HistoricalTransfer(
            incident_id=f"INC{i:05d}",
            patient_id=f"PT{i:05d}",
            ambulance_id=f"AMB{i%10:03d}",
            call_received_time=call_time,
            dispatch_time=dispatch_time,
            arrived_at_scene_time=scene_arrival,
            departed_scene_time=scene_depart,
            arrived_at_destination_time=dest_arrival,
            transfer_complete_time=complete,
            patient_acuity=[
                PatientAcuity.CRITICAL,
                PatientAcuity.URGENT,
                PatientAcuity.STABLE,
            ][np.random.choice(3, p=[0.2, 0.5, 0.3])],
            outcome=TransferOutcome.COMPLETED,
        )

        dataset.add_transfer(transfer)

    logger.info(f"Created sample dataset with {num_transfers} transfers")
    return dataset

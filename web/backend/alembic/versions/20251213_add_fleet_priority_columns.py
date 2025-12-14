"""add_fleet_priority_columns

Revision ID: d8e9f0a1b2c3
Revises: f44cb56fa914
Create Date: 2025-12-13

Adds priority scoring columns to air_ambulance_fleet table for optimizing
FR24 API calls by prioritizing aircraft most likely to have recent flights.
"""

from typing import Sequence, Union

from alembic import op  # type: ignore[attr-defined]
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "d8e9f0a1b2c3"
down_revision: Union[str, None] = "f44cb56fa914"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add priority and tracking columns to air_ambulance_fleet
    op.add_column(
        "air_ambulance_fleet",
        sa.Column("priority_score", sa.Integer(), server_default="50", nullable=False),
    )
    op.add_column(
        "air_ambulance_fleet",
        sa.Column("last_flight_date", sa.TIMESTAMP(timezone=True), nullable=True),
    )
    op.add_column(
        "air_ambulance_fleet",
        sa.Column("flights_found", sa.Integer(), server_default="0", nullable=False),
    )
    op.add_column(
        "air_ambulance_fleet",
        sa.Column("last_sync_attempt", sa.TIMESTAMP(timezone=True), nullable=True),
    )
    op.add_column(
        "air_ambulance_fleet",
        sa.Column("sync_attempts", sa.Integer(), server_default="0", nullable=False),
    )
    op.add_column(
        "air_ambulance_fleet",
        sa.Column("empty_sync_count", sa.Integer(), server_default="0", nullable=False),
    )

    # Create indexes for priority-based queries
    op.create_index(
        "idx_fleet_priority_score",
        "air_ambulance_fleet",
        ["priority_score"],
        postgresql_ops={"priority_score": "DESC"},
    )
    op.create_index(
        "idx_fleet_last_flight_date",
        "air_ambulance_fleet",
        ["last_flight_date"],
    )

    # Set initial priority based on year_manufactured
    # Newer aircraft get higher priority
    op.execute(
        """
        UPDATE air_ambulance_fleet
        SET priority_score = CASE
            WHEN year_manufactured >= 2020 THEN 70
            WHEN year_manufactured >= 2015 THEN 65
            WHEN year_manufactured >= 2010 THEN 60
            WHEN year_manufactured >= 2000 THEN 55
            WHEN year_manufactured >= 1990 THEN 45
            WHEN year_manufactured < 1990 THEN 30
            ELSE 50
        END
        + CASE WHEN camts_accredited THEN 10 ELSE 0 END
        """
    )


def downgrade() -> None:
    op.drop_index("idx_fleet_last_flight_date", table_name="air_ambulance_fleet")
    op.drop_index("idx_fleet_priority_score", table_name="air_ambulance_fleet")
    op.drop_column("air_ambulance_fleet", "empty_sync_count")
    op.drop_column("air_ambulance_fleet", "sync_attempts")
    op.drop_column("air_ambulance_fleet", "last_sync_attempt")
    op.drop_column("air_ambulance_fleet", "flights_found")
    op.drop_column("air_ambulance_fleet", "last_flight_date")
    op.drop_column("air_ambulance_fleet", "priority_score")

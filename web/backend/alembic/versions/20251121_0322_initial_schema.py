"""initial_schema

Revision ID: daa1bdfee09a
Revises:
Create Date: 2025-11-21 03:22:04.963076

"""

from typing import Sequence, Union

from alembic import op  # type: ignore[attr-defined]
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "daa1bdfee09a"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Hospitals table
    op.create_table(
        "hospitals",
        sa.Column("cms_id", sa.String(20), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("address", sa.String(255)),
        sa.Column("city", sa.String(100)),
        sa.Column("state", sa.String(2)),
        sa.Column("zip_code", sa.String(10)),
        sa.Column("county", sa.String(100)),
        sa.Column("phone", sa.String(20)),
        sa.Column("type", sa.String(100)),
        sa.Column("ownership", sa.String(100)),
        sa.Column("has_emergency", sa.Boolean(), server_default="true"),
        sa.Column("rating", sa.Float()),
        sa.Column("total_beds", sa.Integer()),
        sa.Column("trauma_level", sa.String(10)),
        sa.Column("latitude", sa.Double(), nullable=False),
        sa.Column("longitude", sa.Double(), nullable=False),
        sa.Column(
            "created_at", sa.TIMESTAMP(), server_default=sa.text("CURRENT_TIMESTAMP")
        ),
        sa.Column(
            "updated_at", sa.TIMESTAMP(), server_default=sa.text("CURRENT_TIMESTAMP")
        ),
    )
    op.create_index("idx_hospitals_location", "hospitals", ["latitude", "longitude"])
    op.create_index("idx_hospitals_type", "hospitals", ["type"])
    op.create_index("idx_hospitals_city", "hospitals", ["city"])

    # Simulation runs table
    op.create_table(
        "simulation_runs",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("config_name", sa.String(100), nullable=False),
        sa.Column("dispatch_strategy", sa.String(50), nullable=False),
        sa.Column("duration_hours", sa.Integer(), nullable=False),
        sa.Column("warm_up_hours", sa.Integer(), nullable=False),
        sa.Column("replications", sa.Integer(), nullable=False),
        sa.Column("random_seed", sa.Integer()),
        sa.Column("config_json", sa.JSON(), nullable=False),
        sa.Column(
            "started_at", sa.TIMESTAMP(), server_default=sa.text("CURRENT_TIMESTAMP")
        ),
        sa.Column("completed_at", sa.TIMESTAMP()),
        sa.Column("status", sa.String(20), server_default="running"),
    )
    op.create_check_constraint(
        "simulation_runs_status_check",
        "simulation_runs",
        "status IN ('running', 'completed', 'failed')",
    )
    op.create_index("idx_simulation_runs_status", "simulation_runs", ["status"])
    op.create_index(
        "idx_simulation_runs_completed", "simulation_runs", ["completed_at"]
    )

    # Simulation results table
    op.create_table(
        "simulation_results",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "run_id",
            sa.Integer(),
            sa.ForeignKey("simulation_runs.id", ondelete="CASCADE"),
        ),
        sa.Column("total_requests", sa.Integer(), nullable=False),
        sa.Column("completed_transfers", sa.Integer(), nullable=False),
        sa.Column("avg_wait_time_minutes", sa.Float()),
        sa.Column("avg_transport_time_minutes", sa.Float()),
        sa.Column("median_wait_time_minutes", sa.Float()),
        sa.Column("median_transport_time_minutes", sa.Float()),
        sa.Column("results_json", sa.JSON(), nullable=False),
        sa.Column(
            "created_at", sa.TIMESTAMP(), server_default=sa.text("CURRENT_TIMESTAMP")
        ),
    )
    op.create_index("idx_simulation_results_run_id", "simulation_results", ["run_id"])

    # Transfer events table
    op.create_table(
        "transfer_events",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "run_id",
            sa.Integer(),
            sa.ForeignKey("simulation_runs.id", ondelete="CASCADE"),
        ),
        sa.Column("transfer_id", sa.String(50), nullable=False),
        sa.Column("event_type", sa.String(50), nullable=False),
        sa.Column("timestamp", sa.Float(), nullable=False),
        sa.Column("from_hospital_id", sa.String(20), sa.ForeignKey("hospitals.cms_id")),
        sa.Column("to_hospital_id", sa.String(20), sa.ForeignKey("hospitals.cms_id")),
        sa.Column("ambulance_id", sa.String(50)),
        sa.Column("patient_priority", sa.String(20)),
        sa.Column("event_data", sa.JSON()),
        sa.Column(
            "created_at", sa.TIMESTAMP(), server_default=sa.text("CURRENT_TIMESTAMP")
        ),
    )
    op.create_index("idx_transfer_events_run_id", "transfer_events", ["run_id"])
    op.create_index("idx_transfer_events_type", "transfer_events", ["event_type"])
    op.create_index("idx_transfer_events_timestamp", "transfer_events", ["timestamp"])

    # Distance matrix table
    op.create_table(
        "distance_matrix",
        sa.Column(
            "from_hospital_id",
            sa.String(20),
            sa.ForeignKey("hospitals.cms_id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "to_hospital_id",
            sa.String(20),
            sa.ForeignKey("hospitals.cms_id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("distance_km", sa.Float(), nullable=False),
        sa.Column("duration_minutes", sa.Float(), nullable=False),
        sa.Column("route_geometry", sa.JSON()),
        sa.Column(
            "computed_at", sa.TIMESTAMP(), server_default=sa.text("CURRENT_TIMESTAMP")
        ),
    )
    op.create_index("idx_distance_matrix_from", "distance_matrix", ["from_hospital_id"])
    op.create_index("idx_distance_matrix_to", "distance_matrix", ["to_hospital_id"])


def downgrade() -> None:
    # Drop tables in reverse order to respect foreign keys
    op.drop_table("distance_matrix")
    op.drop_table("transfer_events")
    op.drop_table("simulation_results")
    op.drop_table("simulation_runs")
    op.drop_table("hospitals")

"""add_simulation_configs_table

Revision ID: b9c3d7e8f952
Revises: a7b8cb6cb841
Create Date: 2025-11-22 10:48:00.000000

"""

from typing import Sequence, Union

from alembic import op  # type: ignore[attr-defined]
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = "b9c3d7e8f952"
down_revision: Union[str, None] = "a7b8cb6cb841"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create simulation_configs table for storing reusable simulation configurations."""
    op.create_table(
        "simulation_configs",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("name", sa.String(100), nullable=False, unique=True),
        sa.Column("description", sa.Text()),
        sa.Column("is_active", sa.Boolean(), server_default="true", nullable=False),
        # Simulation parameters
        sa.Column("duration_hours", sa.Integer(), nullable=False),
        sa.Column("warm_up_hours", sa.Integer(), nullable=False),
        sa.Column("replications", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("random_seed", sa.Integer()),
        # Demand configuration
        sa.Column("arrival_rate_per_hour", sa.Float(), nullable=False),
        sa.Column("priority_distribution", postgresql.JSONB(), nullable=False),
        sa.Column("condition_distribution", postgresql.JSONB()),
        # Hospital and ambulance configuration
        sa.Column("hospitals", postgresql.JSONB(), nullable=False),
        sa.Column("ambulances", postgresql.JSONB(), nullable=False),
        sa.Column("transfer_origins", postgresql.JSONB()),
        # Full config as JSONB for backward compatibility
        sa.Column("config_json", postgresql.JSONB(), nullable=False),
        # Metadata
        sa.Column(
            "created_at", sa.TIMESTAMP(), server_default=sa.text("CURRENT_TIMESTAMP")
        ),
        sa.Column(
            "updated_at", sa.TIMESTAMP(), server_default=sa.text("CURRENT_TIMESTAMP")
        ),
        sa.Column("created_by", sa.String(100)),
    )

    # Create indexes
    op.create_index("idx_simulation_configs_name", "simulation_configs", ["name"])
    op.create_index(
        "idx_simulation_configs_active", "simulation_configs", ["is_active"]
    )


def downgrade() -> None:
    """Drop simulation_configs table."""
    op.drop_index("idx_simulation_configs_active")
    op.drop_index("idx_simulation_configs_name")
    op.drop_table("simulation_configs")

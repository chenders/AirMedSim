"""make_transfer_id_nullable

Revision ID: 90823a310f9e
Revises: b9c3d7e8f952
Create Date: 2025-11-24 10:12:05.101002

"""

from typing import Sequence, Union

from alembic import op  # type: ignore[attr-defined]
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "90823a310f9e"
down_revision: Union[str, None] = "b9c3d7e8f952"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Make transfer_id nullable to allow patient_arrival events before transfer is created
    op.alter_column(
        "transfer_events",
        "transfer_id",
        existing_type=sa.String(50),
        nullable=True,
        existing_nullable=False,
    )


def downgrade() -> None:
    # Revert transfer_id to NOT NULL
    # Note: This will fail if there are any NULL values in the column
    op.alter_column(
        "transfer_events",
        "transfer_id",
        existing_type=sa.String(50),
        nullable=False,
        existing_nullable=True,
    )

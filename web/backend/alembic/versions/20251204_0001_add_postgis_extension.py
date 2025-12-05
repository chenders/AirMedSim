"""add_postgis_extension

Revision ID: e7f4a2b3c8d1
Revises: 90823a310f9e
Create Date: 2025-12-04 00:01:00.000000

"""

from typing import Sequence, Union

from alembic import op  # type: ignore[attr-defined]


# revision identifiers, used by Alembic.
revision: str = "e7f4a2b3c8d1"
down_revision: Union[str, None] = "90823a310f9e"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Enable PostGIS extension for spatial/geographic queries
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")


def downgrade() -> None:
    # Disable PostGIS extension
    # Note: This will fail if any PostGIS-dependent objects exist
    op.execute("DROP EXTENSION IF EXISTS postgis CASCADE")

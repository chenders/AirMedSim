"""merge_postgis_and_fr24

Revision ID: f44cb56fa914
Revises: a1b2c3d4e5f6, c84ec57ccc90
Create Date: 2025-12-13 22:36:55.197452

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "f44cb56fa914"
down_revision: Union[str, None] = ("a1b2c3d4e5f6", "c84ec57ccc90")
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass

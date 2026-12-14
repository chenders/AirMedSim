"""add_hospital_location_geography

Revision ID: a1b2c3d4e5f6
Revises: e7f4a2b3c8d1
Create Date: 2025-12-04 00:02:00.000000

Add a GEOGRAPHY(POINT, 4326) column to hospitals table for efficient spatial queries.
This column is populated from existing latitude/longitude values and kept in sync
via triggers. The original lat/lon columns are retained for backward compatibility.
"""

from typing import Sequence, Union

from alembic import op  # type: ignore[attr-defined]


# revision identifiers, used by Alembic.
revision: str = "a1b2c3d4e5f6"
down_revision: Union[str, None] = "e7f4a2b3c8d1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add geography column for spatial queries
    # GEOGRAPHY type uses WGS84 (SRID 4326) for accurate distance calculations
    # Note: spatial_index=False prevents geoalchemy2 from auto-creating an index
    # We create our own GIST index below with an explicit name
    # Idempotent: sql/init.sql (docker-entrypoint-initdb.d) already creates this
    # column and index on fresh Docker volumes, which are then stamped at the
    # baseline and upgraded through this migration.
    op.execute(
        "ALTER TABLE hospitals ADD COLUMN IF NOT EXISTS location geography(POINT, 4326)"
    )

    # Populate location column from existing lat/lon values
    # ST_MakePoint takes (longitude, latitude) - note the order!
    op.execute(
        """
        UPDATE hospitals
        SET location = ST_SetSRID(ST_MakePoint(longitude, latitude), 4326)::geography
        WHERE latitude IS NOT NULL AND longitude IS NOT NULL
        """
    )

    # Create GIST index for efficient spatial queries
    op.execute(
        """
        CREATE INDEX IF NOT EXISTS idx_hospitals_location_gist
        ON hospitals USING GIST (location)
        """
    )

    # Create trigger function to auto-update location when lat/lon changes
    op.execute(
        """
        CREATE OR REPLACE FUNCTION update_hospital_location()
        RETURNS TRIGGER AS $$
        BEGIN
            IF NEW.latitude IS NOT NULL AND NEW.longitude IS NOT NULL THEN
                NEW.location := ST_SetSRID(ST_MakePoint(NEW.longitude, NEW.latitude), 4326)::geography;
            ELSE
                NEW.location := NULL;
            END IF;
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
        """
    )

    # Create trigger on INSERT and UPDATE
    op.execute("DROP TRIGGER IF EXISTS hospital_location_sync ON hospitals")
    op.execute(
        """
        CREATE TRIGGER hospital_location_sync
        BEFORE INSERT OR UPDATE OF latitude, longitude ON hospitals
        FOR EACH ROW
        EXECUTE FUNCTION update_hospital_location();
        """
    )


def downgrade() -> None:
    # Drop trigger and function
    op.execute("DROP TRIGGER IF EXISTS hospital_location_sync ON hospitals")
    op.execute("DROP FUNCTION IF EXISTS update_hospital_location()")

    # Drop index
    op.execute("DROP INDEX IF EXISTS idx_hospitals_location_gist")

    # Drop column
    op.drop_column("hospitals", "location")

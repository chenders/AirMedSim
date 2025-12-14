"""add_fr24_tables

Revision ID: c84ec57ccc90
Revises: 90823a310f9e
Create Date: 2025-12-13

"""

from typing import Sequence, Union

from alembic import op  # type: ignore[attr-defined]
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "c84ec57ccc90"
# Note: This depends on 90823a310f9e (pre-PostGIS) to allow running without PostGIS.
# The PostGIS migrations (e7f4a2b3c8d1, a1b2c3d4e5f6) are on a separate branch.
down_revision: Union[str, None] = "90823a310f9e"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Air ambulance fleet table (from CSV)
    op.create_table(
        "air_ambulance_fleet",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("n_number", sa.String(10), unique=True, nullable=False),
        sa.Column("aircraft_type", sa.String(50)),
        sa.Column("make", sa.String(100)),
        sa.Column("model", sa.String(100)),
        sa.Column("cruise_speed_kts", sa.Integer()),
        sa.Column("range_nm", sa.Integer()),
        sa.Column("patient_capacity", sa.Integer()),
        sa.Column("patient_type_limitations", sa.String(100)),
        sa.Column("base_location", sa.Text()),
        sa.Column("city", sa.String(100)),
        sa.Column("state", sa.String(2)),
        sa.Column("operator", sa.String(200)),
        sa.Column("parent_company", sa.String(200)),
        sa.Column("hospitals_served", sa.Text()),
        sa.Column("callsign", sa.String(50)),
        sa.Column("year_manufactured", sa.Integer()),
        sa.Column("camts_accredited", sa.Boolean(), server_default="false"),
        sa.Column("notes", sa.Text()),
        sa.Column("is_active", sa.Boolean(), server_default="true"),
        sa.Column(
            "created_at",
            sa.TIMESTAMP(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.Column(
            "updated_at",
            sa.TIMESTAMP(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
    )
    op.create_index("idx_fleet_n_number", "air_ambulance_fleet", ["n_number"])
    op.create_index("idx_fleet_operator", "air_ambulance_fleet", ["operator"])
    op.create_index("idx_fleet_state", "air_ambulance_fleet", ["state"])
    op.create_index("idx_fleet_is_active", "air_ambulance_fleet", ["is_active"])

    # 2. Flight discoveries table (found via API, pending track download)
    op.create_table(
        "fr24_flight_discoveries",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("fr24_id", sa.String(20), unique=True, nullable=False),
        sa.Column(
            "n_number",
            sa.String(10),
            sa.ForeignKey("air_ambulance_fleet.n_number", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("callsign", sa.String(20)),
        sa.Column("aircraft_type_code", sa.String(10)),
        sa.Column("hex_code", sa.String(10)),
        sa.Column("departure_time", sa.TIMESTAMP(timezone=True)),
        sa.Column("arrival_time", sa.TIMESTAMP(timezone=True)),
        sa.Column("origin_airport", sa.String(10)),
        sa.Column("destination_airport", sa.String(10)),
        sa.Column("flight_duration_minutes", sa.Float()),
        sa.Column(
            "discovered_at",
            sa.TIMESTAMP(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.Column("track_downloaded", sa.Boolean(), server_default="false"),
        sa.Column("track_download_attempted_at", sa.TIMESTAMP(timezone=True)),
        sa.Column("track_download_error", sa.Text()),
        sa.Column("positions_count", sa.Integer(), server_default="0"),
        sa.Column(
            "created_at",
            sa.TIMESTAMP(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.Column(
            "updated_at",
            sa.TIMESTAMP(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
    )
    op.create_index("idx_discoveries_n_number", "fr24_flight_discoveries", ["n_number"])
    op.create_index(
        "idx_discoveries_track_downloaded",
        "fr24_flight_discoveries",
        ["track_downloaded"],
    )
    op.create_index(
        "idx_discoveries_departure_time",
        "fr24_flight_discoveries",
        ["departure_time"],
    )
    op.create_index("idx_discoveries_fr24_id", "fr24_flight_discoveries", ["fr24_id"])

    # 3. Flight logs table with summary statistics
    op.create_table(
        "fr24_flight_logs",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "fr24_id",
            sa.String(20),
            sa.ForeignKey("fr24_flight_discoveries.fr24_id", ondelete="CASCADE"),
            unique=True,
            nullable=False,
        ),
        sa.Column(
            "n_number",
            sa.String(10),
            sa.ForeignKey("air_ambulance_fleet.n_number", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("callsign", sa.String(20)),
        sa.Column("departure_time", sa.TIMESTAMP(timezone=True), nullable=False),
        sa.Column("arrival_time", sa.TIMESTAMP(timezone=True)),
        sa.Column("flight_duration_minutes", sa.Float()),
        sa.Column("departure_airport", sa.String(10)),
        sa.Column("arrival_airport", sa.String(10)),
        sa.Column("max_altitude_ft", sa.Integer()),
        sa.Column("min_altitude_ft", sa.Integer()),
        sa.Column("avg_altitude_ft", sa.Float()),
        sa.Column("total_distance_nm", sa.Float()),
        sa.Column("route_geometry", sa.JSON()),
        sa.Column("data_source", sa.String(50), server_default="'fr24_api'"),
        sa.Column("raw_data", sa.JSON()),
        sa.Column(
            "created_at",
            sa.TIMESTAMP(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.Column(
            "updated_at",
            sa.TIMESTAMP(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
    )
    op.create_index("idx_flight_logs_n_number", "fr24_flight_logs", ["n_number"])
    op.create_index(
        "idx_flight_logs_departure_time", "fr24_flight_logs", ["departure_time"]
    )
    op.create_index("idx_flight_logs_fr24_id", "fr24_flight_logs", ["fr24_id"])

    # 4. Flight positions table (GPS track points)
    op.create_table(
        "fr24_flight_positions",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column(
            "flight_log_id",
            sa.Integer(),
            sa.ForeignKey("fr24_flight_logs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("timestamp", sa.TIMESTAMP(timezone=True), nullable=False),
        sa.Column("latitude", sa.Double(), nullable=False),
        sa.Column("longitude", sa.Double(), nullable=False),
        sa.Column("altitude_ft", sa.Integer()),
        sa.Column("ground_speed_kts", sa.Float()),
        sa.Column("heading", sa.Integer()),
        sa.Column("vertical_speed_fpm", sa.Integer()),
        sa.Column("on_ground", sa.Boolean(), server_default="false"),
        sa.Column(
            "created_at",
            sa.TIMESTAMP(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
    )
    op.create_index(
        "idx_positions_flight_log_id", "fr24_flight_positions", ["flight_log_id"]
    )
    op.create_index("idx_positions_timestamp", "fr24_flight_positions", ["timestamp"])
    op.create_index(
        "idx_positions_location", "fr24_flight_positions", ["latitude", "longitude"]
    )


def downgrade() -> None:
    # Drop tables in reverse order to respect foreign keys
    op.drop_table("fr24_flight_positions")
    op.drop_table("fr24_flight_logs")
    op.drop_table("fr24_flight_discoveries")
    op.drop_table("air_ambulance_fleet")

"""Simulation repository for database operations."""

import json
from typing import Any

from sqlalchemy import text

from .base import BaseRepository


class SimulationRepository(BaseRepository):
    """Repository for simulation runs, results, and configs."""

    # =========================================================================
    # Simulation Runs
    # =========================================================================

    async def create_simulation_run(
        self, config_name: str, dispatch_strategy: str, config: dict[str, Any]
    ) -> int:
        """
        Create a new simulation run record.

        Args:
            config_name: Name of configuration
            dispatch_strategy: Dispatch algorithm name
            config: Full configuration dict

        Returns:
            Simulation run ID
        """
        async with self.engine.begin() as conn:
            query = text(
                """
                INSERT INTO simulation_runs (
                    config_name, dispatch_strategy, duration_hours, warm_up_hours,
                    replications, random_seed, config_json, status
                ) VALUES (
                    :config_name, :dispatch_strategy, :duration_hours, :warm_up_hours,
                    :replications, :random_seed, CAST(:config_json AS jsonb), 'running'
                )
                RETURNING id
            """
            )

            result = await conn.execute(
                query,
                {
                    "config_name": config_name,
                    "dispatch_strategy": dispatch_strategy,
                    "duration_hours": config.get("simulation", {}).get(
                        "duration_hours", 168
                    ),
                    "warm_up_hours": config.get("simulation", {}).get(
                        "warm_up_hours", 24
                    ),
                    "replications": config.get("simulation", {}).get("replications", 1),
                    "random_seed": config.get("simulation", {}).get("random_seed"),
                    "config_json": json.dumps(config),
                },
            )
            row = result.fetchone()
            if row is None:
                raise RuntimeError("Failed to create simulation run")
            run_id = int(row[0])
            self.logger.info(f"Created simulation run {run_id}")
            return run_id

    async def complete_simulation_run(
        self, run_id: int, results: dict[str, Any], status: str = "completed"
    ) -> None:
        """
        Mark simulation run as completed and store results.

        Args:
            run_id: Simulation run ID
            results: Results dictionary
            status: 'completed' or 'failed'
        """
        async with self.engine.begin() as conn:
            # Update run status
            await conn.execute(
                text(
                    """
                    UPDATE simulation_runs
                    SET status = :status, completed_at = CURRENT_TIMESTAMP
                    WHERE id = :run_id
                """
                ),
                {"run_id": run_id, "status": status},
            )

            # Insert results summary
            summary = results.get("summary", {})
            await conn.execute(
                text(
                    """
                    INSERT INTO simulation_results (
                        run_id, total_requests, completed_transfers,
                        avg_wait_time_minutes, avg_transport_time_minutes,
                        median_wait_time_minutes, median_transport_time_minutes,
                        results_json
                    ) VALUES (
                        :run_id, :total_requests, :completed_transfers,
                        :avg_wait_time, :avg_transport_time,
                        :median_wait_time, :median_transport_time,
                        CAST(:results_json AS jsonb)
                    )
                """
                ),
                {
                    "run_id": run_id,
                    "total_requests": summary.get("total_requests", 0),
                    "completed_transfers": summary.get("completed", 0),
                    "avg_wait_time": summary.get("avg_wait_time"),
                    "avg_transport_time": summary.get("avg_transport_time"),
                    "median_wait_time": summary.get("median_wait_time"),
                    "median_transport_time": summary.get("median_transport_time"),
                    "results_json": json.dumps(results),
                },
            )

            self.logger.info(f"Completed simulation run {run_id} with status {status}")

    async def get_simulation_results(
        self, run_id: int | None = None, limit: int = 10
    ) -> list[dict[str, Any]]:
        """
        Retrieve simulation results.

        Args:
            run_id: Optional specific run ID to retrieve
            limit: Maximum number of results to return

        Returns:
            List of result dictionaries
        """
        params: dict[str, Any] = {}
        if run_id:
            query = """
                SELECT DISTINCT ON (r.id)
                       r.id, r.config_name, r.dispatch_strategy, r.started_at, r.completed_at,
                       r.status, s.total_requests, s.completed_transfers,
                       s.avg_wait_time_minutes, s.avg_transport_time_minutes,
                       s.results_json
                FROM simulation_runs r
                LEFT JOIN simulation_results s ON r.id = s.run_id
                WHERE r.id = :run_id
                ORDER BY r.id
            """
            params["run_id"] = run_id
        else:
            query = """
                SELECT DISTINCT ON (r.id)
                       r.id, r.config_name, r.dispatch_strategy, r.started_at, r.completed_at,
                       r.status, s.total_requests, s.completed_transfers,
                       s.avg_wait_time_minutes, s.avg_transport_time_minutes,
                       s.results_json
                FROM simulation_runs r
                LEFT JOIN simulation_results s ON r.id = s.run_id
                ORDER BY r.id DESC
                LIMIT :limit
            """
            params["limit"] = limit

        rows = await self.execute_query(query, params)

        results = []
        for row in rows:
            results.append(
                {
                    "id": row[0],
                    "config_name": row[1],
                    "dispatch_strategy": row[2],
                    "started_at": row[3].isoformat() if row[3] else None,
                    "completed_at": row[4].isoformat() if row[4] else None,
                    "status": row[5],
                    "total_requests": row[6],
                    "completed_transfers": row[7],
                    "avg_wait_time_minutes": row[8],
                    "avg_transport_time_minutes": row[9],
                    "results": row[10] if row[10] else {},
                }
            )

        return results

    # =========================================================================
    # Simulation Configs
    # =========================================================================

    async def create_simulation_config(
        self,
        name: str,
        config: dict[str, Any],
        description: str | None = None,
        created_by: str | None = None,
    ) -> int:
        """
        Create a new simulation configuration.

        Args:
            name: Unique configuration name
            config: Full configuration dictionary
            description: Optional description
            created_by: Optional creator identifier

        Returns:
            Configuration ID
        """
        sim_config = config.get("simulation", {})
        demand_config = config.get("demand", {})

        async with self.engine.begin() as conn:
            query = text(
                """
                INSERT INTO simulation_configs (
                    name, description, duration_hours, warm_up_hours,
                    replications, random_seed, arrival_rate_per_hour,
                    priority_distribution, condition_distribution,
                    hospitals, ambulances, transfer_origins, config_json, created_by
                ) VALUES (
                    :name, :description, :duration_hours, :warm_up_hours,
                    :replications, :random_seed, :arrival_rate_per_hour,
                    CAST(:priority_distribution AS jsonb), CAST(:condition_distribution AS jsonb),
                    CAST(:hospitals AS jsonb), CAST(:ambulances AS jsonb), CAST(:transfer_origins AS jsonb),
                    CAST(:config_json AS jsonb), :created_by
                )
                RETURNING id
            """
            )

            result = await conn.execute(
                query,
                {
                    "name": name,
                    "description": description,
                    "duration_hours": sim_config.get("duration_hours", 168),
                    "warm_up_hours": sim_config.get("warm_up_hours", 24),
                    "replications": sim_config.get("replications", 1),
                    "random_seed": sim_config.get("random_seed"),
                    "arrival_rate_per_hour": demand_config.get(
                        "arrival_rate_per_hour", 0.5
                    ),
                    "priority_distribution": json.dumps(
                        demand_config.get("priority_distribution", {})
                    ),
                    "condition_distribution": json.dumps(
                        demand_config.get("condition_distribution", {})
                    ),
                    "hospitals": json.dumps(config.get("hospitals", [])),
                    "ambulances": json.dumps(config.get("ambulances", [])),
                    "transfer_origins": json.dumps(config.get("transfer_origins")),
                    "config_json": json.dumps(config),
                    "created_by": created_by,
                },
            )
            row = result.fetchone()
            if row is None:
                raise RuntimeError("Failed to create simulation config")
            config_id = int(row[0])
            self.logger.info(f"Created simulation config {config_id}: {name}")
            return config_id

    async def get_simulation_config(
        self, name: str, is_active: bool = True
    ) -> dict[str, Any] | None:
        """
        Get simulation configuration by name.

        Args:
            name: Configuration name
            is_active: Only return active configs

        Returns:
            Configuration dictionary or None if not found
        """
        query = """
            SELECT id, name, description, duration_hours, warm_up_hours,
                   replications, random_seed, arrival_rate_per_hour,
                   priority_distribution, condition_distribution,
                   hospitals, ambulances, transfer_origins, config_json,
                   created_at, updated_at, created_by, is_active
            FROM simulation_configs
            WHERE name = :name
        """
        params: dict[str, Any] = {"name": name}

        if is_active:
            query += " AND is_active = true"

        rows = await self.execute_query(query, params)

        if rows:
            row = rows[0]
            return {
                "id": row[0],
                "name": row[1],
                "description": row[2],
                "duration_hours": row[3],
                "warm_up_hours": row[4],
                "replications": row[5],
                "random_seed": row[6],
                "arrival_rate_per_hour": row[7],
                "priority_distribution": row[8],
                "condition_distribution": row[9],
                "hospitals": row[10],
                "ambulances": row[11],
                "transfer_origins": row[12],
                "config_json": row[13],
                "created_at": row[14].isoformat() if row[14] else None,
                "updated_at": row[15].isoformat() if row[15] else None,
                "created_by": row[16],
                "is_active": row[17],
            }
        return None

    async def list_simulation_configs(
        self, is_active: bool = True
    ) -> list[dict[str, Any]]:
        """
        List all simulation configurations.

        Args:
            is_active: Only return active configs

        Returns:
            List of configuration dictionaries
        """
        query = """
            SELECT id, name, description, duration_hours, warm_up_hours,
                   replications, created_at, updated_at, is_active
            FROM simulation_configs
        """

        if is_active:
            query += " WHERE is_active = true"

        query += " ORDER BY created_at DESC"

        rows = await self.execute_query(query)

        configs = []
        for row in rows:
            configs.append(
                {
                    "id": row[0],
                    "name": row[1],
                    "description": row[2],
                    "duration_hours": row[3],
                    "warm_up_hours": row[4],
                    "replications": row[5],
                    "created_at": row[6].isoformat() if row[6] else None,
                    "updated_at": row[7].isoformat() if row[7] else None,
                    "is_active": row[8],
                }
            )

        return configs

    async def update_simulation_config(
        self, name: str, config: dict[str, Any], description: str | None = None
    ) -> None:
        """
        Update an existing simulation configuration.

        Args:
            name: Configuration name
            config: Updated configuration dictionary
            description: Optional updated description
        """
        sim_config = config.get("simulation", {})
        demand_config = config.get("demand", {})

        async with self.engine.begin() as conn:
            query = text(
                """
                UPDATE simulation_configs SET
                    description = COALESCE(:description, description),
                    duration_hours = :duration_hours,
                    warm_up_hours = :warm_up_hours,
                    replications = :replications,
                    random_seed = :random_seed,
                    arrival_rate_per_hour = :arrival_rate_per_hour,
                    priority_distribution = CAST(:priority_distribution AS jsonb),
                    condition_distribution = CAST(:condition_distribution AS jsonb),
                    hospitals = CAST(:hospitals AS jsonb),
                    ambulances = CAST(:ambulances AS jsonb),
                    transfer_origins = CAST(:transfer_origins AS jsonb),
                    config_json = CAST(:config_json AS jsonb),
                    updated_at = CURRENT_TIMESTAMP
                WHERE name = :name
            """
            )

            await conn.execute(
                query,
                {
                    "name": name,
                    "description": description,
                    "duration_hours": sim_config.get("duration_hours", 168),
                    "warm_up_hours": sim_config.get("warm_up_hours", 24),
                    "replications": sim_config.get("replications", 1),
                    "random_seed": sim_config.get("random_seed"),
                    "arrival_rate_per_hour": demand_config.get(
                        "arrival_rate_per_hour", 0.5
                    ),
                    "priority_distribution": json.dumps(
                        demand_config.get("priority_distribution", {})
                    ),
                    "condition_distribution": json.dumps(
                        demand_config.get("condition_distribution", {})
                    ),
                    "hospitals": json.dumps(config.get("hospitals", [])),
                    "ambulances": json.dumps(config.get("ambulances", [])),
                    "transfer_origins": json.dumps(config.get("transfer_origins")),
                    "config_json": json.dumps(config),
                },
            )
            self.logger.info(f"Updated simulation config: {name}")

    async def delete_simulation_config(self, name: str) -> None:
        """
        Soft delete a simulation configuration (mark as inactive).

        Args:
            name: Configuration name
        """
        async with self.engine.begin() as conn:
            await conn.execute(
                text(
                    """
                    UPDATE simulation_configs
                    SET is_active = false, updated_at = CURRENT_TIMESTAMP
                    WHERE name = :name
                """
                ),
                {"name": name},
            )
            self.logger.info(f"Deleted simulation config: {name}")

    # =========================================================================
    # KPIs and Materialized Views
    # =========================================================================

    async def refresh_materialized_views(self, view_name: str | None = None) -> None:
        """
        Refresh materialized views for updated KPI data.

        Args:
            view_name: Specific view to refresh, or None to refresh all
        """
        views = [
            "mv_simulation_kpis",
            "mv_hospital_utilization",
            "mv_hourly_metrics",
            "mv_route_performance",
        ]

        if view_name:
            views = [view_name]

        async with self.engine.begin() as conn:
            for view in views:
                await conn.execute(
                    text(f"REFRESH MATERIALIZED VIEW CONCURRENTLY {view}")
                )
                self.logger.info(f"Refreshed materialized view: {view}")

    async def get_simulation_kpis(
        self, run_id: int | None = None
    ) -> list[dict[str, Any]]:
        """
        Get KPI summary from materialized view (fast).

        Args:
            run_id: Optional specific run ID

        Returns:
            List of KPI dictionaries
        """
        query = """
            SELECT run_id, config_name, dispatch_strategy, started_at, completed_at,
                   status, total_transfers, avg_total_time_minutes,
                   median_total_time_minutes, completed_count, failed_count,
                   critical_count, urgent_count, stable_count
            FROM mv_simulation_kpis
        """

        params: dict[str, Any] = {}
        if run_id:
            query += " WHERE run_id = :run_id"
            params["run_id"] = run_id

        rows = await self.execute_query(query, params)

        kpis = []
        for row in rows:
            kpis.append(
                {
                    "run_id": row[0],
                    "config_name": row[1],
                    "dispatch_strategy": row[2],
                    "started_at": row[3].isoformat() if row[3] else None,
                    "completed_at": row[4].isoformat() if row[4] else None,
                    "status": row[5],
                    "total_transfers": row[6],
                    "avg_total_time_minutes": row[7],
                    "median_total_time_minutes": row[8],
                    "completed_count": row[9],
                    "failed_count": row[10],
                    "critical_count": row[11],
                    "urgent_count": row[12],
                    "stable_count": row[13],
                }
            )

        return kpis

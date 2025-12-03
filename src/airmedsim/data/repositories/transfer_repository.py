"""Transfer repository for database operations."""

import json
from typing import Any

from sqlalchemy import text

from .base import BaseRepository


class TransferRepository(BaseRepository):
    """Repository for transfer events and state transitions."""

    async def save_transfer_events(
        self, run_id: int, events: list[dict[str, Any]]
    ) -> int:
        """
        Save transfer events in bulk.

        Args:
            run_id: Simulation run ID
            events: List of event dictionaries

        Returns:
            Number of events saved
        """
        if not events:
            return 0

        async with self.engine.begin() as conn:
            for event in events:
                query = text(
                    """
                    INSERT INTO transfer_events (
                        run_id, transfer_id, event_type, timestamp,
                        from_hospital_id, to_hospital_id, ambulance_id,
                        patient_priority, event_data
                    ) VALUES (
                        :run_id, :transfer_id, :event_type, :timestamp,
                        :from_hospital_id, :to_hospital_id, :ambulance_id,
                        :patient_priority, CAST(:event_data AS jsonb)
                    )
                """
                )

                event_data = {
                    "run_id": run_id,
                    "transfer_id": event.get("transfer_id"),
                    "event_type": event.get("event_type"),
                    "timestamp": event.get("timestamp"),
                    "from_hospital_id": event.get("from_hospital_id"),
                    "to_hospital_id": event.get("to_hospital_id"),
                    "ambulance_id": event.get("ambulance_id"),
                    "patient_priority": event.get("priority"),
                    "event_data": json.dumps(event),
                }

                await conn.execute(query, event_data)

        self.logger.info(f"Saved {len(events)} transfer events for run {run_id}")
        return len(events)

    async def get_transfer_events(
        self, run_id: int, event_type: str | None = None
    ) -> list[dict[str, Any]]:
        """
        Retrieve transfer events for a simulation run.

        Args:
            run_id: Simulation run ID
            event_type: Optional filter by event type

        Returns:
            List of event dictionaries
        """
        query = """
            SELECT transfer_id, event_type, timestamp, from_hospital_id,
                   to_hospital_id, ambulance_id, patient_priority, event_data
            FROM transfer_events
            WHERE run_id = :run_id
        """
        params: dict[str, Any] = {"run_id": run_id}

        if event_type:
            query += " AND event_type = :event_type"
            params["event_type"] = event_type

        query += " ORDER BY timestamp ASC"

        rows = await self.execute_query(query, params)

        events = []
        for row in rows:
            # Start with the event_data JSON which contains all the rich fields
            event_data = row[7] if row[7] else {}

            # Start with event_data, then overlay indexed fields
            event = dict(event_data) if isinstance(event_data, dict) else {}
            event.update(
                {
                    "transfer_id": row[0],
                    "event_type": row[1],
                    "timestamp": row[2],
                    "from_hospital_id": row[3],
                    "to_hospital_id": row[4],
                    "ambulance_id": row[5],
                    "patient_priority": row[6],
                }
            )

            events.append(event)

        self.logger.info(f"Retrieved {len(events)} events for run {run_id}")
        return events

    async def save_transfer_state_transition(
        self,
        run_id: int,
        transfer_id: str,
        from_state: str,
        to_state: str,
        duration_seconds: float,
        timestamp: float,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        """
        Record a state transition for a transfer.

        Args:
            run_id: Simulation run ID
            transfer_id: Transfer identifier
            from_state: Starting state
            to_state: Ending state
            duration_seconds: Time spent in from_state
            timestamp: Simulation time of transition
            metadata: Optional additional data
        """
        async with self.engine.begin() as conn:
            await conn.execute(
                text(
                    """
                    INSERT INTO transfer_states (
                        run_id, transfer_id, from_state, to_state,
                        duration_seconds, timestamp, metadata
                    ) VALUES (
                        :run_id, :transfer_id, :from_state, :to_state,
                        :duration_seconds, :timestamp, CAST(:metadata AS jsonb)
                    )
                """
                ),
                {
                    "run_id": run_id,
                    "transfer_id": transfer_id,
                    "from_state": from_state,
                    "to_state": to_state,
                    "duration_seconds": duration_seconds,
                    "timestamp": timestamp,
                    "metadata": json.dumps(metadata) if metadata else None,
                },
            )

    async def get_transfer_states(
        self, run_id: int, transfer_id: str | None = None
    ) -> list[dict[str, Any]]:
        """
        Get transfer state transitions for a run.

        Args:
            run_id: Simulation run ID
            transfer_id: Optional specific transfer ID

        Returns:
            List of state transition dictionaries
        """
        query = """
            SELECT transfer_id, from_state, to_state, duration_seconds,
                   timestamp, metadata
            FROM transfer_states
            WHERE run_id = :run_id
        """
        params: dict[str, Any] = {"run_id": run_id}

        if transfer_id:
            query += " AND transfer_id = :transfer_id"
            params["transfer_id"] = transfer_id

        query += " ORDER BY timestamp ASC"

        rows = await self.execute_query(query, params)

        states = []
        for row in rows:
            states.append(
                {
                    "transfer_id": row[0],
                    "from_state": row[1],
                    "to_state": row[2],
                    "duration_seconds": row[3],
                    "timestamp": row[4],
                    "metadata": row[5] if row[5] else {},
                }
            )

        return states

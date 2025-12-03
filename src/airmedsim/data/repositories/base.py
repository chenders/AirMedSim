"""Base repository class for database operations."""

import logging
from typing import Any

from sqlalchemy.ext.asyncio import AsyncEngine

logger = logging.getLogger(__name__)


class BaseRepository:
    """Base repository providing shared database access."""

    def __init__(self, engine: AsyncEngine):
        """
        Initialize repository with database engine.

        Args:
            engine: SQLAlchemy async engine
        """
        self.engine = engine
        self.logger = logging.getLogger(self.__class__.__name__)

    async def execute_query(
        self, query: str, params: dict[str, Any] | None = None
    ) -> list[tuple[Any, ...]]:
        """
        Execute a read query and return all rows.

        Args:
            query: SQL query string
            params: Optional query parameters

        Returns:
            List of row tuples
        """
        from sqlalchemy import text

        async with self.engine.connect() as conn:
            result = await conn.execute(text(query), params or {})
            return list(result.fetchall())

    async def execute_scalar(
        self, query: str, params: dict[str, Any] | None = None
    ) -> Any:
        """
        Execute a query and return a single scalar value.

        Args:
            query: SQL query string
            params: Optional query parameters

        Returns:
            Single scalar value
        """
        from sqlalchemy import text

        async with self.engine.connect() as conn:
            result = await conn.execute(text(query), params or {})
            return result.scalar()

    async def execute_write(
        self, query: str, params: dict[str, Any] | None = None
    ) -> Any:
        """
        Execute a write query within a transaction.

        Args:
            query: SQL query string
            params: Optional query parameters

        Returns:
            Result of the query (if any)
        """
        from sqlalchemy import text

        async with self.engine.begin() as conn:
            result = await conn.execute(text(query), params or {})
            row = result.fetchone()
            return row[0] if row else None

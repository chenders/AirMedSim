"""Pytest fixtures for FR24 module tests."""

import pytest
from unittest.mock import MagicMock, AsyncMock

from airmedsim.data.fr24.data_models import FR24Config


@pytest.fixture
def fr24_config() -> FR24Config:
    """Provide a consistent FR24Config for tests (no .env file reading)."""
    return FR24Config(
        FR24_API_KEY_SANDBOX="test_sandbox_key",
        FR24_API_KEY_PRODUCTION="test_production_key",
        FR24_API_ENVIRONMENT="production",
        FR24_MONTHLY_CREDIT_LIMIT=666000,
        REDIS_URL="redis://localhost:6380",
        _env_file=None,
    )


@pytest.fixture
def fr24_config_sandbox() -> FR24Config:
    """Provide a sandbox FR24Config for tests."""
    return FR24Config(
        FR24_API_KEY_SANDBOX="test_sandbox_key",
        FR24_API_KEY_PRODUCTION="test_production_key",
        FR24_API_ENVIRONMENT="sandbox",
        FR24_MONTHLY_CREDIT_LIMIT=666000,
        REDIS_URL="redis://localhost:6380",
        _env_file=None,
    )


@pytest.fixture
def mock_redis() -> AsyncMock:
    """Provide a mock Redis client."""
    mock = AsyncMock()
    mock.get = AsyncMock(return_value=None)
    mock.set = AsyncMock()
    mock.setex = AsyncMock()
    mock.incr = AsyncMock(return_value=1)
    mock.incrby = AsyncMock(return_value=1)
    mock.expire = AsyncMock()
    mock.close = AsyncMock()

    # Mock pipeline
    mock_pipeline = MagicMock()
    mock_pipeline.incr = MagicMock()
    mock_pipeline.incrby = MagicMock()
    mock_pipeline.expire = MagicMock()
    mock_pipeline.execute = AsyncMock(return_value=[1, True])
    mock.pipeline = MagicMock(return_value=mock_pipeline)

    return mock


@pytest.fixture
def mock_db_engine() -> MagicMock:
    """Provide a mock database engine."""
    mock_engine = MagicMock()
    mock_conn = AsyncMock()
    mock_result = MagicMock()

    mock_result.fetchall = MagicMock(return_value=[])
    mock_result.fetchone = MagicMock(return_value=None)
    mock_result.scalar = MagicMock(return_value=0)

    mock_conn.execute = AsyncMock(return_value=mock_result)

    # For regular queries
    mock_engine.connect = MagicMock()
    mock_engine.connect.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
    mock_engine.connect.return_value.__aexit__ = AsyncMock(return_value=None)

    # For transactions
    mock_engine.begin = MagicMock()
    mock_engine.begin.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
    mock_engine.begin.return_value.__aexit__ = AsyncMock(return_value=None)

    return mock_engine

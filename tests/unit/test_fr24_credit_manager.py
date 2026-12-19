"""Unit tests for FR24 credit manager."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from airmedsim.data.fr24.credit_manager import CreditManager
from airmedsim.data.fr24.data_models import FR24Config


class TestCreditManager:
    """Test CreditManager class."""

    def test_init_default_config(self) -> None:
        """Test initialization with default config."""
        with patch.dict("os.environ", {}, clear=True):
            manager = CreditManager()
            assert manager.monthly_limit == 666000
            assert manager.key_prefix == "fr24_shared_credits"

    def test_init_custom_config(self) -> None:
        """Test initialization with custom config."""
        with patch.dict(
            "os.environ",
            {"FR24_MONTHLY_CREDIT_LIMIT": "500000"},
            clear=True,
        ):
            config = FR24Config()
            manager = CreditManager(config)
            assert manager.monthly_limit == 500000

    def test_credit_costs(self) -> None:
        """Test credit cost definitions."""
        with patch.dict("os.environ", {}, clear=True):
            _manager = CreditManager()  # noqa: F841

            assert CreditManager.CREDIT_COSTS["live_positions_light"] == 5
            assert CreditManager.CREDIT_COSTS["live_positions_full"] == 10
            assert CreditManager.CREDIT_COSTS["historic_positions_light"] == 50
            assert CreditManager.CREDIT_COSTS["historic_positions_full"] == 100
            assert CreditManager.CREDIT_COSTS["flight_tracks"] == 20
            assert CreditManager.CREDIT_COSTS["flights"] == 10
            assert CreditManager.CREDIT_COSTS["flight_summary"] == 10

    def test_get_credit_cost_known(self) -> None:
        """Test getting credit cost for known endpoint."""
        with patch.dict("os.environ", {}, clear=True):
            manager = CreditManager()
            cost = manager.get_credit_cost("flight_tracks")
            assert cost == 20

    def test_get_credit_cost_unknown(self) -> None:
        """Test getting credit cost for unknown endpoint (default 10)."""
        with patch.dict("os.environ", {}, clear=True):
            manager = CreditManager()
            cost = manager.get_credit_cost("unknown_endpoint")
            assert cost == 10

    @pytest.mark.asyncio
    async def test_get_redis(self) -> None:
        """Test Redis connection creation."""
        with patch.dict(
            "os.environ", {"REDIS_URL": "redis://localhost:6380"}, clear=True
        ):
            with patch(
                "airmedsim.data.fr24.credit_manager.redis.from_url"
            ) as mock_from_url:
                mock_redis = MagicMock()
                mock_from_url.return_value = mock_redis

                manager = CreditManager()
                _redis = await manager.get_redis()  # noqa: F841

                mock_from_url.assert_called_once_with(
                    "redis://localhost:6380", decode_responses=True
                )
                assert manager._redis == mock_redis

    @pytest.mark.asyncio
    async def test_close(self) -> None:
        """Test Redis connection close."""
        with patch.dict("os.environ", {}, clear=True):
            manager = CreditManager()
            mock_redis = AsyncMock()
            manager._redis = mock_redis

            await manager.close()

            mock_redis.close.assert_called_once()
            assert manager._redis is None

    @pytest.mark.asyncio
    async def test_can_make_request_ok(self) -> None:
        """Test can_make_request when under limit."""
        with patch.dict("os.environ", {}, clear=True):
            manager = CreditManager()

            mock_redis = AsyncMock()
            mock_redis.get = AsyncMock(return_value="100000")  # 100k used of 666k
            manager._redis = mock_redis

            can_request, reason = await manager.can_make_request("flight_tracks")

            assert can_request is True
            assert "OK" in reason
            assert "566000 credits remaining" in reason

    @pytest.mark.asyncio
    async def test_can_make_request_insufficient(self) -> None:
        """Test can_make_request when insufficient credits."""
        with patch.dict("os.environ", {}, clear=True):
            manager = CreditManager()

            mock_redis = AsyncMock()
            mock_redis.get = AsyncMock(return_value="665995")  # 5 credits remaining
            manager._redis = mock_redis

            # Try to make request costing 20 credits
            can_request, reason = await manager.can_make_request("flight_tracks")

            assert can_request is False
            assert "Insufficient credits" in reason

    @pytest.mark.asyncio
    async def test_can_make_request_with_count(self) -> None:
        """Test can_make_request with multiple requests."""
        with patch.dict("os.environ", {}, clear=True):
            manager = CreditManager()

            mock_redis = AsyncMock()
            mock_redis.get = AsyncMock(return_value="665900")  # 100 credits remaining
            manager._redis = mock_redis

            # 5 flight_tracks = 100 credits, exactly at limit
            can_request, reason = await manager.can_make_request("flight_tracks", 5)
            assert can_request is True

            # 6 flight_tracks = 120 credits, over limit
            can_request, reason = await manager.can_make_request("flight_tracks", 6)
            assert can_request is False

    @pytest.mark.asyncio
    async def test_record_usage(self) -> None:
        """Test recording credit usage."""
        with patch.dict("os.environ", {}, clear=True):
            manager = CreditManager()

            mock_pipeline = MagicMock()
            mock_pipeline.incrby = MagicMock()
            mock_pipeline.expire = MagicMock()
            mock_pipeline.execute = AsyncMock()

            mock_redis = AsyncMock()
            # pipeline() is a sync method in redis.asyncio, use MagicMock
            mock_redis.pipeline = MagicMock(return_value=mock_pipeline)
            mock_redis.get = AsyncMock(return_value="120")  # After increment
            manager._redis = mock_redis

            result = await manager.record_usage("flight_tracks", 1, "airmedsim")

            assert result == 120
            # Should call incrby for month, day, and source
            assert mock_pipeline.incrby.call_count == 3

    @pytest.mark.asyncio
    async def test_get_monthly_usage(self) -> None:
        """Test getting monthly usage."""
        with patch.dict("os.environ", {}, clear=True):
            manager = CreditManager()

            mock_redis = AsyncMock()
            mock_redis.get = AsyncMock(return_value="50000")
            manager._redis = mock_redis

            usage = await manager.get_monthly_usage()

            assert usage == 50000

    @pytest.mark.asyncio
    async def test_get_monthly_usage_not_set(self) -> None:
        """Test getting monthly usage when not set."""
        with patch.dict("os.environ", {}, clear=True):
            manager = CreditManager()

            mock_redis = AsyncMock()
            mock_redis.get = AsyncMock(return_value=None)
            manager._redis = mock_redis

            usage = await manager.get_monthly_usage()

            assert usage == 0

    @pytest.mark.asyncio
    async def test_get_daily_usage(self) -> None:
        """Test getting daily usage."""
        with patch.dict("os.environ", {}, clear=True):
            manager = CreditManager()

            mock_redis = AsyncMock()
            mock_redis.get = AsyncMock(return_value="5000")
            manager._redis = mock_redis

            usage = await manager.get_daily_usage()

            assert usage == 5000

    @pytest.mark.asyncio
    async def test_get_source_usage(self) -> None:
        """Test getting per-source usage."""
        with patch.dict("os.environ", {}, clear=True):
            manager = CreditManager()

            mock_redis = AsyncMock()
            mock_redis.get = AsyncMock(return_value="25000")
            manager._redis = mock_redis

            usage = await manager.get_source_usage("airmedsim")

            assert usage == 25000

    @pytest.mark.asyncio
    async def test_get_usage_stats(self) -> None:
        """Test getting comprehensive usage stats."""
        with patch.dict("os.environ", {}, clear=True):
            manager = CreditManager()

            async def mock_get(key: str) -> str:
                # Daily key format: YYYY-MM-DD (2 dashes), Monthly: YYYY-MM (1 dash)
                last_part = key.split(":")[-1]
                if last_part.count("-") == 2:  # Daily key
                    return "3000"
                return "15000"  # Monthly

            mock_redis = AsyncMock()
            mock_redis.get = mock_get
            manager._redis = mock_redis

            # Mock datetime to control day_of_month
            with patch("airmedsim.data.fr24.credit_manager.datetime") as mock_dt:
                mock_dt.now.return_value.day = 5

                def mock_strftime(fmt: str) -> str:
                    if fmt == "%Y-%m-%d":
                        return "2024-01-05"  # Daily key format
                    return "2024-01"  # Monthly key format

                mock_dt.now.return_value.strftime = mock_strftime

                stats = await manager.get_usage_stats()

            assert stats.monthly_used == 15000
            assert stats.monthly_limit == 666000
            assert stats.monthly_remaining == 651000
            assert stats.monthly_percentage == pytest.approx(2.25, rel=0.01)
            assert stats.daily_used == 3000

    @pytest.mark.asyncio
    async def test_get_detailed_stats(self) -> None:
        """Test getting detailed usage stats with breakdown."""
        with patch.dict("os.environ", {}, clear=True):
            manager = CreditManager()

            async def mock_get(key: str) -> str:
                if "airmedsim" in key:
                    return "10000"
                if "helicopter_tracker" in key:
                    return "5000"
                if "-" in key.split(":")[-1]:  # Daily key
                    return "3000"
                return "15000"  # Monthly total

            mock_redis = AsyncMock()
            mock_redis.get = mock_get
            manager._redis = mock_redis

            # Mock datetime
            with patch("airmedsim.data.fr24.credit_manager.datetime") as mock_dt:
                mock_dt.now.return_value.day = 5
                mock_dt.now.return_value.strftime = lambda fmt: "2024-01"

                stats = await manager.get_detailed_stats()

            assert "total" in stats
            assert "by_source" in stats
            assert stats["by_source"]["airmedsim"] == 10000
            assert stats["by_source"]["helicopter_tracker"] == 5000
            assert "budget_status" in stats

    def test_get_budget_status_critical(self) -> None:
        """Test budget status at critical level."""
        with patch.dict("os.environ", {}, clear=True):
            manager = CreditManager()
            status = manager._get_budget_status(97.0)
            assert "CRITICAL" in status

    def test_get_budget_status_warning(self) -> None:
        """Test budget status at warning level."""
        with patch.dict("os.environ", {}, clear=True):
            manager = CreditManager()
            status = manager._get_budget_status(88.0)
            assert "WARNING" in status

    def test_get_budget_status_caution(self) -> None:
        """Test budget status at caution level."""
        with patch.dict("os.environ", {}, clear=True):
            manager = CreditManager()
            status = manager._get_budget_status(75.0)
            assert "CAUTION" in status

    def test_get_budget_status_normal(self) -> None:
        """Test budget status at normal level."""
        with patch.dict("os.environ", {}, clear=True):
            manager = CreditManager()
            status = manager._get_budget_status(55.0)
            assert "NORMAL" in status

    def test_get_budget_status_good(self) -> None:
        """Test budget status at good level."""
        with patch.dict("os.environ", {}, clear=True):
            manager = CreditManager()
            status = manager._get_budget_status(25.0)
            assert "GOOD" in status

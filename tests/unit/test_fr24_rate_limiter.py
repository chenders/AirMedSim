"""Unit tests for FR24 rate limiter."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from airmedsim.data.fr24.rate_limiter import FR24RateLimiter, rate_limited
from airmedsim.data.fr24.data_models import FR24Config


class TestFR24RateLimiter:
    """Test FR24RateLimiter class."""

    def test_init_default_config(self) -> None:
        """Test initialization with default config."""
        with patch.dict("os.environ", {}, clear=True):
            limiter = FR24RateLimiter()
            # Conservative limits to stay well below FR24's hard limits
            assert limiter.limits["per_minute"] == 15  # 50% below 30/min hard limit
            assert limiter.limits["per_hour"] == 800
            assert limiter.limits["per_day"] == 10000
            assert limiter.limits["monthly_credits"] == 666000
            assert limiter.min_delay == 4.5  # ~13 req/min, well under 15/min soft limit

    def test_init_custom_config(self) -> None:
        """Test initialization with custom config."""
        with patch.dict(
            "os.environ",
            {"FR24_MONTHLY_CREDIT_LIMIT": "500000"},
            clear=True,
        ):
            config = FR24Config()
            limiter = FR24RateLimiter(config)
            assert limiter.limits["monthly_credits"] == 500000

    def test_key_prefix(self) -> None:
        """Test shared key prefix for Redis."""
        with patch.dict("os.environ", {}, clear=True):
            limiter = FR24RateLimiter()
            assert limiter.key_prefix == "fr24_shared_rate_limit"

    def test_get_redis_key_minute(self) -> None:
        """Test Redis key generation for minute period."""
        with patch.dict("os.environ", {}, clear=True):
            limiter = FR24RateLimiter()
            key = limiter._get_redis_key("minute")
            assert key.startswith("fr24_shared_rate_limit:minute:")
            # Should contain date format YYYYMMDDHHMM
            assert len(key.split(":")[-1]) == 12

    def test_get_redis_key_hour(self) -> None:
        """Test Redis key generation for hour period."""
        with patch.dict("os.environ", {}, clear=True):
            limiter = FR24RateLimiter()
            key = limiter._get_redis_key("hour")
            assert key.startswith("fr24_shared_rate_limit:hour:")
            # Should contain date format YYYYMMDDHH
            assert len(key.split(":")[-1]) == 10

    def test_get_redis_key_day(self) -> None:
        """Test Redis key generation for day period."""
        with patch.dict("os.environ", {}, clear=True):
            limiter = FR24RateLimiter()
            key = limiter._get_redis_key("day")
            assert key.startswith("fr24_shared_rate_limit:day:")
            # Should contain date format YYYYMMDD
            assert len(key.split(":")[-1]) == 8

    def test_get_redis_key_month(self) -> None:
        """Test Redis key generation for month period."""
        with patch.dict("os.environ", {}, clear=True):
            limiter = FR24RateLimiter()
            key = limiter._get_redis_key("month")
            assert key.startswith("fr24_shared_rate_limit:month:")
            # Should contain date format YYYYMM
            assert len(key.split(":")[-1]) == 6

    def test_get_redis_key_last_request(self) -> None:
        """Test Redis key generation for last request tracking."""
        with patch.dict("os.environ", {}, clear=True):
            limiter = FR24RateLimiter()
            key = limiter._get_redis_key("last_request")
            assert key == "fr24_shared_rate_limit:last_request:airmedsim"

    def test_get_redis_key_unknown(self) -> None:
        """Test Redis key generation for unknown period."""
        with patch.dict("os.environ", {}, clear=True):
            limiter = FR24RateLimiter()
            key = limiter._get_redis_key("unknown_period")
            assert key == "fr24_shared_rate_limit:unknown"

    @pytest.mark.asyncio
    async def test_get_redis(self) -> None:
        """Test Redis connection creation."""
        with patch.dict(
            "os.environ", {"REDIS_URL": "redis://localhost:6380"}, clear=True
        ):
            with patch(
                "airmedsim.data.fr24.rate_limiter.redis.from_url"
            ) as mock_from_url:
                mock_redis = MagicMock()
                mock_from_url.return_value = mock_redis

                limiter = FR24RateLimiter()
                _redis = await limiter.get_redis()  # noqa: F841

                mock_from_url.assert_called_once_with(
                    "redis://localhost:6380", decode_responses=True
                )
                assert limiter._redis == mock_redis

    @pytest.mark.asyncio
    async def test_close(self) -> None:
        """Test Redis connection close."""
        with patch.dict("os.environ", {}, clear=True):
            limiter = FR24RateLimiter()
            mock_redis = AsyncMock()
            limiter._redis = mock_redis

            await limiter.close()

            mock_redis.close.assert_called_once()
            assert limiter._redis is None

    @pytest.mark.asyncio
    async def test_close_when_not_connected(self) -> None:
        """Test close when not connected."""
        with patch.dict("os.environ", {}, clear=True):
            limiter = FR24RateLimiter()
            # Should not raise even if not connected
            await limiter.close()
            assert limiter._redis is None

    @pytest.mark.asyncio
    async def test_increment_counter(self) -> None:
        """Test counter increment with pipeline."""
        with patch.dict("os.environ", {}, clear=True):
            limiter = FR24RateLimiter()

            mock_pipeline = MagicMock()
            mock_pipeline.incr = MagicMock()
            mock_pipeline.expire = MagicMock()
            mock_pipeline.execute = AsyncMock(return_value=[5, True])

            mock_redis = AsyncMock()
            # pipeline() is a sync method in redis.asyncio, use MagicMock
            mock_redis.pipeline = MagicMock(return_value=mock_pipeline)
            limiter._redis = mock_redis

            result = await limiter._increment_counter("minute")

            assert result == 5
            mock_pipeline.incr.assert_called_once()
            mock_pipeline.expire.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_counter(self) -> None:
        """Test getting counter value."""
        with patch.dict("os.environ", {}, clear=True):
            limiter = FR24RateLimiter()

            mock_redis = AsyncMock()
            mock_redis.get = AsyncMock(return_value="42")
            limiter._redis = mock_redis

            result = await limiter._get_counter("minute")

            assert result == 42

    @pytest.mark.asyncio
    async def test_get_counter_not_set(self) -> None:
        """Test getting counter when not set."""
        with patch.dict("os.environ", {}, clear=True):
            limiter = FR24RateLimiter()

            mock_redis = AsyncMock()
            mock_redis.get = AsyncMock(return_value=None)
            limiter._redis = mock_redis

            result = await limiter._get_counter("minute")

            assert result == 0

    @pytest.mark.asyncio
    async def test_can_make_request_ok(self) -> None:
        """Test can_make_request when under limits."""
        with patch.dict("os.environ", {}, clear=True):
            limiter = FR24RateLimiter()

            # Mock all counters to be under limits
            mock_redis = AsyncMock()
            mock_redis.get = AsyncMock(return_value="5")  # Well under all limits
            limiter._redis = mock_redis

            can_request, reason = await limiter.can_make_request()

            assert can_request is True
            assert reason == "OK"

    @pytest.mark.asyncio
    async def test_can_make_request_monthly_exceeded(self) -> None:
        """Test can_make_request when monthly limit exceeded."""
        with patch.dict("os.environ", {}, clear=True):
            limiter = FR24RateLimiter()

            async def mock_get(key: str) -> str:
                if "month" in key:
                    return "700000"  # Over 666000 limit
                return "5"

            mock_redis = AsyncMock()
            mock_redis.get = mock_get
            limiter._redis = mock_redis

            can_request, reason = await limiter.can_make_request()

            assert can_request is False
            assert "Monthly credit limit" in reason

    @pytest.mark.asyncio
    async def test_can_make_request_minute_exceeded(self) -> None:
        """Test can_make_request when per-minute limit exceeded."""
        with patch.dict("os.environ", {}, clear=True):
            limiter = FR24RateLimiter()

            call_count = 0

            async def mock_get(key: str) -> str:
                nonlocal call_count
                call_count += 1
                if "minute" in key:
                    return "35"  # Over 30 limit
                if "month" in key:
                    return "1000"
                if "day" in key:
                    return "100"
                if "hour" in key:
                    return "50"
                return "5"

            mock_redis = AsyncMock()
            mock_redis.get = mock_get
            limiter._redis = mock_redis

            can_request, reason = await limiter.can_make_request()

            assert can_request is False
            assert "minute" in reason

    @pytest.mark.asyncio
    async def test_record_rate_limit_error(self) -> None:
        """Test that rate limit errors increase delay."""
        with patch.dict("os.environ", {}, clear=True):
            limiter = FR24RateLimiter()
            initial_delay = limiter.min_delay

            await limiter.record_rate_limit_error()

            assert limiter.min_delay > initial_delay
            assert limiter.min_delay == initial_delay * 1.5

    @pytest.mark.asyncio
    async def test_record_rate_limit_error_max(self) -> None:
        """Test that rate limit delay has a maximum."""
        with patch.dict("os.environ", {}, clear=True):
            limiter = FR24RateLimiter()
            limiter.min_delay = 9.0  # Close to max

            await limiter.record_rate_limit_error()

            assert limiter.min_delay == 10.0  # Should cap at 10

    @pytest.mark.asyncio
    async def test_get_usage_stats(self) -> None:
        """Test getting usage statistics."""
        with patch.dict("os.environ", {}, clear=True):
            limiter = FR24RateLimiter()

            async def mock_get(key: str) -> str:
                if "minute" in key:
                    return "10"
                if "hour" in key:
                    return "100"
                if "day" in key:
                    return "1000"
                if "month" in key:
                    return "10000"
                return "0"

            mock_redis = AsyncMock()
            mock_redis.get = mock_get
            limiter._redis = mock_redis

            stats = await limiter.get_usage_stats()

            assert stats["minute"]["used"] == 10
            assert stats["minute"]["limit"] == 15  # Conservative limit
            assert stats["minute"]["remaining"] == 5
            assert stats["hour"]["used"] == 100
            assert stats["day"]["used"] == 1000
            assert stats["month"]["used"] == 10000
            assert stats["min_delay_seconds"] == 4.5


class TestRateLimitedDecorator:
    """Test rate_limited decorator."""

    @pytest.mark.asyncio
    async def test_decorator_allows_request(self) -> None:
        """Test decorator allows request when under limits."""
        with patch.dict("os.environ", {}, clear=True):
            limiter = FR24RateLimiter()
            limiter.acquire = AsyncMock(return_value=(True, "OK"))

            @rate_limited(limiter)
            async def test_func():
                return "success"

            result = await test_func()

            assert result == "success"
            limiter.acquire.assert_called_once()

    @pytest.mark.asyncio
    async def test_decorator_blocks_request(self) -> None:
        """Test decorator blocks request when over limits."""
        with patch.dict("os.environ", {}, clear=True):
            limiter = FR24RateLimiter()
            limiter.acquire = AsyncMock(return_value=(False, "Rate limited"))

            @rate_limited(limiter)
            async def test_func():
                return "success"

            result = await test_func()

            assert result is None  # Blocked request returns None

    @pytest.mark.asyncio
    async def test_decorator_handles_rate_limit_exception(self) -> None:
        """Test decorator handles 429 exceptions."""
        with patch.dict("os.environ", {}, clear=True):
            limiter = FR24RateLimiter()
            limiter.acquire = AsyncMock(return_value=(True, "OK"))
            limiter.record_rate_limit_error = AsyncMock()

            @rate_limited(limiter)
            async def test_func():
                raise Exception("429 Too Many Requests")

            with pytest.raises(Exception, match="429"):
                await test_func()

            limiter.record_rate_limit_error.assert_called_once()

    @pytest.mark.asyncio
    async def test_decorator_preserves_function_name(self) -> None:
        """Test decorator preserves wrapped function metadata."""
        with patch.dict("os.environ", {}, clear=True):
            limiter = FR24RateLimiter()

            @rate_limited(limiter)
            async def my_special_function():
                """My docstring."""
                return "result"

            assert my_special_function.__name__ == "my_special_function"
            assert my_special_function.__doc__ == "My docstring."

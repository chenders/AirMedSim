"""
FlightRadar24 API Rate Limiter

Manages API requests to prevent hitting rate limits.
Uses a shared Redis namespace to coordinate with phx-helicopter-tracker.
"""

import asyncio
import logging
import random
import time
from datetime import datetime
from functools import wraps
from typing import Any, Callable, Optional

import redis.asyncio as redis

from .data_models import FR24Config

logger = logging.getLogger(__name__)


class FR24RateLimiter:
    """
    Centralized async rate limiter for FR24 API requests.
    Uses shared Redis namespace for coordination across projects.
    """

    def __init__(self, config: Optional[FR24Config] = None):
        self.config = config or FR24Config()
        self._redis: Optional[redis.Redis] = None

        # Rate limits based on FR24 Essential subscription
        # FR24 hard limit is 30 requests/minute - we stay well below
        self.limits = {
            "per_minute": 15,  # Stay 50% below the 30/min hard limit
            "per_hour": 800,  # Conservative hourly limit
            "per_day": 10000,  # Conservative daily limit
            "monthly_credits": self.config.FR24_MONTHLY_CREDIT_LIMIT,
        }

        # Minimum delay between requests
        # 4.5 seconds = ~13 req/min, well under our 15/min soft limit
        # Extra buffer ensures we NEVER hit FR24's 30/min hard limit
        self.min_delay = 4.5
        self.backoff_base = 30.0

        # Shared key prefix with phx-helicopter-tracker
        self.key_prefix = "fr24_shared_rate_limit"

    async def get_redis(self) -> redis.Redis:
        """Get or create Redis connection."""
        if self._redis is None:
            self._redis = redis.from_url(self.config.REDIS_URL, decode_responses=True)
        return self._redis

    async def close(self) -> None:
        """Close Redis connection."""
        if self._redis:
            await self._redis.close()
            self._redis = None

    def _get_redis_key(self, period: str) -> str:
        """Generate Redis key for rate limit tracking."""
        now = datetime.now()
        if period == "minute":
            return f"{self.key_prefix}:minute:{now.strftime('%Y%m%d%H%M')}"
        elif period == "hour":
            return f"{self.key_prefix}:hour:{now.strftime('%Y%m%d%H')}"
        elif period == "day":
            return f"{self.key_prefix}:day:{now.strftime('%Y%m%d')}"
        elif period == "month":
            return f"{self.key_prefix}:month:{now.strftime('%Y%m')}"
        elif period == "last_request":
            return f"{self.key_prefix}:last_request:airmedsim"
        return f"{self.key_prefix}:unknown"

    async def _increment_counter(self, period: str) -> int:
        """Increment and return the counter for a period."""
        r = await self.get_redis()
        key = self._get_redis_key(period)

        # Use pipeline for atomic increment and expire
        pipe = r.pipeline()
        pipe.incr(key)

        # Set expiry based on period
        if period == "minute":
            pipe.expire(key, 60)
        elif period == "hour":
            pipe.expire(key, 3600)
        elif period == "day":
            pipe.expire(key, 86400)
        elif period == "month":
            pipe.expire(key, 86400 * 31)

        results = await pipe.execute()
        return results[0] if results else 1

    async def _get_counter(self, period: str) -> int:
        """Get current counter value for a period."""
        r = await self.get_redis()
        key = self._get_redis_key(period)
        value = await r.get(key)
        return int(value) if value else 0

    async def _wait_if_needed(self) -> None:
        """Wait if minimum delay hasn't passed since last request."""
        r = await self.get_redis()
        last_request_key = self._get_redis_key("last_request")
        last_request = await r.get(last_request_key)

        if last_request:
            elapsed = time.time() - float(last_request)
            if elapsed < self.min_delay:
                sleep_time = self.min_delay - elapsed + random.uniform(0.1, 0.5)
                logger.debug(f"Rate limiter sleeping for {sleep_time:.2f}s")
                await asyncio.sleep(sleep_time)

        # Update last request time
        await r.setex(last_request_key, 60, str(time.time()))

    async def can_make_request(self) -> tuple[bool, str]:
        """
        Check if a request can be made based on rate limits.
        Returns (can_make_request, reason_if_not)
        """
        # Check monthly credits first
        monthly_usage = await self._get_counter("month")
        if monthly_usage >= self.limits["monthly_credits"]:
            return False, (
                f"Monthly credit limit reached "
                f"({monthly_usage}/{self.limits['monthly_credits']})"
            )

        # Check daily limit
        daily_usage = await self._get_counter("day")
        if daily_usage >= self.limits["per_day"]:
            return (
                False,
                f"Daily limit reached ({daily_usage}/{self.limits['per_day']})",
            )

        # Check hourly limit
        hourly_usage = await self._get_counter("hour")
        if hourly_usage >= self.limits["per_hour"]:
            return False, (
                f"Hourly limit reached ({hourly_usage}/{self.limits['per_hour']})"
            )

        # Check per-minute limit
        minute_usage = await self._get_counter("minute")
        if minute_usage >= self.limits["per_minute"]:
            return False, (
                f"Per-minute limit reached ({minute_usage}/{self.limits['per_minute']})"
            )

        return True, "OK"

    async def acquire(self) -> tuple[bool, str]:
        """
        Acquire permission to make a request.
        Waits if needed and increments counters.
        Returns (success, reason).
        """
        can_request, reason = await self.can_make_request()

        if not can_request:
            logger.warning(f"FR24 API rate limit: {reason}")

            # Determine wait time based on the limit hit
            if "minute" in reason:
                wait_time = 60 - datetime.now().second
                logger.info(f"Waiting {wait_time}s for minute limit reset...")
                await asyncio.sleep(wait_time + 1)

                # Recheck after waiting
                can_request, reason = await self.can_make_request()
                if not can_request:
                    logger.error(f"Still rate limited after waiting: {reason}")
                    return False, reason
            else:
                # For hourly/daily/monthly limits, don't wait
                return False, reason

        # Enforce minimum delay between requests
        await self._wait_if_needed()

        # Increment counters
        await self._increment_counter("minute")
        await self._increment_counter("hour")
        await self._increment_counter("day")
        await self._increment_counter("month")

        return True, "OK"

    async def record_rate_limit_error(self) -> None:
        """Record that we hit an unexpected rate limit error."""
        # Increase delay up to 10 seconds
        self.min_delay = min(self.min_delay * 1.5, 10.0)
        logger.warning(f"Rate limit hit - increased min_delay to {self.min_delay}s")

    async def get_usage_stats(self) -> dict[str, Any]:
        """Get current usage statistics."""
        return {
            "minute": {
                "used": await self._get_counter("minute"),
                "limit": self.limits["per_minute"],
                "remaining": max(
                    0, self.limits["per_minute"] - await self._get_counter("minute")
                ),
            },
            "hour": {
                "used": await self._get_counter("hour"),
                "limit": self.limits["per_hour"],
                "remaining": max(
                    0, self.limits["per_hour"] - await self._get_counter("hour")
                ),
            },
            "day": {
                "used": await self._get_counter("day"),
                "limit": self.limits["per_day"],
                "remaining": max(
                    0, self.limits["per_day"] - await self._get_counter("day")
                ),
            },
            "month": {
                "used": await self._get_counter("month"),
                "limit": self.limits["monthly_credits"],
                "remaining": max(
                    0, self.limits["monthly_credits"] - await self._get_counter("month")
                ),
            },
            "min_delay_seconds": self.min_delay,
        }


def rate_limited(
    limiter: FR24RateLimiter,
) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """
    Decorator that handles rate limiting for async FR24 API calls.

    Usage:
        @rate_limited(rate_limiter)
        async def fetch_data():
            ...
    """

    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        @wraps(func)
        async def wrapper(*args: Any, **kwargs: Any) -> Any:
            success, reason = await limiter.acquire()
            if not success:
                logger.error(f"Request blocked by rate limiter: {reason}")
                return None

            try:
                return await func(*args, **kwargs)
            except Exception as e:
                if "429" in str(e) or "rate" in str(e).lower():
                    await limiter.record_rate_limit_error()
                raise

        return wrapper

    return decorator

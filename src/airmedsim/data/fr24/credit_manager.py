"""
FlightRadar24 API Credit Manager

Tracks API credit usage and provides alerts when approaching limits.
Uses shared Redis namespace for coordination with phx-helicopter-tracker.
"""

import logging
from datetime import datetime
from typing import Any, Optional

import redis.asyncio as redis

from .data_models import CreditUsageStats, FR24Config

logger = logging.getLogger(__name__)


class CreditManager:
    """Manages FR24 API credit usage and tracking."""

    # Credit costs per endpoint type
    CREDIT_COSTS = {
        "live_positions_light": 5,
        "live_positions_full": 10,
        "historic_positions_light": 50,
        "historic_positions_full": 100,
        "flight_tracks": 20,
        "flights": 10,
        "flight_summary": 10,
    }

    def __init__(self, config: Optional[FR24Config] = None):
        self.config = config or FR24Config()
        self._redis: Optional[redis.Redis] = None
        self.monthly_limit = self.config.FR24_MONTHLY_CREDIT_LIMIT

        # Shared key prefix with phx-helicopter-tracker
        self.key_prefix = "fr24_shared_credits"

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

    def get_credit_cost(self, endpoint_type: str) -> int:
        """Get credit cost for an endpoint type."""
        return self.CREDIT_COSTS.get(endpoint_type, 10)

    async def can_make_request(
        self, endpoint_type: str, count: int = 1
    ) -> tuple[bool, str]:
        """
        Check if we have enough credits for a request.
        Returns (can_make, reason_if_not).
        """
        cost = self.get_credit_cost(endpoint_type) * count
        used = await self.get_monthly_usage()
        remaining = self.monthly_limit - used

        if remaining < cost:
            return False, (
                f"Insufficient credits: need {cost}, have {remaining} "
                f"({used}/{self.monthly_limit} used)"
            )
        return True, f"OK - {remaining} credits remaining"

    async def record_usage(
        self, endpoint_type: str, count: int = 1, source: str = "airmedsim"
    ) -> int:
        """
        Record credit usage for an API call.
        Returns total credits used this month.
        """
        r = await self.get_redis()
        cost = self.get_credit_cost(endpoint_type) * count

        # Get current month/day keys
        month_key = f"{self.key_prefix}:{datetime.now().strftime('%Y-%m')}"
        day_key = f"{self.key_prefix}:{datetime.now().strftime('%Y-%m-%d')}"
        source_key = f"{self.key_prefix}:{source}:{datetime.now().strftime('%Y-%m')}"

        # Use pipeline for atomic operations
        pipe = r.pipeline()
        pipe.incrby(month_key, cost)
        pipe.expire(month_key, 60 * 60 * 24 * 62)  # 62 days
        pipe.incrby(day_key, cost)
        pipe.expire(day_key, 60 * 60 * 24 * 7)  # 7 days
        pipe.incrby(source_key, cost)
        pipe.expire(source_key, 60 * 60 * 24 * 62)  # 62 days

        await pipe.execute()

        # Get total usage and log
        used = await self.get_monthly_usage()
        percentage = (used / self.monthly_limit) * 100

        logger.info(
            f"FR24 API: Used {cost} credits for {endpoint_type}. "
            f"Monthly: {used}/{self.monthly_limit} ({percentage:.1f}%)"
        )

        # Alert if approaching limits
        await self._check_and_alert(used, percentage)

        return used

    async def _check_and_alert(self, used: int, percentage: float) -> None:
        """Check usage thresholds and log alerts."""
        if percentage >= 95:
            logger.error(f"FR24 API: CRITICAL - Credit usage at {percentage:.1f}%")
        elif percentage >= 85:
            logger.warning(f"FR24 API: WARNING - Credit usage at {percentage:.1f}%")
        elif percentage >= 70:
            logger.info(f"FR24 API: INFO - Credit usage at {percentage:.1f}%")

    async def get_monthly_usage(self) -> int:
        """Get current month's total credit usage."""
        r = await self.get_redis()
        month_key = f"{self.key_prefix}:{datetime.now().strftime('%Y-%m')}"
        usage = await r.get(month_key)
        return int(usage) if usage else 0

    async def get_daily_usage(self) -> int:
        """Get today's credit usage."""
        r = await self.get_redis()
        day_key = f"{self.key_prefix}:{datetime.now().strftime('%Y-%m-%d')}"
        usage = await r.get(day_key)
        return int(usage) if usage else 0

    async def get_source_usage(self, source: str = "airmedsim") -> int:
        """Get credit usage for a specific source this month."""
        r = await self.get_redis()
        source_key = f"{self.key_prefix}:{source}:{datetime.now().strftime('%Y-%m')}"
        usage = await r.get(source_key)
        return int(usage) if usage else 0

    async def get_usage_stats(self) -> CreditUsageStats:
        """Get comprehensive usage statistics."""
        monthly = await self.get_monthly_usage()
        daily = await self.get_daily_usage()

        day_of_month = datetime.now().day
        daily_average = monthly / day_of_month if day_of_month > 0 else 0
        projected_monthly = daily_average * 30

        return CreditUsageStats(
            monthly_used=monthly,
            monthly_limit=self.monthly_limit,
            monthly_remaining=self.monthly_limit - monthly,
            monthly_percentage=(monthly / self.monthly_limit) * 100,
            daily_used=daily,
            daily_average=daily_average,
            projected_monthly=projected_monthly,
        )

    async def get_detailed_stats(self) -> dict[str, Any]:
        """Get detailed usage statistics including per-source breakdown."""
        stats = await self.get_usage_stats()

        # Get per-source usage
        airmedsim_usage = await self.get_source_usage("airmedsim")
        helicopter_usage = await self.get_source_usage("helicopter_tracker")

        return {
            "total": stats.model_dump(),
            "by_source": {
                "airmedsim": airmedsim_usage,
                "helicopter_tracker": helicopter_usage,
            },
            "budget_status": self._get_budget_status(stats.monthly_percentage),
        }

    def _get_budget_status(self, percentage: float) -> str:
        """Get human-readable budget status."""
        if percentage >= 95:
            return "CRITICAL - Near limit, pause operations"
        elif percentage >= 85:
            return "WARNING - Reduce request frequency"
        elif percentage >= 70:
            return "CAUTION - Monitor usage closely"
        elif percentage >= 50:
            return "NORMAL - On track"
        else:
            return "GOOD - Under budget"

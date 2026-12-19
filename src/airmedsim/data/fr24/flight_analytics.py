"""
Flight Analytics Module

Analyzes FR24 flight position data to derive:
- Speed profiles by flight phase (climb, cruise, descent)
- Climb/descent rates
- Route efficiency (actual vs great circle distance)
- Phase timing estimates

These metrics calibrate the AirMedSim simulation parameters.
"""

import logging
import math
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Optional

logger = logging.getLogger(__name__)


class FlightPhase(str, Enum):
    """Flight phase classification."""

    GROUND = "ground"
    CLIMB = "climb"
    CRUISE = "cruise"
    DESCENT = "descent"
    UNKNOWN = "unknown"


@dataclass
class PhaseSegment:
    """A segment of flight in a specific phase."""

    phase: FlightPhase
    start_time: datetime
    end_time: datetime
    positions: list[dict[str, Any]] = field(default_factory=list)

    @property
    def duration_minutes(self) -> float:
        """Duration of this segment in minutes."""
        return (self.end_time - self.start_time).total_seconds() / 60

    @property
    def avg_speed_kts(self) -> Optional[float]:
        """Average ground speed during this segment."""
        speeds = [
            p["ground_speed_kts"]
            for p in self.positions
            if p.get("ground_speed_kts") is not None
        ]
        return sum(speeds) / len(speeds) if speeds else None

    @property
    def avg_vertical_rate_fpm(self) -> Optional[float]:
        """Average vertical rate during this segment."""
        rates = [
            p["vertical_speed_fpm"]
            for p in self.positions
            if p.get("vertical_speed_fpm") is not None
        ]
        return sum(rates) / len(rates) if rates else None


@dataclass
class FlightMetrics:
    """Derived metrics for a single flight."""

    flight_log_id: int
    n_number: str
    aircraft_type: Optional[str] = None

    # Speed metrics
    avg_cruise_speed_kts: Optional[float] = None
    max_cruise_speed_kts: Optional[float] = None
    min_cruise_speed_kts: Optional[float] = None

    # Climb/descent rates
    avg_climb_rate_fpm: Optional[float] = None
    avg_descent_rate_fpm: Optional[float] = None
    max_climb_rate_fpm: Optional[float] = None
    max_descent_rate_fpm: Optional[float] = None

    # Phase timing
    climb_duration_minutes: float = 0.0
    cruise_duration_minutes: float = 0.0
    descent_duration_minutes: float = 0.0
    ground_duration_minutes: float = 0.0

    # Route efficiency
    great_circle_distance_nm: Optional[float] = None
    actual_distance_nm: Optional[float] = None
    route_efficiency_ratio: Optional[float] = None

    # Altitude
    cruise_altitude_ft: Optional[float] = None

    # Quality
    position_count: int = 0
    data_quality_score: float = 0.0


def haversine_nm(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate great circle distance between two points in nautical miles.

    Uses the haversine formula for accurate geodetic distance.
    """
    R = 3440.065  # Earth's radius in nautical miles

    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon / 2) ** 2
    )
    c = 2 * math.asin(math.sqrt(a))

    return R * c


def classify_phase(
    vertical_speed_fpm: Optional[float],
    ground_speed_kts: Optional[float],
    altitude_ft: Optional[float],
    on_ground: bool = False,
    climb_threshold_fpm: float = 300,
    descent_threshold_fpm: float = -300,
    ground_speed_threshold_kts: float = 30,
) -> FlightPhase:
    """
    Classify a position into a flight phase.

    Args:
        vertical_speed_fpm: Vertical speed in feet per minute
        ground_speed_kts: Ground speed in knots
        altitude_ft: Altitude in feet
        on_ground: Whether the aircraft is on the ground
        climb_threshold_fpm: Vertical speed threshold for climb
        descent_threshold_fpm: Vertical speed threshold for descent
        ground_speed_threshold_kts: Speed threshold for ground operations

    Returns:
        FlightPhase classification
    """
    # Ground phase
    if on_ground:
        return FlightPhase.GROUND

    if ground_speed_kts is not None and ground_speed_kts < ground_speed_threshold_kts:
        return FlightPhase.GROUND

    # Altitude-based ground detection (helicopters may not have on_ground flag)
    if altitude_ft is not None and altitude_ft < 100:
        return FlightPhase.GROUND

    # Vertical speed-based classification
    if vertical_speed_fpm is not None:
        if vertical_speed_fpm > climb_threshold_fpm:
            return FlightPhase.CLIMB
        elif vertical_speed_fpm < descent_threshold_fpm:
            return FlightPhase.DESCENT
        else:
            return FlightPhase.CRUISE

    return FlightPhase.UNKNOWN


def segment_flight(positions: list[dict[str, Any]]) -> list[PhaseSegment]:
    """
    Segment a flight into phases based on position data.

    Args:
        positions: List of position dictionaries sorted by timestamp

    Returns:
        List of PhaseSegment objects
    """
    if not positions:
        return []

    segments: list[PhaseSegment] = []
    current_phase: Optional[FlightPhase] = None
    current_positions: list[dict[str, Any]] = []
    segment_start: Optional[datetime] = None

    for pos in positions:
        phase = classify_phase(
            vertical_speed_fpm=pos.get("vertical_speed_fpm"),
            ground_speed_kts=pos.get("ground_speed_kts"),
            altitude_ft=pos.get("altitude_ft"),
            on_ground=pos.get("on_ground", False),
        )

        timestamp = pos.get("timestamp")
        if not timestamp:
            continue

        if current_phase is None:
            # First position
            current_phase = phase
            current_positions = [pos]
            segment_start = timestamp
        elif phase == current_phase:
            # Same phase, continue segment
            current_positions.append(pos)
        else:
            # Phase change, save current segment
            if segment_start and current_positions:
                segments.append(
                    PhaseSegment(
                        phase=current_phase,
                        start_time=segment_start,
                        end_time=timestamp,
                        positions=current_positions.copy(),
                    )
                )
            # Start new segment
            current_phase = phase
            current_positions = [pos]
            segment_start = timestamp

    # Save final segment
    if current_phase and segment_start and current_positions:
        last_timestamp = current_positions[-1].get("timestamp", segment_start)
        segments.append(
            PhaseSegment(
                phase=current_phase,
                start_time=segment_start,
                end_time=last_timestamp,
                positions=current_positions,
            )
        )

    return segments


def calculate_actual_distance(positions: list[dict[str, Any]]) -> float:
    """
    Calculate actual distance flown from position sequence.

    Args:
        positions: List of position dictionaries with lat/lon

    Returns:
        Distance in nautical miles
    """
    if len(positions) < 2:
        return 0.0

    total_distance = 0.0
    prev_pos = positions[0]

    for pos in positions[1:]:
        lat1 = prev_pos.get("latitude")
        lon1 = prev_pos.get("longitude")
        lat2 = pos.get("latitude")
        lon2 = pos.get("longitude")

        if all(v is not None for v in [lat1, lon1, lat2, lon2]):
            total_distance += haversine_nm(lat1, lon1, lat2, lon2)

        prev_pos = pos

    return total_distance


def analyze_flight(
    flight_log: dict[str, Any],
    positions: list[dict[str, Any]],
    aircraft_info: Optional[dict[str, Any]] = None,
) -> FlightMetrics:
    """
    Analyze a single flight and extract metrics.

    Args:
        flight_log: Flight log record with summary data
        positions: List of position records for this flight
        aircraft_info: Optional aircraft fleet info (type, etc.)

    Returns:
        FlightMetrics object with derived statistics
    """
    metrics = FlightMetrics(
        flight_log_id=flight_log.get("id", 0),
        n_number=flight_log.get("n_number", ""),
        position_count=len(positions),
    )

    if aircraft_info:
        metrics.aircraft_type = aircraft_info.get("aircraft_type")

    if not positions:
        return metrics

    # Sort positions by timestamp
    sorted_positions = sorted(
        positions, key=lambda p: p.get("timestamp") or datetime.min
    )

    # Segment flight into phases
    segments = segment_flight(sorted_positions)

    # Aggregate by phase
    cruise_speeds: list[float] = []
    climb_rates: list[float] = []
    descent_rates: list[float] = []
    cruise_altitudes: list[float] = []

    for segment in segments:
        if segment.phase == FlightPhase.CRUISE:
            metrics.cruise_duration_minutes += segment.duration_minutes
            for pos in segment.positions:
                if pos.get("ground_speed_kts"):
                    cruise_speeds.append(pos["ground_speed_kts"])
                if pos.get("altitude_ft"):
                    cruise_altitudes.append(pos["altitude_ft"])

        elif segment.phase == FlightPhase.CLIMB:
            metrics.climb_duration_minutes += segment.duration_minutes
            for pos in segment.positions:
                if pos.get("vertical_speed_fpm"):
                    climb_rates.append(pos["vertical_speed_fpm"])

        elif segment.phase == FlightPhase.DESCENT:
            metrics.descent_duration_minutes += segment.duration_minutes
            for pos in segment.positions:
                if pos.get("vertical_speed_fpm"):
                    descent_rates.append(abs(pos["vertical_speed_fpm"]))

        elif segment.phase == FlightPhase.GROUND:
            metrics.ground_duration_minutes += segment.duration_minutes

    # Calculate cruise speed statistics
    if cruise_speeds:
        metrics.avg_cruise_speed_kts = sum(cruise_speeds) / len(cruise_speeds)
        metrics.max_cruise_speed_kts = max(cruise_speeds)
        metrics.min_cruise_speed_kts = min(cruise_speeds)

    # Calculate climb/descent rates
    if climb_rates:
        metrics.avg_climb_rate_fpm = sum(climb_rates) / len(climb_rates)
        metrics.max_climb_rate_fpm = max(climb_rates)

    if descent_rates:
        metrics.avg_descent_rate_fpm = sum(descent_rates) / len(descent_rates)
        metrics.max_descent_rate_fpm = max(descent_rates)

    # Calculate cruise altitude
    if cruise_altitudes:
        metrics.cruise_altitude_ft = sum(cruise_altitudes) / len(cruise_altitudes)

    # Calculate route efficiency
    first_pos = sorted_positions[0]
    last_pos = sorted_positions[-1]

    lat1 = first_pos.get("latitude")
    lon1 = first_pos.get("longitude")
    lat2 = last_pos.get("latitude")
    lon2 = last_pos.get("longitude")

    if all(v is not None for v in [lat1, lon1, lat2, lon2]):
        metrics.great_circle_distance_nm = haversine_nm(lat1, lon1, lat2, lon2)

    metrics.actual_distance_nm = calculate_actual_distance(sorted_positions)

    # Only calculate efficiency if great circle > 1nm (avoid division issues)
    if metrics.great_circle_distance_nm and metrics.great_circle_distance_nm > 1:
        metrics.route_efficiency_ratio = (
            metrics.actual_distance_nm / metrics.great_circle_distance_nm
        )

    # Data quality score (0-1 based on completeness)
    quality_checks = [
        metrics.avg_cruise_speed_kts is not None,
        metrics.avg_climb_rate_fpm is not None,
        metrics.avg_descent_rate_fpm is not None,
        metrics.route_efficiency_ratio is not None,
        metrics.position_count >= 10,
    ]
    metrics.data_quality_score = sum(quality_checks) / len(quality_checks)

    return metrics


@dataclass
class AggregateStatistics:
    """Aggregate statistics across multiple flights."""

    flight_count: int = 0
    position_count: int = 0

    # Speed distributions
    cruise_speed_mean: Optional[float] = None
    cruise_speed_std: Optional[float] = None
    cruise_speed_min: Optional[float] = None
    cruise_speed_max: Optional[float] = None

    # Climb rate distributions
    climb_rate_mean: Optional[float] = None
    climb_rate_std: Optional[float] = None
    climb_rate_min: Optional[float] = None
    climb_rate_max: Optional[float] = None

    # Descent rate distributions
    descent_rate_mean: Optional[float] = None
    descent_rate_std: Optional[float] = None
    descent_rate_min: Optional[float] = None
    descent_rate_max: Optional[float] = None

    # Phase timing distributions
    climb_duration_mean: Optional[float] = None
    cruise_duration_mean: Optional[float] = None
    descent_duration_mean: Optional[float] = None

    # Route efficiency
    route_efficiency_mean: Optional[float] = None
    route_efficiency_std: Optional[float] = None

    # Cruise altitude
    cruise_altitude_mean: Optional[float] = None


def calculate_std(values: list[float], mean: float) -> float:
    """Calculate standard deviation."""
    if len(values) < 2:
        return 0.0
    variance = sum((x - mean) ** 2 for x in values) / (len(values) - 1)
    return math.sqrt(variance)


def aggregate_statistics(metrics_list: list[FlightMetrics]) -> AggregateStatistics:
    """
    Aggregate metrics across multiple flights.

    Args:
        metrics_list: List of FlightMetrics from individual flights

    Returns:
        AggregateStatistics with mean/std for each metric
    """
    stats = AggregateStatistics(
        flight_count=len(metrics_list),
        position_count=sum(m.position_count for m in metrics_list),
    )

    if not metrics_list:
        return stats

    # Collect valid values
    cruise_speeds = [
        m.avg_cruise_speed_kts for m in metrics_list if m.avg_cruise_speed_kts
    ]
    climb_rates = [m.avg_climb_rate_fpm for m in metrics_list if m.avg_climb_rate_fpm]
    descent_rates = [
        m.avg_descent_rate_fpm for m in metrics_list if m.avg_descent_rate_fpm
    ]
    efficiencies = [
        m.route_efficiency_ratio for m in metrics_list if m.route_efficiency_ratio
    ]
    cruise_alts = [m.cruise_altitude_ft for m in metrics_list if m.cruise_altitude_ft]

    climb_durations = [
        m.climb_duration_minutes for m in metrics_list if m.climb_duration_minutes > 0
    ]
    cruise_durations = [
        m.cruise_duration_minutes for m in metrics_list if m.cruise_duration_minutes > 0
    ]
    descent_durations = [
        m.descent_duration_minutes
        for m in metrics_list
        if m.descent_duration_minutes > 0
    ]

    # Cruise speed
    if cruise_speeds:
        stats.cruise_speed_mean = sum(cruise_speeds) / len(cruise_speeds)
        stats.cruise_speed_std = calculate_std(cruise_speeds, stats.cruise_speed_mean)
        stats.cruise_speed_min = min(cruise_speeds)
        stats.cruise_speed_max = max(cruise_speeds)

    # Climb rate
    if climb_rates:
        stats.climb_rate_mean = sum(climb_rates) / len(climb_rates)
        stats.climb_rate_std = calculate_std(climb_rates, stats.climb_rate_mean)
        stats.climb_rate_min = min(climb_rates)
        stats.climb_rate_max = max(climb_rates)

    # Descent rate
    if descent_rates:
        stats.descent_rate_mean = sum(descent_rates) / len(descent_rates)
        stats.descent_rate_std = calculate_std(descent_rates, stats.descent_rate_mean)
        stats.descent_rate_min = min(descent_rates)
        stats.descent_rate_max = max(descent_rates)

    # Phase timing
    if climb_durations:
        stats.climb_duration_mean = sum(climb_durations) / len(climb_durations)
    if cruise_durations:
        stats.cruise_duration_mean = sum(cruise_durations) / len(cruise_durations)
    if descent_durations:
        stats.descent_duration_mean = sum(descent_durations) / len(descent_durations)

    # Route efficiency
    if efficiencies:
        stats.route_efficiency_mean = sum(efficiencies) / len(efficiencies)
        stats.route_efficiency_std = calculate_std(
            efficiencies, stats.route_efficiency_mean
        )

    # Cruise altitude
    if cruise_alts:
        stats.cruise_altitude_mean = sum(cruise_alts) / len(cruise_alts)

    return stats

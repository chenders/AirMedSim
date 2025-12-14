#!/usr/bin/env python3
"""
Analyze FR24 flight data to derive simulation parameters.

Processes existing flight position data to calculate:
- Speed profiles by aircraft type (helicopter vs fixed-wing)
- Climb/descent rate distributions
- Phase timing (climb, cruise, descent durations)
- Route efficiency (actual vs great circle distance)

Usage:
    poetry run python scripts/fr24_analyze_flights.py
    poetry run python scripts/fr24_analyze_flights.py --limit 100
    poetry run python scripts/fr24_analyze_flights.py --csv output/flight_metrics.csv
    poetry run python scripts/fr24_analyze_flights.py --by-type
"""

import argparse
import asyncio
import csv
import logging
import os
import sys
from collections import defaultdict
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root / "src"))

from airmedsim.data.database import AirMedSimDatabase
from airmedsim.data.fr24.flight_analytics import (
    AggregateStatistics,
    FlightMetrics,
    aggregate_statistics,
    analyze_flight,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def classify_aircraft_type(
    aircraft_type: str | None, make: str | None, model: str | None
) -> str:
    """
    Classify aircraft as helicopter or fixed-wing.

    Args:
        aircraft_type: Aircraft type from fleet data
        make: Aircraft manufacturer
        model: Aircraft model

    Returns:
        'helicopter' or 'fixed-wing'
    """
    if aircraft_type:
        aircraft_type_lower = aircraft_type.lower()
        if "helicopter" in aircraft_type_lower or "rotor" in aircraft_type_lower:
            return "helicopter"
        if "fixed" in aircraft_type_lower or "wing" in aircraft_type_lower:
            return "fixed-wing"

    # Check make/model for helicopter keywords
    combined = f"{make or ''} {model or ''}".lower()
    helicopter_keywords = [
        "h125",
        "h130",
        "h135",
        "h145",
        "ec135",
        "ec145",
        "as350",
        "as365",
        "bell",
        "sikorsky",
        "md",
        "a109",
        "aw139",
        "aw109",
        "206",
        "407",
        "429",
        "412",
    ]
    for keyword in helicopter_keywords:
        if keyword in combined:
            return "helicopter"

    # Check for fixed-wing keywords
    fixed_wing_keywords = [
        "pc-12",
        "pc12",
        "king air",
        "kingair",
        "citation",
        "learjet",
        "pilatus",
        "beech",
        "cessna",
        "piper",
    ]
    for keyword in fixed_wing_keywords:
        if keyword in combined:
            return "fixed-wing"

    return "unknown"


def format_stat(value: float | None, decimals: int = 1) -> str:
    """Format a statistic value or return 'N/A'."""
    if value is None:
        return "N/A"
    return f"{value:.{decimals}f}"


def print_statistics(stats: AggregateStatistics, label: str = "") -> None:
    """Print formatted statistics."""
    print(f"\n{'=' * 60}")
    if label:
        print(f"  {label}")
        print(f"{'=' * 60}")

    print(f"  Flights analyzed: {stats.flight_count}")
    print(f"  Total positions: {stats.position_count:,}")

    print("\n  Speed Profile:")
    if stats.cruise_speed_mean:
        print(
            f"    Cruise speed: {format_stat(stats.cruise_speed_mean)} "
            f"± {format_stat(stats.cruise_speed_std)} kts"
        )
        print(
            f"    (range: {format_stat(stats.cruise_speed_min)} - "
            f"{format_stat(stats.cruise_speed_max)} kts)"
        )
    else:
        print("    Cruise speed: N/A")

    print("\n  Climb/Descent Rates:")
    if stats.climb_rate_mean:
        print(
            f"    Climb rate: {format_stat(stats.climb_rate_mean, 0)} "
            f"± {format_stat(stats.climb_rate_std, 0)} ft/min"
        )
    else:
        print("    Climb rate: N/A")

    if stats.descent_rate_mean:
        print(
            f"    Descent rate: {format_stat(stats.descent_rate_mean, 0)} "
            f"± {format_stat(stats.descent_rate_std, 0)} ft/min"
        )
    else:
        print("    Descent rate: N/A")

    print("\n  Phase Timing (average):")
    print(f"    Climb: {format_stat(stats.climb_duration_mean)} min")
    print(f"    Cruise: {format_stat(stats.cruise_duration_mean)} min")
    print(f"    Descent: {format_stat(stats.descent_duration_mean)} min")

    print("\n  Route Efficiency:")
    if stats.route_efficiency_mean:
        overhead = (stats.route_efficiency_mean - 1) * 100
        print(
            f"    Efficiency ratio: {format_stat(stats.route_efficiency_mean, 2)} "
            f"({format_stat(overhead, 1)}% overhead)"
        )
    else:
        print("    Efficiency ratio: N/A")

    if stats.cruise_altitude_mean:
        print(f"\n  Cruise Altitude: {format_stat(stats.cruise_altitude_mean, 0)} ft")


def export_metrics_csv(
    metrics_list: list[FlightMetrics], output_path: Path
) -> None:
    """Export individual flight metrics to CSV."""
    if not metrics_list:
        logger.warning("No metrics to export")
        return

    output_path.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = [
        "flight_log_id",
        "n_number",
        "aircraft_type",
        "avg_cruise_speed_kts",
        "max_cruise_speed_kts",
        "min_cruise_speed_kts",
        "avg_climb_rate_fpm",
        "avg_descent_rate_fpm",
        "climb_duration_minutes",
        "cruise_duration_minutes",
        "descent_duration_minutes",
        "great_circle_distance_nm",
        "actual_distance_nm",
        "route_efficiency_ratio",
        "cruise_altitude_ft",
        "position_count",
        "data_quality_score",
    ]

    with open(output_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        for m in metrics_list:
            writer.writerow(
                {
                    "flight_log_id": m.flight_log_id,
                    "n_number": m.n_number,
                    "aircraft_type": m.aircraft_type or "unknown",
                    "avg_cruise_speed_kts": m.avg_cruise_speed_kts,
                    "max_cruise_speed_kts": m.max_cruise_speed_kts,
                    "min_cruise_speed_kts": m.min_cruise_speed_kts,
                    "avg_climb_rate_fpm": m.avg_climb_rate_fpm,
                    "avg_descent_rate_fpm": m.avg_descent_rate_fpm,
                    "climb_duration_minutes": m.climb_duration_minutes,
                    "cruise_duration_minutes": m.cruise_duration_minutes,
                    "descent_duration_minutes": m.descent_duration_minutes,
                    "great_circle_distance_nm": m.great_circle_distance_nm,
                    "actual_distance_nm": m.actual_distance_nm,
                    "route_efficiency_ratio": m.route_efficiency_ratio,
                    "cruise_altitude_ft": m.cruise_altitude_ft,
                    "position_count": m.position_count,
                    "data_quality_score": m.data_quality_score,
                }
            )

    logger.info(f"Exported {len(metrics_list)} flight metrics to {output_path}")


def export_summary_csv(
    stats_by_type: dict[str, AggregateStatistics], output_path: Path
) -> None:
    """Export aggregate statistics by type to CSV."""
    output_path.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = [
        "aircraft_type",
        "flight_count",
        "position_count",
        "cruise_speed_mean",
        "cruise_speed_std",
        "climb_rate_mean",
        "climb_rate_std",
        "descent_rate_mean",
        "descent_rate_std",
        "climb_duration_mean",
        "cruise_duration_mean",
        "descent_duration_mean",
        "route_efficiency_mean",
        "cruise_altitude_mean",
    ]

    with open(output_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        for aircraft_type, stats in stats_by_type.items():
            writer.writerow(
                {
                    "aircraft_type": aircraft_type,
                    "flight_count": stats.flight_count,
                    "position_count": stats.position_count,
                    "cruise_speed_mean": stats.cruise_speed_mean,
                    "cruise_speed_std": stats.cruise_speed_std,
                    "climb_rate_mean": stats.climb_rate_mean,
                    "climb_rate_std": stats.climb_rate_std,
                    "descent_rate_mean": stats.descent_rate_mean,
                    "descent_rate_std": stats.descent_rate_std,
                    "climb_duration_mean": stats.climb_duration_mean,
                    "cruise_duration_mean": stats.cruise_duration_mean,
                    "descent_duration_mean": stats.descent_duration_mean,
                    "route_efficiency_mean": stats.route_efficiency_mean,
                    "cruise_altitude_mean": stats.cruise_altitude_mean,
                }
            )

    logger.info(f"Exported summary statistics to {output_path}")


async def run_analysis(
    database_url: str | None,
    limit: int | None,
    by_type: bool,
    csv_output: Path | None,
    min_positions: int,
) -> None:
    """
    Run flight analysis.

    Args:
        database_url: Database connection URL
        limit: Maximum number of flights to analyze
        by_type: Break down statistics by aircraft type
        csv_output: Path for CSV output
        min_positions: Minimum positions required per flight
    """
    db = AirMedSimDatabase(database_url)

    try:
        # Get all flight logs
        logger.info("Loading flight logs...")
        flight_logs = await db.fr24.get_all_flight_logs(
            min_positions=min_positions, limit=limit
        )

        if not flight_logs:
            logger.warning("No flight logs found with sufficient position data")
            return

        logger.info(f"Found {len(flight_logs)} flights to analyze")

        # Analyze each flight
        all_metrics: list[FlightMetrics] = []
        metrics_by_type: dict[str, list[FlightMetrics]] = defaultdict(list)

        for i, flight_log in enumerate(flight_logs):
            flight_id = flight_log["id"]

            # Get positions for this flight
            positions = await db.fr24.get_flight_positions(flight_id)

            if not positions:
                continue

            # Analyze the flight
            metrics = analyze_flight(
                flight_log=flight_log,
                positions=positions,
                aircraft_info={
                    "aircraft_type": flight_log.get("aircraft_type"),
                    "make": flight_log.get("make"),
                    "model": flight_log.get("model"),
                },
            )

            # Classify aircraft type
            aircraft_type = classify_aircraft_type(
                flight_log.get("aircraft_type"),
                flight_log.get("make"),
                flight_log.get("model"),
            )
            metrics.aircraft_type = aircraft_type

            all_metrics.append(metrics)
            metrics_by_type[aircraft_type].append(metrics)

            if (i + 1) % 10 == 0:
                logger.info(f"Analyzed {i + 1}/{len(flight_logs)} flights...")

        logger.info(f"Analysis complete: {len(all_metrics)} flights processed")

        # Print overall statistics
        print("\n" + "=" * 60)
        print("  AIR AMBULANCE FLIGHT PROFILE ANALYSIS")
        print("=" * 60)

        overall_stats = aggregate_statistics(all_metrics)
        print_statistics(overall_stats, "Overall Statistics")

        # Print statistics by aircraft type
        if by_type:
            for aircraft_type in ["helicopter", "fixed-wing", "unknown"]:
                if aircraft_type in metrics_by_type:
                    type_metrics = metrics_by_type[aircraft_type]
                    type_stats = aggregate_statistics(type_metrics)
                    print_statistics(
                        type_stats, f"{aircraft_type.title()} Aircraft"
                    )

        # Export CSV if requested
        if csv_output:
            export_metrics_csv(all_metrics, csv_output)

            # Also export summary
            summary_path = csv_output.parent / f"{csv_output.stem}_summary.csv"
            stats_by_type = {
                k: aggregate_statistics(v) for k, v in metrics_by_type.items()
            }
            stats_by_type["overall"] = overall_stats
            export_summary_csv(stats_by_type, summary_path)

        # Print simulation config recommendations
        print("\n" + "=" * 60)
        print("  SIMULATION CONFIG RECOMMENDATIONS")
        print("=" * 60)

        for aircraft_type in ["helicopter", "fixed-wing"]:
            if aircraft_type in metrics_by_type:
                type_stats = aggregate_statistics(metrics_by_type[aircraft_type])
                print(f"\n  {aircraft_type.title()}:")

                if type_stats.cruise_speed_mean:
                    print(
                        f"    cruise_speed_kts: {type_stats.cruise_speed_mean:.0f}"
                    )
                if type_stats.climb_rate_mean:
                    print(
                        f"    climb_rate_fpm: {type_stats.climb_rate_mean:.0f}"
                    )
                if type_stats.descent_rate_mean:
                    print(
                        f"    descent_rate_fpm: {type_stats.descent_rate_mean:.0f}"
                    )
                if type_stats.cruise_altitude_mean:
                    print(
                        f"    cruise_altitude_agl: {type_stats.cruise_altitude_mean:.0f}"
                    )
                if type_stats.route_efficiency_mean:
                    print(
                        f"    route_efficiency_factor: {type_stats.route_efficiency_mean:.2f}"
                    )

    finally:
        await db.close()


def main() -> None:
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Analyze FR24 flight data for simulation calibration"
    )
    parser.add_argument(
        "--database-url",
        type=str,
        default=os.environ.get("DATABASE_URL"),
        help="Database URL (default: DATABASE_URL env var)",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Maximum number of flights to analyze",
    )
    parser.add_argument(
        "--by-type",
        action="store_true",
        help="Break down statistics by aircraft type",
    )
    parser.add_argument(
        "--csv",
        type=Path,
        default=None,
        help="Export metrics to CSV file",
    )
    parser.add_argument(
        "--min-positions",
        type=int,
        default=10,
        help="Minimum positions required per flight (default: 10)",
    )

    args = parser.parse_args()

    if not args.database_url:
        logger.error("DATABASE_URL not set. Use --database-url or set env var.")
        sys.exit(1)

    asyncio.run(
        run_analysis(
            database_url=args.database_url,
            limit=args.limit,
            by_type=args.by_type,
            csv_output=args.csv,
            min_positions=args.min_positions,
        )
    )


if __name__ == "__main__":
    main()

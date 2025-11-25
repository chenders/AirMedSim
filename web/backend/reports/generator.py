"""
PDF Report Generator for AirMedSim simulation results.

Generates professional PDF reports with KPIs, charts, and recommendations.
"""

import io
import base64
from enum import Enum
from pathlib import Path
from datetime import datetime
from typing import Any

import matplotlib

matplotlib.use("Agg")  # Non-interactive backend for server-side rendering
import matplotlib.pyplot as plt
import numpy as np
from jinja2 import Environment, FileSystemLoader
from weasyprint import HTML, CSS


class ReportType(str, Enum):
    """Available report types."""

    EXECUTIVE = "executive"
    DETAILED = "detailed"
    COMPARISON = "comparison"


class ReportGenerator:
    """
    Generates PDF reports from simulation results.

    Supports three report types:
    - Executive: High-level summary with key metrics and recommendations
    - Detailed: Comprehensive analysis with all transfers and breakdowns
    - Comparison: Side-by-side comparison of multiple simulation runs
    """

    def __init__(self):
        """Initialize the report generator with Jinja2 templates."""
        template_dir = Path(__file__).parent / "templates"
        self.env = Environment(loader=FileSystemLoader(template_dir), autoescape=True)
        # Register custom filters
        self.env.filters["format_currency"] = self._format_currency
        self.env.filters["format_duration"] = self._format_duration
        self.env.filters["format_percent"] = self._format_percent
        self.env.filters["format_number"] = self._format_number

    @staticmethod
    def _format_currency(value: float | None) -> str:
        """Format value as USD currency."""
        if value is None:
            return "N/A"
        return f"${value:,.0f}"

    @staticmethod
    def _format_duration(hours: float | None) -> str:
        """Format hours as human-readable duration."""
        if hours is None:
            return "N/A"
        if hours < 1:
            return f"{hours * 60:.0f} min"
        h = int(hours)
        m = int((hours - h) * 60)
        if m == 0:
            return f"{h}h"
        return f"{h}h {m}m"

    @staticmethod
    def _format_percent(value: float | None) -> str:
        """Format value as percentage."""
        if value is None:
            return "N/A"
        return f"{value:.1f}%"

    @staticmethod
    def _format_number(value: float | None, decimals: int = 0) -> str:
        """Format number with thousands separator."""
        if value is None:
            return "N/A"
        if decimals == 0:
            return f"{value:,.0f}"
        return f"{value:,.{decimals}f}"

    def _generate_timing_chart(self, kpis: dict[str, Any]) -> str:
        """Generate timing breakdown bar chart as base64 image."""
        timing = kpis.get("timing", {})

        categories = ["Wait Time", "Transport Time", "Total Time"]
        avg_values = [
            timing.get("avg_wait_time_hours", 0),
            timing.get("avg_transport_time_hours", 0),
            timing.get("avg_wait_time_hours", 0)
            + timing.get("avg_transport_time_hours", 0),
        ]
        median_values = [
            timing.get("median_wait_time_hours", 0),
            timing.get("median_transport_time_hours", 0),
            timing.get("median_wait_time_hours", 0)
            + timing.get("median_transport_time_hours", 0),
        ]

        x = np.arange(len(categories))
        width = 0.35

        fig, ax = plt.subplots(figsize=(8, 4))
        bars1 = ax.bar(
            x - width / 2, avg_values, width, label="Average", color="#3b82f6"
        )
        bars2 = ax.bar(
            x + width / 2, median_values, width, label="Median", color="#22c55e"
        )

        ax.set_ylabel("Hours")
        ax.set_title("Transfer Timing Breakdown")
        ax.set_xticks(x)
        ax.set_xticklabels(categories)
        ax.legend()
        ax.set_ylim(0, max(avg_values + median_values) * 1.2 if avg_values else 10)

        # Add value labels on bars
        for bar in bars1:
            height = bar.get_height()
            ax.annotate(
                f"{height:.1f}h",
                xy=(bar.get_x() + bar.get_width() / 2, height),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=8,
            )
        for bar in bars2:
            height = bar.get_height()
            ax.annotate(
                f"{height:.1f}h",
                xy=(bar.get_x() + bar.get_width() / 2, height),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=8,
            )

        plt.tight_layout()
        return self._fig_to_base64(fig)

    def _generate_priority_chart(self, kpis: dict[str, Any]) -> str:
        """Generate priority distribution pie chart as base64 image."""
        priority = kpis.get("priority_breakdown", {})

        labels = []
        sizes = []
        colors = []
        color_map = {"critical": "#ef4444", "urgent": "#eab308", "stable": "#22c55e"}

        for level, data in priority.items():
            if data.get("count", 0) > 0:
                labels.append(f"{level.capitalize()}\n({data['count']})")
                sizes.append(data["count"])
                colors.append(color_map.get(level, "#6b7280"))

        if not sizes:
            return ""

        fig, ax = plt.subplots(figsize=(6, 4))
        ax.pie(sizes, labels=labels, colors=colors, autopct="%1.1f%%", startangle=90)
        ax.set_title("Transfer Priority Distribution")

        plt.tight_layout()
        return self._fig_to_base64(fig)

    def _generate_utilization_chart(self, kpis: dict[str, Any]) -> str:
        """Generate resource utilization chart as base64 image."""
        utilization = kpis.get("utilization", {})

        resources = ["Ambulances", "Hospitals"]
        values = [
            utilization.get("avg_ambulance_utilization", 0),
            utilization.get("avg_hospital_bed_utilization", 0),
        ]

        fig, ax = plt.subplots(figsize=(6, 4))
        bars = ax.barh(resources, values, color=["#3b82f6", "#8b5cf6"])
        ax.set_xlim(0, 100)
        ax.set_xlabel("Utilization %")
        ax.set_title("Resource Utilization")

        # Add percentage labels
        for bar, val in zip(bars, values):
            ax.text(
                val + 2, bar.get_y() + bar.get_height() / 2, f"{val:.1f}%", va="center"
            )

        plt.tight_layout()
        return self._fig_to_base64(fig)

    def _generate_comparison_chart(self, runs: list[dict]) -> str:
        """Generate comparison bar chart for multiple runs."""
        if not runs:
            return ""

        labels = [
            f"Run #{r['run_id']}\n{r.get('dispatch_strategy', 'N/A')}" for r in runs
        ]
        completion_rates = [r.get("completion_rate", 0) for r in runs]
        avg_wait_times = [r.get("avg_wait_time_hours", 0) for r in runs]

        x = np.arange(len(labels))

        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4))

        # Completion rate chart
        bars1 = ax1.bar(x, completion_rates, color="#22c55e")
        ax1.set_ylabel("Completion Rate %")
        ax1.set_title("Completion Rate by Run")
        ax1.set_xticks(x)
        ax1.set_xticklabels(labels, fontsize=8)
        ax1.set_ylim(0, 100)
        for bar, val in zip(bars1, completion_rates):
            ax1.text(
                bar.get_x() + bar.get_width() / 2,
                val + 1,
                f"{val:.1f}%",
                ha="center",
                va="bottom",
                fontsize=8,
            )

        # Wait time chart
        bars2 = ax2.bar(x, avg_wait_times, color="#3b82f6")
        ax2.set_ylabel("Average Wait Time (hours)")
        ax2.set_title("Average Wait Time by Run")
        ax2.set_xticks(x)
        ax2.set_xticklabels(labels, fontsize=8)
        for bar, val in zip(bars2, avg_wait_times):
            ax2.text(
                bar.get_x() + bar.get_width() / 2,
                val + 0.1,
                f"{val:.1f}h",
                ha="center",
                va="bottom",
                fontsize=8,
            )

        plt.tight_layout()
        return self._fig_to_base64(fig)

    @staticmethod
    def _fig_to_base64(fig) -> str:
        """Convert matplotlib figure to base64 encoded PNG."""
        buf = io.BytesIO()
        fig.savefig(
            buf,
            format="png",
            dpi=150,
            bbox_inches="tight",
            facecolor="white",
            edgecolor="none",
        )
        plt.close(fig)
        buf.seek(0)
        return base64.b64encode(buf.read()).decode("utf-8")

    def _generate_recommendations(self, kpis: dict) -> list[dict]:
        """Generate recommendations based on KPIs."""
        recommendations = []

        summary = kpis.get("summary", {})
        timing = kpis.get("timing", {})
        utilization = kpis.get("utilization", {})

        # Check completion rate
        completion_rate = summary.get("completion_rate", 0)
        if completion_rate < 90:
            recommendations.append(
                {
                    "priority": "high",
                    "category": "Capacity",
                    "title": "Low Completion Rate",
                    "description": (
                        f"Only {completion_rate:.1f}% of transfers completed. "
                        "Consider adding more ambulance resources or optimizing "
                        "dispatch strategies."
                    ),
                    "metric": f"{completion_rate:.1f}%",
                }
            )

        # Check wait times
        avg_wait = timing.get("avg_wait_time_hours", 0)
        if avg_wait > 4:
            recommendations.append(
                {
                    "priority": "high",
                    "category": "Timing",
                    "title": "Excessive Wait Times",
                    "description": (
                        f"Average wait time of {avg_wait:.1f} hours exceeds 4-hour "
                        "target. Consider pre-positioning ambulances or improving "
                        "bed availability coordination."
                    ),
                    "metric": f"{avg_wait:.1f}h",
                }
            )
        elif avg_wait > 2:
            recommendations.append(
                {
                    "priority": "medium",
                    "category": "Timing",
                    "title": "Elevated Wait Times",
                    "description": (
                        f"Average wait time of {avg_wait:.1f} hours could be "
                        "improved with better dispatch optimization."
                    ),
                    "metric": f"{avg_wait:.1f}h",
                }
            )

        # Check utilization
        ambulance_util = utilization.get("avg_ambulance_utilization", 0)
        if ambulance_util > 85:
            recommendations.append(
                {
                    "priority": "high",
                    "category": "Resources",
                    "title": "Ambulance Fleet Overutilized",
                    "description": (
                        f"Ambulance utilization at {ambulance_util:.1f}% indicates "
                        "insufficient capacity. Add vehicles or optimize routing."
                    ),
                    "metric": f"{ambulance_util:.1f}%",
                }
            )
        elif ambulance_util < 50:
            recommendations.append(
                {
                    "priority": "low",
                    "category": "Resources",
                    "title": "Ambulance Fleet Underutilized",
                    "description": (
                        f"Ambulance utilization at {ambulance_util:.1f}% suggests "
                        "potential for fleet reduction or service expansion."
                    ),
                    "metric": f"{ambulance_util:.1f}%",
                }
            )

        # P95 analysis
        p95_total = timing.get("p95_total_time_hours", 0)
        if p95_total > 8:
            recommendations.append(
                {
                    "priority": "medium",
                    "category": "Outliers",
                    "title": "Long-Tail Transfer Times",
                    "description": (
                        f"95th percentile total time is {p95_total:.1f} hours. "
                        "Investigate outlier cases for systemic issues."
                    ),
                    "metric": f"{p95_total:.1f}h",
                }
            )

        # If no issues found
        if not recommendations:
            recommendations.append(
                {
                    "priority": "low",
                    "category": "General",
                    "title": "System Performing Well",
                    "description": "Key metrics are within acceptable ranges. Continue monitoring for changes.",
                    "metric": "OK",
                }
            )

        return recommendations

    def generate_executive_report(
        self,
        run_id: int,
        kpis: dict,
        config_name: str,
        dispatch_strategy: str,
        created_at: str,
    ) -> bytes:
        """
        Generate an executive summary PDF report.

        Args:
            run_id: Simulation run ID
            kpis: KPI data from analytics endpoint
            config_name: Configuration name
            dispatch_strategy: Dispatch strategy used
            created_at: Timestamp of simulation run

        Returns:
            PDF file as bytes
        """
        # Generate charts
        timing_chart = self._generate_timing_chart(kpis)
        priority_chart = self._generate_priority_chart(kpis)
        utilization_chart = self._generate_utilization_chart(kpis)

        # Generate recommendations
        recommendations = self._generate_recommendations(kpis)

        # Render template
        template = self.env.get_template("executive_report.html")
        html_content = template.render(
            run_id=run_id,
            config_name=config_name,
            dispatch_strategy=dispatch_strategy,
            created_at=created_at,
            generated_at=datetime.now().strftime("%Y-%m-%d %H:%M"),
            kpis=kpis,
            timing_chart=timing_chart,
            priority_chart=priority_chart,
            utilization_chart=utilization_chart,
            recommendations=recommendations,
        )

        # Generate PDF
        return self._html_to_pdf(html_content)

    def generate_detailed_report(
        self,
        run_id: int,
        kpis: dict,
        transfers: list[dict],
        config_name: str,
        dispatch_strategy: str,
        created_at: str,
    ) -> bytes:
        """
        Generate a detailed analysis PDF report.

        Args:
            run_id: Simulation run ID
            kpis: KPI data from analytics endpoint
            transfers: List of individual transfer records
            config_name: Configuration name
            dispatch_strategy: Dispatch strategy used
            created_at: Timestamp of simulation run

        Returns:
            PDF file as bytes
        """
        # Generate charts
        timing_chart = self._generate_timing_chart(kpis)
        priority_chart = self._generate_priority_chart(kpis)
        utilization_chart = self._generate_utilization_chart(kpis)

        # Generate recommendations
        recommendations = self._generate_recommendations(kpis)

        # Process transfers for display (limit to first 100 for PDF)
        processed_transfers = []
        for t in transfers[:100]:
            processed_transfers.append(
                {
                    "id": t.get("transfer_id", t.get("id", "N/A")),
                    "priority": t.get("priority", "N/A"),
                    "origin": t.get("origin_hospital", t.get("origin", "N/A")),
                    "destination": t.get(
                        "destination_hospital", t.get("destination", "N/A")
                    ),
                    "wait_time": t.get("wait_time_hours", 0),
                    "transport_time": t.get("transport_time_hours", 0),
                    "status": t.get("status", "N/A"),
                }
            )

        # Render template
        template = self.env.get_template("detailed_report.html")
        html_content = template.render(
            run_id=run_id,
            config_name=config_name,
            dispatch_strategy=dispatch_strategy,
            created_at=created_at,
            generated_at=datetime.now().strftime("%Y-%m-%d %H:%M"),
            kpis=kpis,
            timing_chart=timing_chart,
            priority_chart=priority_chart,
            utilization_chart=utilization_chart,
            recommendations=recommendations,
            transfers=processed_transfers,
            total_transfers=len(transfers),
            showing_transfers=len(processed_transfers),
        )

        # Generate PDF
        return self._html_to_pdf(html_content)

    def generate_comparison_report(
        self, runs: list[dict], run_kpis: dict[int, dict]
    ) -> bytes:
        """
        Generate a comparison PDF report for multiple runs.

        Args:
            runs: List of run metadata (run_id, config_name, dispatch_strategy, etc.)
            run_kpis: Dictionary mapping run_id to KPI data

        Returns:
            PDF file as bytes
        """
        # Generate comparison chart
        comparison_chart = self._generate_comparison_chart(runs)

        # Build comparison data
        comparison_data = []
        for run in runs:
            run_id = run["run_id"]
            kpis = run_kpis.get(run_id, {})
            summary = kpis.get("summary", {})
            timing = kpis.get("timing", {})
            costs = kpis.get("costs", {})

            comparison_data.append(
                {
                    "run_id": run_id,
                    "config_name": run.get("config_name", "N/A"),
                    "dispatch_strategy": run.get("dispatch_strategy", "N/A"),
                    "created_at": run.get("created_at", "N/A"),
                    "total_requests": summary.get("total_requests", 0),
                    "completed": summary.get("completed", 0),
                    "completion_rate": summary.get("completion_rate", 0),
                    "avg_wait_time": timing.get("avg_wait_time_hours", 0),
                    "avg_transport_time": timing.get("avg_transport_time_hours", 0),
                    "p95_total_time": timing.get("p95_total_time_hours", 0),
                    "total_cost": costs.get("total_cost", 0) if costs else 0,
                }
            )

        # Determine best performers
        if comparison_data:
            best_completion = max(comparison_data, key=lambda x: x["completion_rate"])
            best_wait_time = min(comparison_data, key=lambda x: x["avg_wait_time"])
            best_cost = (
                min(comparison_data, key=lambda x: x["total_cost"])
                if any(d["total_cost"] > 0 for d in comparison_data)
                else None
            )
        else:
            best_completion = best_wait_time = best_cost = None  # type: ignore[assignment]

        # Render template
        template = self.env.get_template("comparison_report.html")
        html_content = template.render(
            generated_at=datetime.now().strftime("%Y-%m-%d %H:%M"),
            comparison_chart=comparison_chart,
            runs=comparison_data,
            best_completion=best_completion,
            best_wait_time=best_wait_time,
            best_cost=best_cost,
        )

        # Generate PDF
        return self._html_to_pdf(html_content)

    def _html_to_pdf(self, html_content: str) -> bytes:
        """Convert HTML content to PDF bytes."""
        # Base CSS for professional styling
        base_css = CSS(string=self._get_base_css())

        html = HTML(string=html_content)
        pdf_bytes = html.write_pdf(stylesheets=[base_css])
        if pdf_bytes is None:
            raise RuntimeError("PDF generation failed")
        return bytes(pdf_bytes)

    @staticmethod
    def _get_base_css() -> str:
        """Return base CSS for PDF styling."""
        return """
        @page {
            size: letter;
            margin: 0.75in;
            @bottom-center {
                content: "Page " counter(page) " of " counter(pages);
                font-size: 9pt;
                color: #666;
            }
        }

        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            font-size: 10pt;
            line-height: 1.5;
            color: #1f2937;
        }

        h1 {
            font-size: 24pt;
            color: #1e40af;
            margin-bottom: 0.5em;
            border-bottom: 2px solid #3b82f6;
            padding-bottom: 0.3em;
        }

        h2 {
            font-size: 16pt;
            color: #1e40af;
            margin-top: 1.5em;
            margin-bottom: 0.5em;
        }

        h3 {
            font-size: 12pt;
            color: #374151;
            margin-top: 1em;
            margin-bottom: 0.3em;
        }

        .header {
            margin-bottom: 2em;
        }

        .meta {
            color: #6b7280;
            font-size: 9pt;
            margin-bottom: 1em;
        }

        .kpi-grid {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 1em;
            margin: 1em 0;
        }

        .kpi-card {
            background: #f3f4f6;
            border-radius: 8px;
            padding: 1em;
            text-align: center;
        }

        .kpi-value {
            font-size: 24pt;
            font-weight: bold;
            color: #1e40af;
        }

        .kpi-label {
            font-size: 9pt;
            color: #6b7280;
            text-transform: uppercase;
        }

        .chart-container {
            text-align: center;
            margin: 1.5em 0;
            page-break-inside: avoid;
        }

        .chart-container img {
            max-width: 100%;
            height: auto;
        }

        table {
            width: 100%;
            border-collapse: collapse;
            margin: 1em 0;
            font-size: 9pt;
        }

        th, td {
            padding: 0.5em;
            text-align: left;
            border-bottom: 1px solid #e5e7eb;
        }

        th {
            background: #f3f4f6;
            font-weight: 600;
            color: #374151;
        }

        tr:nth-child(even) {
            background: #f9fafb;
        }

        .recommendation {
            background: #fef3c7;
            border-left: 4px solid #f59e0b;
            padding: 1em;
            margin: 0.5em 0;
            page-break-inside: avoid;
        }

        .recommendation.high {
            background: #fee2e2;
            border-left-color: #ef4444;
        }

        .recommendation.low {
            background: #d1fae5;
            border-left-color: #22c55e;
        }

        .recommendation-title {
            font-weight: 600;
            margin-bottom: 0.3em;
        }

        .recommendation-category {
            font-size: 8pt;
            color: #6b7280;
            text-transform: uppercase;
        }

        .badge {
            display: inline-block;
            padding: 0.2em 0.5em;
            border-radius: 4px;
            font-size: 8pt;
            font-weight: 600;
        }

        .badge-success { background: #d1fae5; color: #065f46; }
        .badge-warning { background: #fef3c7; color: #92400e; }
        .badge-danger { background: #fee2e2; color: #991b1b; }

        .page-break {
            page-break-before: always;
        }

        .winner {
            background: #d1fae5 !important;
        }
        """

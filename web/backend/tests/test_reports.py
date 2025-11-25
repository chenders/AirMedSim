"""
Tests for PDF report generation.
"""

import pytest
from reports import ReportGenerator, ReportType


@pytest.fixture
def sample_kpis():
    """Sample KPI data for testing."""
    return {
        "summary": {
            "total_requests": 100,
            "completed": 85,
            "completion_rate": 85.0,
        },
        "timing": {
            "avg_wait_time_hours": 2.5,
            "median_wait_time_hours": 2.0,
            "p95_wait_time_hours": 5.0,
            "min_wait_time_hours": 0.5,
            "max_wait_time_hours": 8.0,
            "avg_transport_time_hours": 1.5,
            "median_transport_time_hours": 1.2,
            "p95_transport_time_hours": 3.0,
            "min_transport_time_hours": 0.3,
            "max_transport_time_hours": 4.5,
            "p95_total_time_hours": 7.5,
        },
        "utilization": {
            "avg_ambulance_utilization": 72.5,
            "avg_hospital_bed_utilization": 65.0,
            "peak_ambulances_in_use": 8,
        },
        "priority_breakdown": {
            "critical": {
                "count": 20,
                "percentage": 20.0,
                "avg_wait_time_hours": 1.5,
                "avg_transport_time_hours": 1.0,
            },
            "urgent": {
                "count": 35,
                "percentage": 35.0,
                "avg_wait_time_hours": 2.5,
                "avg_transport_time_hours": 1.5,
            },
            "stable": {
                "count": 45,
                "percentage": 45.0,
                "avg_wait_time_hours": 3.5,
                "avg_transport_time_hours": 2.0,
            },
        },
        "costs": {
            "total_cost": 125000,
            "cost_per_transfer": 1250,
            "cost_per_completed": 1470,
            "breakdown": {
                "transport": 75000,
                "personnel": 35000,
                "equipment": 15000,
            },
        },
    }


@pytest.fixture
def sample_transfers():
    """Sample transfer records for testing."""
    return [
        {
            "transfer_id": 1,
            "priority": "critical",
            "origin_hospital": "Community Hospital A",
            "destination_hospital": "Regional Medical Center",
            "wait_time_hours": 1.2,
            "transport_time_hours": 0.8,
            "status": "completed",
        },
        {
            "transfer_id": 2,
            "priority": "urgent",
            "origin_hospital": "Rural Clinic B",
            "destination_hospital": "Regional Medical Center",
            "wait_time_hours": 2.5,
            "transport_time_hours": 1.5,
            "status": "completed",
        },
        {
            "transfer_id": 3,
            "priority": "stable",
            "origin_hospital": "Community Hospital C",
            "destination_hospital": "University Hospital",
            "wait_time_hours": 3.0,
            "transport_time_hours": 2.0,
            "status": "completed",
        },
    ]


@pytest.fixture
def sample_runs():
    """Sample run data for comparison reports."""
    return [
        {
            "run_id": 1,
            "config_name": "montana_simulation",
            "dispatch_strategy": "closest_available",
            "created_at": "2025-01-15 10:30:00",
            "total_requests": 100,
            "completed": 85,
            "completion_rate": 85.0,
            "avg_wait_time_hours": 2.5,
        },
        {
            "run_id": 2,
            "config_name": "montana_simulation",
            "dispatch_strategy": "priority_based",
            "created_at": "2025-01-15 11:00:00",
            "total_requests": 100,
            "completed": 90,
            "completion_rate": 90.0,
            "avg_wait_time_hours": 2.0,
        },
        {
            "run_id": 3,
            "config_name": "montana_simulation",
            "dispatch_strategy": "predictive",
            "created_at": "2025-01-15 11:30:00",
            "total_requests": 100,
            "completed": 88,
            "completion_rate": 88.0,
            "avg_wait_time_hours": 1.8,
        },
    ]


class TestReportGenerator:
    """Test suite for ReportGenerator class."""

    def test_init(self):
        """Test ReportGenerator initialization."""
        generator = ReportGenerator()
        assert generator is not None
        assert generator.env is not None

    def test_format_currency(self):
        """Test currency formatting."""
        assert ReportGenerator._format_currency(1000) == "$1,000"
        assert ReportGenerator._format_currency(1234567) == "$1,234,567"
        assert ReportGenerator._format_currency(None) == "N/A"

    def test_format_duration(self):
        """Test duration formatting."""
        assert ReportGenerator._format_duration(0.5) == "30 min"
        assert ReportGenerator._format_duration(1.0) == "1h"
        assert ReportGenerator._format_duration(2.5) == "2h 30m"
        assert ReportGenerator._format_duration(None) == "N/A"

    def test_format_percent(self):
        """Test percentage formatting."""
        assert ReportGenerator._format_percent(85.5) == "85.5%"
        assert ReportGenerator._format_percent(100.0) == "100.0%"
        assert ReportGenerator._format_percent(None) == "N/A"

    def test_format_number(self):
        """Test number formatting."""
        assert ReportGenerator._format_number(1000) == "1,000"
        assert ReportGenerator._format_number(1234.56, 2) == "1,234.56"
        assert ReportGenerator._format_number(None) == "N/A"


class TestChartGeneration:
    """Test suite for chart generation."""

    def test_timing_chart_generation(self, sample_kpis):
        """Test timing chart generation."""
        generator = ReportGenerator()
        chart = generator._generate_timing_chart(sample_kpis)
        assert chart is not None
        assert isinstance(chart, str)
        assert len(chart) > 0  # Base64 encoded PNG

    def test_priority_chart_generation(self, sample_kpis):
        """Test priority distribution chart generation."""
        generator = ReportGenerator()
        chart = generator._generate_priority_chart(sample_kpis)
        assert chart is not None
        assert isinstance(chart, str)
        assert len(chart) > 0

    def test_utilization_chart_generation(self, sample_kpis):
        """Test utilization chart generation."""
        generator = ReportGenerator()
        chart = generator._generate_utilization_chart(sample_kpis)
        assert chart is not None
        assert isinstance(chart, str)
        assert len(chart) > 0

    def test_comparison_chart_generation(self, sample_runs):
        """Test comparison chart generation."""
        generator = ReportGenerator()
        chart = generator._generate_comparison_chart(sample_runs)
        assert chart is not None
        assert isinstance(chart, str)
        assert len(chart) > 0

    def test_empty_priority_chart(self):
        """Test priority chart with no data."""
        generator = ReportGenerator()
        kpis = {"priority_breakdown": {}}
        chart = generator._generate_priority_chart(kpis)
        assert chart == ""


class TestRecommendations:
    """Test suite for recommendation generation."""

    def test_recommendations_low_completion_rate(self, sample_kpis):
        """Test recommendations for low completion rate."""
        generator = ReportGenerator()
        kpis = sample_kpis.copy()
        kpis["summary"]["completion_rate"] = 75.0  # Below 90% threshold
        recs = generator._generate_recommendations(kpis)
        assert any(r["title"] == "Low Completion Rate" for r in recs)

    def test_recommendations_high_wait_time(self, sample_kpis):
        """Test recommendations for high wait times."""
        generator = ReportGenerator()
        kpis = sample_kpis.copy()
        kpis["timing"]["avg_wait_time_hours"] = 5.0  # Above 4h threshold
        recs = generator._generate_recommendations(kpis)
        assert any(r["title"] == "Excessive Wait Times" for r in recs)

    def test_recommendations_overutilized(self, sample_kpis):
        """Test recommendations for overutilized ambulances."""
        generator = ReportGenerator()
        kpis = sample_kpis.copy()
        kpis["utilization"]["avg_ambulance_utilization"] = 90.0  # Above 85%
        recs = generator._generate_recommendations(kpis)
        assert any(r["title"] == "Ambulance Fleet Overutilized" for r in recs)

    def test_recommendations_good_performance(self):
        """Test recommendations when metrics are good."""
        generator = ReportGenerator()
        kpis = {
            "summary": {"completion_rate": 95.0},
            "timing": {"avg_wait_time_hours": 1.5, "p95_total_time_hours": 5.0},
            "utilization": {"avg_ambulance_utilization": 70.0},
        }
        recs = generator._generate_recommendations(kpis)
        assert any(r["title"] == "System Performing Well" for r in recs)


class TestPDFGeneration:
    """Test suite for PDF generation."""

    def test_executive_report_generation(self, sample_kpis):
        """Test executive report PDF generation."""
        generator = ReportGenerator()
        pdf_bytes = generator.generate_executive_report(
            run_id=1,
            kpis=sample_kpis,
            config_name="montana_simulation",
            dispatch_strategy="closest_available",
            created_at="2025-01-15 10:30:00",
        )
        assert pdf_bytes is not None
        assert isinstance(pdf_bytes, bytes)
        assert len(pdf_bytes) > 0
        # Check PDF magic bytes
        assert pdf_bytes[:4] == b"%PDF"

    def test_detailed_report_generation(self, sample_kpis, sample_transfers):
        """Test detailed report PDF generation."""
        generator = ReportGenerator()
        pdf_bytes = generator.generate_detailed_report(
            run_id=1,
            kpis=sample_kpis,
            transfers=sample_transfers,
            config_name="montana_simulation",
            dispatch_strategy="closest_available",
            created_at="2025-01-15 10:30:00",
        )
        assert pdf_bytes is not None
        assert isinstance(pdf_bytes, bytes)
        assert len(pdf_bytes) > 0
        assert pdf_bytes[:4] == b"%PDF"

    def test_comparison_report_generation(self, sample_runs, sample_kpis):
        """Test comparison report PDF generation."""
        generator = ReportGenerator()
        run_kpis = {r["run_id"]: sample_kpis for r in sample_runs}
        pdf_bytes = generator.generate_comparison_report(
            runs=sample_runs,
            run_kpis=run_kpis,
        )
        assert pdf_bytes is not None
        assert isinstance(pdf_bytes, bytes)
        assert len(pdf_bytes) > 0
        assert pdf_bytes[:4] == b"%PDF"

    def test_report_with_empty_transfers(self, sample_kpis):
        """Test detailed report with no transfers."""
        generator = ReportGenerator()
        pdf_bytes = generator.generate_detailed_report(
            run_id=1,
            kpis=sample_kpis,
            transfers=[],
            config_name="montana_simulation",
            dispatch_strategy="closest_available",
            created_at="2025-01-15 10:30:00",
        )
        assert pdf_bytes is not None
        assert pdf_bytes[:4] == b"%PDF"


class TestReportType:
    """Test suite for ReportType enum."""

    def test_report_types(self):
        """Test report type enum values."""
        assert ReportType.EXECUTIVE == "executive"
        assert ReportType.DETAILED == "detailed"
        assert ReportType.COMPARISON == "comparison"

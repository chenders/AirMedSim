"""
PDF Report generation endpoints for AirMedSim API.

Generates executive summaries, detailed analyses, and comparison reports.
"""

import logging

from fastapi import APIRouter, HTTPException, Response

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/reports", tags=["reports"])


def get_db():
    """Get database instance - imported at runtime to avoid circular imports."""
    from api import db

    return db


def compute_kpis(results_json: dict) -> dict:
    """
    Compute KPIs from simulation results JSON for PDF reports.

    Args:
        results_json: Raw simulation results JSON

    Returns:
        KPIs dictionary formatted for report templates
    """
    summary = results_json.get("summary", {})
    transfers = results_json.get("transfers", [])

    total_requests = summary.get("total_requests", len(transfers))
    completed = summary.get("completed", 0)
    completion_rate = (completed / total_requests * 100) if total_requests > 0 else 0

    # Calculate percentiles from transfer data
    wait_times = [t["wait_time"] for t in transfers if t.get("wait_time") is not None]
    transport_times = [
        t["transport_time"] for t in transfers if t.get("transport_time") is not None
    ]
    total_times = [
        t["total_time"] for t in transfers if t.get("total_time") is not None
    ]

    def percentile(data: list, p: float) -> float:
        if not data:
            return 0.0
        sorted_data = sorted(data)
        k = (len(sorted_data) - 1) * p / 100
        f = int(k)
        c = f + 1 if f + 1 < len(sorted_data) else f
        return float(sorted_data[f] + (k - f) * (sorted_data[c] - sorted_data[f]))

    # Priority breakdown
    priority_data = {}
    for priority in ["critical", "urgent", "stable"]:
        p_transfers = [
            t
            for t in transfers
            if t.get("patient_priority", "stable").lower() == priority
        ]
        count = len(p_transfers)
        p_wait = [t["wait_time"] for t in p_transfers if t.get("wait_time")]
        p_transport = [
            t["transport_time"] for t in p_transfers if t.get("transport_time")
        ]
        priority_data[priority] = {
            "count": count,
            "percentage": (count / total_requests * 100) if total_requests > 0 else 0,
            "avg_wait_time_hours": sum(p_wait) / len(p_wait) if p_wait else 0,
            "avg_transport_time_hours": (
                sum(p_transport) / len(p_transport) if p_transport else 0
            ),
        }

    return {
        "summary": {
            "total_requests": total_requests,
            "completed": completed,
            "completion_rate": round(completion_rate, 1),
        },
        "timing": {
            "avg_wait_time_hours": summary.get("avg_wait_time", 0),
            "median_wait_time_hours": summary.get("median_wait_time", 0),
            "p95_wait_time_hours": percentile(wait_times, 95),
            "min_wait_time_hours": min(wait_times) if wait_times else 0,
            "max_wait_time_hours": max(wait_times) if wait_times else 0,
            "avg_transport_time_hours": summary.get("avg_transport_time", 0),
            "median_transport_time_hours": summary.get("median_transport_time", 0),
            "p95_transport_time_hours": percentile(transport_times, 95),
            "min_transport_time_hours": min(transport_times) if transport_times else 0,
            "max_transport_time_hours": max(transport_times) if transport_times else 0,
            "p95_total_time_hours": percentile(total_times, 95),
        },
        "utilization": {
            "avg_ambulance_utilization": summary.get("avg_ambulance_utilization", 0),
            "avg_hospital_bed_utilization": summary.get(
                "avg_hospital_bed_utilization", 0
            ),
            "peak_ambulances_in_use": summary.get("peak_ambulances_in_use", 0),
        },
        "priority_breakdown": priority_data,
        "costs": {
            "total_cost": summary.get("total_cost", 0),
            "cost_per_transfer": (
                summary.get("total_cost", 0) / total_requests
                if total_requests > 0
                else 0
            ),
            "cost_per_completed": (
                summary.get("total_cost", 0) / completed if completed > 0 else 0
            ),
            "breakdown": summary.get("cost_breakdown", {}),
        },
    }


@router.get("/executive/{run_id}")
async def generate_executive_report(run_id: int) -> Response:
    """
    Generate an executive summary PDF report for a simulation run.

    Args:
        run_id: Simulation run ID

    Returns:
        PDF file as binary response
    """
    db = get_db()
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    try:
        from reports import ReportGenerator

        # Get simulation results
        results = await db.get_simulation_results(run_id=run_id)
        if not results:
            raise HTTPException(status_code=404, detail=f"Run {run_id} not found")

        result = results[0]
        results_json = result.get("results_json", {})

        # Compute KPIs
        kpis = compute_kpis(results_json)

        # Generate PDF
        generator = ReportGenerator()
        pdf_bytes = generator.generate_executive_report(
            run_id=run_id,
            kpis=kpis,
            config_name=result.get("config_name", "Unknown"),
            dispatch_strategy=result.get("dispatch_strategy", "Unknown"),
            created_at=str(result.get("created_at", "Unknown")),
        )

        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename=executive_report_run_{run_id}.pdf"
            },
        )

    except HTTPException:
        raise
    except ImportError as e:
        logger.error(f"PDF generation dependencies not installed: {e}")
        raise HTTPException(
            status_code=501,
            detail="PDF generation not available. Install weasyprint and jinja2.",
        )
    except Exception as e:
        logger.error(f"Executive report generation failed for run {run_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/detailed/{run_id}")
async def generate_detailed_report(run_id: int) -> Response:
    """
    Generate a detailed analysis PDF report for a simulation run.

    Args:
        run_id: Simulation run ID

    Returns:
        PDF file as binary response
    """
    db = get_db()
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    try:
        from reports import ReportGenerator

        # Get simulation results
        results = await db.get_simulation_results(run_id=run_id)
        if not results:
            raise HTTPException(status_code=404, detail=f"Run {run_id} not found")

        result = results[0]
        results_json = result.get("results_json", {})

        # Compute KPIs
        kpis = compute_kpis(results_json)

        # Get transfers
        transfers = results_json.get("transfers", [])

        # Generate PDF
        generator = ReportGenerator()
        pdf_bytes = generator.generate_detailed_report(
            run_id=run_id,
            kpis=kpis,
            transfers=transfers,
            config_name=result.get("config_name", "Unknown"),
            dispatch_strategy=result.get("dispatch_strategy", "Unknown"),
            created_at=str(result.get("created_at", "Unknown")),
        )

        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename=detailed_report_run_{run_id}.pdf"
            },
        )

    except HTTPException:
        raise
    except ImportError as e:
        logger.error(f"PDF generation dependencies not installed: {e}")
        raise HTTPException(
            status_code=501,
            detail="PDF generation not available. Install weasyprint and jinja2.",
        )
    except Exception as e:
        logger.error(f"Detailed report generation failed for run {run_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/comparison")
async def generate_comparison_report(run_ids: list[int]) -> Response:
    """
    Generate a comparison PDF report for multiple simulation runs.

    Args:
        run_ids: List of simulation run IDs to compare

    Returns:
        PDF file as binary response
    """
    db = get_db()
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    if len(run_ids) < 2:
        raise HTTPException(
            status_code=400, detail="At least 2 run IDs required for comparison"
        )

    if len(run_ids) > 10:
        raise HTTPException(
            status_code=400, detail="Maximum 10 runs can be compared at once"
        )

    try:
        from reports import ReportGenerator

        runs = []
        run_kpis = {}

        for run_id in run_ids:
            results = await db.get_simulation_results(run_id=run_id)
            if not results:
                raise HTTPException(status_code=404, detail=f"Run {run_id} not found")

            result = results[0]
            results_json = result.get("results_json", {})

            # Compute KPIs for this run
            kpis = compute_kpis(results_json)
            run_kpis[run_id] = kpis

            # Build run metadata
            summary = kpis.get("summary", {})
            timing = kpis.get("timing", {})

            runs.append(
                {
                    "run_id": run_id,
                    "config_name": result.get("config_name", "Unknown"),
                    "dispatch_strategy": result.get("dispatch_strategy", "Unknown"),
                    "created_at": str(result.get("created_at", "Unknown")),
                    "total_requests": summary.get("total_requests", 0),
                    "completed": summary.get("completed", 0),
                    "completion_rate": summary.get("completion_rate", 0),
                    "avg_wait_time_hours": timing.get("avg_wait_time_hours", 0),
                }
            )

        # Generate PDF
        generator = ReportGenerator()
        pdf_bytes = generator.generate_comparison_report(runs=runs, run_kpis=run_kpis)

        run_ids_str = "_".join(str(r) for r in run_ids)
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename=comparison_report_runs_{run_ids_str}.pdf"
            },
        )

    except HTTPException:
        raise
    except ImportError as e:
        logger.error(f"PDF generation dependencies not installed: {e}")
        raise HTTPException(
            status_code=501,
            detail="PDF generation not available. Install weasyprint and jinja2.",
        )
    except Exception as e:
        logger.error(f"Comparison report generation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

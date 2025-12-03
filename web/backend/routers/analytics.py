"""
Analytics endpoints for AirMedSim API.

Provides KPIs, summaries, and export capabilities for simulation results.
"""

import csv
import io
import logging

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse

from airmedsim.analysis.cost_benefit import CostParameters, calculate_policy_costs

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


def get_db():
    """Get database instance - imported at runtime to avoid circular imports."""
    from api import db

    return db


@router.get("/kpis/{run_id}")
async def get_analytics_kpis(run_id: int) -> JSONResponse:
    """
    Get comprehensive KPIs for a simulation run.

    Includes completion rate, P95 times, utilization metrics, and cost summary.
    """
    db = get_db()
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    try:
        results = await db.get_simulation_results(run_id=run_id)
        if not results:
            raise HTTPException(status_code=404, detail=f"Run {run_id} not found")

        result = results[0]
        results_json = result.get("results_json", {})
        summary = results_json.get("summary", {})
        transfers = results_json.get("transfers", [])

        # Basic counts
        total_requests = summary.get("total_requests", len(transfers))
        completed = summary.get("completed", 0)
        refused = total_requests - completed

        # Completion rate
        completion_rate = (
            (completed / total_requests * 100) if total_requests > 0 else 0
        )

        # Calculate percentiles from transfer data
        wait_times = []
        transport_times = []
        total_times = []

        for t in transfers:
            if t.get("wait_time") is not None:
                wait_times.append(t["wait_time"])
            if t.get("transport_time") is not None:
                transport_times.append(t["transport_time"])
            if t.get("total_time") is not None:
                total_times.append(t["total_time"])

        def percentile(data: list[float], p: float) -> float:
            if not data:
                return 0.0
            sorted_data = sorted(data)
            k = (len(sorted_data) - 1) * p / 100
            f = int(k)
            c = f + 1 if f + 1 < len(sorted_data) else f
            return sorted_data[f] + (k - f) * (sorted_data[c] - sorted_data[f])

        # Priority breakdown
        priority_counts = {"critical": 0, "urgent": 0, "stable": 0}
        for t in transfers:
            priority = t.get("patient_priority", "stable").lower()
            if priority in priority_counts:
                priority_counts[priority] += 1

        # Quick cost estimate
        cost_params = CostParameters()
        mean_wait = summary.get("avg_wait_time", 0) * 60
        mean_transport = summary.get("avg_transport_time", 0) * 60

        metrics = {
            "total_transfers": total_requests,
            "completed_transfers": completed,
            "mean_wait_time": mean_wait,
            "mean_transport_time": mean_transport,
            "mean_total_time": mean_wait + mean_transport,
        }

        cost_breakdown = calculate_policy_costs(
            policy_id=str(run_id),
            policy_name=result.get("dispatch_strategy", "unknown"),
            metrics=metrics,
            cost_params=cost_params,
        )

        kpis = {
            "run_id": run_id,
            "config_name": result.get("config_name"),
            "dispatch_strategy": result.get("dispatch_strategy"),
            "counts": {
                "total_requests": total_requests,
                "completed": completed,
                "refused": refused,
                "completion_rate": round(completion_rate, 1),
            },
            "priority_breakdown": priority_counts,
            "timing": {
                "avg_wait_time_hours": summary.get("avg_wait_time", 0),
                "avg_transport_time_hours": summary.get("avg_transport_time", 0),
                "median_wait_time_hours": summary.get("median_wait_time", 0),
                "median_transport_time_hours": summary.get("median_transport_time", 0),
                "p95_wait_time_hours": percentile(wait_times, 95),
                "p95_transport_time_hours": percentile(transport_times, 95),
                "p95_total_time_hours": percentile(total_times, 95),
            },
            "costs": {
                "total_costs": cost_breakdown.total_costs,
                "total_benefits": cost_breakdown.total_benefits,
                "net_benefit": cost_breakdown.net_benefit,
                "roi_percent": cost_breakdown.roi_percent,
                "cost_per_transfer": (
                    cost_breakdown.total_costs / completed if completed > 0 else 0
                ),
            },
        }

        return JSONResponse(content=kpis)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Analytics KPIs failed for run {run_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/summary")
async def get_analytics_summary(limit: int = 10) -> JSONResponse:
    """
    Get summary analytics across recent simulation runs.

    Useful for comparing performance across different configurations.
    """
    db = get_db()
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    try:
        results = await db.get_simulation_results(limit=limit)

        summaries = []
        for result in results:
            results_json = result.get("results_json", {})
            summary = results_json.get("summary", {})
            transfers = results_json.get("transfers", [])

            total = summary.get("total_requests", len(transfers))
            completed = summary.get("completed", 0)

            summaries.append(
                {
                    "run_id": result.get("id"),
                    "config_name": result.get("config_name"),
                    "dispatch_strategy": result.get("dispatch_strategy"),
                    "created_at": result.get("created_at"),
                    "total_requests": total,
                    "completed": completed,
                    "completion_rate": round(
                        (completed / total * 100) if total > 0 else 0, 1
                    ),
                    "avg_wait_time_hours": summary.get("avg_wait_time", 0),
                    "avg_transport_time_hours": summary.get("avg_transport_time", 0),
                }
            )

        return JSONResponse(content={"runs": summaries, "count": len(summaries)})

    except Exception as e:
        logger.error(f"Analytics summary failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/export/{run_id}")
async def export_analytics(run_id: int, format: str = "json") -> JSONResponse:
    """
    Export simulation analytics data.

    Args:
        run_id: Simulation run ID
        format: Export format (json or csv)
    """
    db = get_db()
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    try:
        results = await db.get_simulation_results(run_id=run_id)
        if not results:
            raise HTTPException(status_code=404, detail=f"Run {run_id} not found")

        result = results[0]
        results_json = result.get("results_json", {})

        if format == "csv":
            transfers = results_json.get("transfers", [])

            output = io.StringIO()
            if transfers:
                writer = csv.DictWriter(output, fieldnames=transfers[0].keys())
                writer.writeheader()
                writer.writerows(transfers)

            return JSONResponse(
                content={
                    "format": "csv",
                    "data": output.getvalue(),
                    "filename": f"simulation_{run_id}_transfers.csv",
                }
            )
        else:
            # JSON format - return full results with consistent structure
            json_data = {
                "run_id": run_id,
                "config_name": result.get("config_name"),
                "dispatch_strategy": result.get("dispatch_strategy"),
                "summary": results_json.get("summary", {}),
                "transfers": results_json.get("transfers", []),
            }
            return JSONResponse(
                content={
                    "format": "json",
                    "data": json_data,
                    "filename": f"simulation_{run_id}_analytics.json",
                }
            )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Export failed for run {run_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

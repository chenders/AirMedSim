"""
FastAPI backend for AirMedSim web visualization.

Serves simulation results, hospital data, and real-time updates.
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pathlib import Path
import asyncio
import json
import logging
import os

from airmedsim.data.cms_hospitals import load_montana_hospitals
from airmedsim.data.database import AirMedSimDatabase
from airmedsim.data.persistence import (
    save_simulation_to_database,
    metrics_to_results_dict,
)
from airmedsim.utils.config import load_config
from airmedsim.utils.logging_config import configure_logging_from_env
from airmedsim.core.entities import Hospital, Location
from airmedsim.simulation.dispatch import DispatchStrategy
from airmedsim.simulation.multi_hospital_engine import run_multi_hospital_simulation
from airmedsim.analysis.cost_benefit import (
    CostParameters,
    calculate_policy_costs,
    compare_policies_economically,
)
from middleware import RequestIDMiddleware, RequestLoggingMiddleware
from airmedsim.utils.newrelic_instrumentation import add_custom_attribute
from routers import (
    analytics_router,
    configs_router,
    fr24_router,
    health_router,
    reports_router,
)

# Configure structured logging before app initialization
configure_logging_from_env()

# Module-level logger (more efficient than creating in each function)
logger = logging.getLogger(__name__)

app = FastAPI(title="AirMedSim API", version="1.0.0")

# Add middleware (order matters - RequestIDMiddleware must be first)
app.add_middleware(RequestLoggingMiddleware)
app.add_middleware(RequestIDMiddleware)

# Global database instance
db: AirMedSimDatabase | None = None

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:3000",
        "http://localhost:9000",
        "http://localhost:9003",
        "https://airmed.maxandbramble.org",
        "http://airmed.maxandbramble.org",
        "https://airmed.maxandbramble.org:9000",
        "https://airmed.maxandbramble.org:9003",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    # "*" allows all headers including X-Request-ID and distributed tracing headers
    allow_headers=["*"],
    # Explicitly expose headers that clients need to access
    expose_headers=[
        "X-Request-ID",
        "newrelic",  # New Relic distributed tracing
        "traceparent",  # W3C trace context
        "tracestate",  # W3C trace state
    ],
)

# Include routers for modular endpoint organization
app.include_router(health_router)
app.include_router(configs_router)
app.include_router(analytics_router)
app.include_router(reports_router)
app.include_router(fr24_router)


@app.on_event("startup")
async def startup_event():
    """Initialize database connection and sync hospital data on startup."""
    global db

    try:
        # Initialize database
        db = AirMedSimDatabase()
        logger.info("Database connection established")

        # Check if hospitals need to be synced
        count = await db.get_hospital_count()
        logger.info(f"Database currently has {count} hospitals")

        if count == 0:
            logger.info("No hospitals in database, loading from CMS...")
            # Load hospital data from CMS and geocode
            df = load_montana_hospitals()
            logger.info(f"Loaded {len(df)} hospitals from CMS")

            # Upsert to database
            await db.upsert_hospitals(df)
            logger.info("Hospital data synced to database")
        else:
            logger.info("Hospital data already in database, skipping sync")

    except Exception as e:
        logger.error(f"Startup error: {e}")
        raise


@app.on_event("shutdown")
async def shutdown_event():
    """Clean up database connections on shutdown."""
    global db
    if db:
        await db.close()


# Note: Health endpoints (/, /health, /health/live, /health/ready) are now in routers/health.py


@app.get("/api/hospitals")
async def get_hospitals():
    """
    Get Montana hospital network data from database.

    Returns list of hospitals with coordinates, capacity, and metadata.
    """
    try:
        hospitals = await db.get_hospitals(state="MT")
        return JSONResponse(content={"hospitals": hospitals, "count": len(hospitals)})
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Note: Config CRUD endpoints (/api/configs) are now in routers/configs.py


@app.get("/api/config")
async def get_config(config_name: str = "montana_simulation"):
    """
    Get simulation configuration (legacy endpoint, use /api/configs/{name} instead).

    Args:
        config_name: Name of config
    """
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    try:
        # Try database first
        config = await db.get_simulation_config(config_name)

        if config and config.get("config_json"):
            logger.info(f"Retrieved config from database: {config_name}")
            config_data = config.get("config_json")

            # Ensure config_data is a dict (asyncpg should parse JSONB automatically)
            if not isinstance(config_data, dict):
                logger.warning(
                    f"Config JSON is not a dict for {config_name}, falling back to YAML"
                )
            else:
                return JSONResponse(content=config_data)

        # Fallback to YAML file for backward compatibility
        config_path = (
            Path(__file__).parent.parent.parent / "config" / f"{config_name}.yaml"
        )

        if not config_path.exists():
            raise HTTPException(
                status_code=404, detail=f"Config not found: {config_name}"
            )

        logger.info(f"Loading config from YAML file: {config_name}")
        config_obj = load_config(config_path)

        return JSONResponse(
            content={
                "simulation": {
                    "duration_hours": config_obj.simulation.duration_hours,
                    "warm_up_hours": config_obj.simulation.warm_up_hours,
                    "replications": config_obj.simulation.replications,
                    "random_seed": config_obj.simulation.random_seed,
                },
                "hospitals": config_obj.hospitals,
                "ambulances": config_obj.ambulances,
                "transfer_origins": getattr(config_obj, "transfer_origins", []),
                "demand": {
                    "arrival_rate_per_hour": config_obj.demand.arrival_rate_per_hour,
                    "priority_distribution": config_obj.demand.priority_distribution,
                    "condition_distribution": config_obj.demand.condition_distribution,
                },
            }
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error loading config {config_name}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/results")
async def list_results(limit: int = 10):
    """
    List recent simulation results from database.

    Args:
        limit: Maximum number of results to return (default 10)
    """
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    try:
        results = await db.get_simulation_results(limit=limit)
        return JSONResponse(content={"results": results, "count": len(results)})
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/results/{run_id}")
async def get_result(run_id: int, include_events: bool = False):
    """
    Get specific simulation result by run ID.

    Args:
        run_id: Simulation run ID
        include_events: Whether to include full event list (default: False)
    """
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    try:
        results = await db.get_simulation_results(run_id=run_id)
        if not results:
            raise HTTPException(status_code=404, detail=f"Run {run_id} not found")

        result = results[0]

        # Optionally include events
        if include_events:
            events = await db.get_transfer_events(run_id)
            result["events"] = events

        return JSONResponse(content=result)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/simulation/{run_id}")
async def get_simulation(run_id: int):
    """
    Get complete simulation data for playback by run ID.

    Returns all data needed for the simulation viewer:
    - Simulation results with events
    - Configuration (ambulances, hospitals, transfer origins)

    This endpoint is designed for shareable simulation URLs.

    Args:
        run_id: Simulation run ID
    """
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    try:
        # Get simulation results
        results = await db.get_simulation_results(run_id=run_id)
        if not results:
            raise HTTPException(
                status_code=404, detail=f"Simulation {run_id} not found"
            )

        result = results[0]
        # The database returns "results" not "results_json"
        results_data = result.get("results", {})
        config_name = result.get("config_name", "unknown")

        # Get the config used for this simulation
        # Try database first, then fall back to YAML file
        config = await db.get_simulation_config(config_name)
        config_data = config.get("config_json", {}) if config else {}

        # If no ambulances in database config, try YAML file
        if not config_data.get("ambulances"):
            config_path = (
                Path(__file__).parent.parent.parent / "config" / f"{config_name}.yaml"
            )
            if config_path.exists():
                logger.info(f"Loading config from YAML file: {config_name}")
                yaml_config = load_config(config_path)
                config_data = {
                    "simulation": {
                        "duration_hours": yaml_config.simulation.duration_hours,
                        "warm_up_hours": yaml_config.simulation.warm_up_hours,
                        "replications": yaml_config.simulation.replications,
                        "random_seed": yaml_config.simulation.random_seed,
                    },
                    "hospitals": yaml_config.hospitals,
                    "ambulances": yaml_config.ambulances,
                    "transfer_origins": getattr(yaml_config, "transfer_origins", []),
                }

        # Build complete response for simulation viewer
        response = {
            "run_id": run_id,
            "config_name": config_name,
            "dispatch_strategy": result.get("dispatch_strategy"),
            "created_at": result.get("completed_at") or result.get("started_at") or "",
            # Simulation results
            "summary": results_data.get("summary", {}),
            "events": results_data.get("events", []),
            "transfers": results_data.get("transfers", []),
            # Configuration for ambulances and hospitals
            "config": {
                "simulation": config_data.get("simulation", {}),
                "hospitals": config_data.get("hospitals", []),
                "ambulances": config_data.get("ambulances", []),
                "transfer_origins": config_data.get("transfer_origins", []),
            },
        }

        logger.info(f"Retrieved simulation {run_id} for playback")
        return JSONResponse(content=response)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get simulation {run_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/results/{run_id}/events")
async def get_result_events(run_id: int, event_type: str | None = None):
    """
    Get events for a specific simulation run.

    Args:
        run_id: Simulation run ID
        event_type: Optional filter by event type (e.g., 'patient_arrival', 'ambulance_dispatched')
    """
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    try:
        # Verify run exists
        results = await db.get_simulation_results(run_id=run_id)
        if not results:
            raise HTTPException(status_code=404, detail=f"Run {run_id} not found")

        # Get events
        events = await db.get_transfer_events(run_id, event_type=event_type)

        return JSONResponse(
            content={"run_id": run_id, "events": events, "count": len(events)}
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/results/file/{filename}")
async def get_results_file(filename: str):
    """
    Get simulation results from file.

    Args:
        filename: Name of results file (e.g., 'montana_baseline.json')
    """
    try:
        results_path = Path(__file__).parent.parent.parent / "results" / filename

        if not results_path.exists():
            raise HTTPException(
                status_code=404, detail=f"Results not found: {filename}"
            )

        with open(results_path, "r") as f:
            results = json.load(f)

        return JSONResponse(content=results)

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/simulation/run")
async def run_simulation(
    config_name: str = "montana_simulation",
    dispatch_strategy: str = "closest_available",
    save_to_db: bool = True,
):
    """
    Run a new simulation and optionally save results to database.

    Args:
        config_name: Configuration to use
        dispatch_strategy: Dispatch algorithm (closest_available, priority_weighted, load_balancing)
        save_to_db: Whether to persist results to database (default: True)

    Returns:
        Simulation results including all events, metrics, and run ID if saved
    """
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    try:
        # Load config from database first
        db_config = await db.get_simulation_config(config_name)

        if db_config:
            logger.info(f"Loaded config from database: {config_name}")
            # Use the config_json field which contains the full config structure
            config_dict = db_config["config_json"]

            # Create a simple config object with the necessary attributes
            class SimpleConfig:
                def __init__(self, config_dict):
                    self._raw_config = config_dict
                    # Support both flat structure (hospitals at top level)
                    # and nested structure (hospitals under resources)
                    resources = config_dict.get("resources", {})
                    self.hospitals = config_dict.get(
                        "hospitals", resources.get("hospitals", [])
                    )
                    self.ambulances = config_dict.get(
                        "ambulances", resources.get("ambulances", [])
                    )
                    self.transfer_origins = config_dict.get("transfer_origins", [])

                    # Simulation settings
                    sim = config_dict.get("simulation", {})

                    # Override simulation duration for CI/test environments to speed up tests
                    is_test_mode = (
                        os.getenv("CI") == "true"
                        or os.getenv("PLAYWRIGHT_TEST") == "true"
                    )

                    if is_test_mode:
                        # Fast test mode: 3-hour simulation to allow transfers to complete
                        # A complete transfer cycle (dispatch → travel to scene → at scene →
                        # transport → at hospital → return) takes 1-4 hours, so we need
                        # enough time for several transfers to finish.
                        duration_hours = 3.0  # 3 hours (allows ~2-3 complete transfers)
                        warm_up_hours = 0
                        replications = 1
                        # Override arrival rate to generate transfers early in the simulation
                        # so they have time to complete
                        if "demand" not in config_dict:
                            config_dict["demand"] = {}
                        config_dict["demand"]["arrival_rate_per_hour"] = 10.0
                        logger.info(
                            "Running in TEST MODE - using accelerated simulation parameters "
                            f"(3 hr duration, {config_dict['demand']['arrival_rate_per_hour']} arrivals/hour)"
                        )
                    else:
                        # Normal mode: use config values
                        duration_hours = sim.get("duration_hours", 168)
                        warm_up_hours = sim.get("warm_up_hours", 24)
                        replications = sim.get("replications", 1)

                    self.simulation = type(
                        "obj",
                        (object,),
                        {
                            "duration_hours": duration_hours,
                            "warm_up_hours": warm_up_hours,
                            "replications": replications,
                            "random_seed": sim.get("random_seed"),
                        },
                    )()

                    # Demand settings
                    demand = config_dict.get("demand", {})
                    self.demand = type(
                        "obj",
                        (object,),
                        {
                            "arrival_rate_per_hour": demand.get(
                                "arrival_rate_per_hour", 0.5
                            ),
                            "priority_distribution": demand.get(
                                "priority_distribution", {}
                            ),
                            "condition_distribution": demand.get(
                                "condition_distribution", {}
                            ),
                        },
                    )()

                    # Routing settings
                    routing = config_dict.get("routing", {})
                    self.routing = type(
                        "obj",
                        (object,),
                        {
                            "method": routing.get("method", "osrm"),
                            "osrm_host": routing.get(
                                "osrm_host", "http://osrm-montana:5000"
                            ),
                            "distance_multiplier": routing.get(
                                "distance_multiplier", 1.4
                            ),
                        },
                    )()

                    # Operations settings
                    ops = config_dict.get("operations", {})
                    self.operations = type(
                        "obj",
                        (object,),
                        {
                            "scene_time_mean": ops.get("scene_time_mean", 15.0),
                            "scene_time_std": ops.get("scene_time_std", 3.0),
                            "handoff_time_mean": ops.get("handoff_time_mean", 10.0),
                            "handoff_time_std": ops.get("handoff_time_std", 2.0),
                            "dispatch_time_mean": ops.get("dispatch_time_mean", 5.0),
                            "dispatch_time_std": ops.get("dispatch_time_std", 1.0),
                            # Hospital length of stay (enables bed turnover)
                            "length_of_stay_mean_hours": ops.get(
                                "length_of_stay_mean_hours", 72.0
                            ),
                            "length_of_stay_std_hours": ops.get(
                                "length_of_stay_std_hours", 24.0
                            ),
                        },
                    )()

                    # Features settings (needed by simulation engine)
                    features = config_dict.get("features", {})
                    self.features = type(
                        "obj",
                        (object,),
                        {
                            "weather_enabled": features.get("weather_enabled", False),
                            "air_weather_restrictions_enabled": features.get(
                                "air_weather_restrictions_enabled", False
                            ),
                            "osrm_enabled": features.get("osrm_enabled", False),
                            "traffic_enabled": features.get("traffic_enabled", False),
                            "crew_scheduling_enabled": features.get(
                                "crew_scheduling_enabled", False
                            ),
                        },
                    )()

                    # Air operations settings (needed for air ambulance simulation)
                    air_ops = config_dict.get("air_operations", {})
                    self.air_operations = type(
                        "obj",
                        (object,),
                        {
                            "helicopter_startup_mean": air_ops.get(
                                "helicopter_startup_mean", 2.5
                            ),
                            "helicopter_startup_std": air_ops.get(
                                "helicopter_startup_std", 0.5
                            ),
                            "helicopter_takeoff_mean": air_ops.get(
                                "helicopter_takeoff_mean", 2.0
                            ),
                            "helicopter_takeoff_std": air_ops.get(
                                "helicopter_takeoff_std", 0.5
                            ),
                            "helicopter_landing_mean": air_ops.get(
                                "helicopter_landing_mean", 2.0
                            ),
                            "helicopter_landing_std": air_ops.get(
                                "helicopter_landing_std", 0.5
                            ),
                            "helicopter_shutdown_mean": air_ops.get(
                                "helicopter_shutdown_mean", 2.0
                            ),
                            "helicopter_shutdown_std": air_ops.get(
                                "helicopter_shutdown_std", 0.5
                            ),
                            "helicopter_cruise_altitude_agl": air_ops.get(
                                "helicopter_cruise_altitude_agl", 1500.0
                            ),
                            "fixed_wing_startup_mean": air_ops.get(
                                "fixed_wing_startup_mean", 7.0
                            ),
                            "fixed_wing_startup_std": air_ops.get(
                                "fixed_wing_startup_std", 2.0
                            ),
                            "fixed_wing_takeoff_mean": air_ops.get(
                                "fixed_wing_takeoff_mean", 5.0
                            ),
                            "fixed_wing_takeoff_std": air_ops.get(
                                "fixed_wing_takeoff_std", 1.5
                            ),
                            "fixed_wing_landing_mean": air_ops.get(
                                "fixed_wing_landing_mean", 7.0
                            ),
                            "fixed_wing_landing_std": air_ops.get(
                                "fixed_wing_landing_std", 2.0
                            ),
                            "fixed_wing_shutdown_mean": air_ops.get(
                                "fixed_wing_shutdown_mean", 5.0
                            ),
                            "fixed_wing_shutdown_std": air_ops.get(
                                "fixed_wing_shutdown_std", 1.5
                            ),
                            "fixed_wing_cruise_altitude_agl": air_ops.get(
                                "fixed_wing_cruise_altitude_agl", 8000.0
                            ),
                        },
                    )()

            config = SimpleConfig(config_dict)
        else:
            # Fallback to YAML file for backward compatibility
            logger.info(f"Config not in database, loading from YAML: {config_name}")
            config_path = (
                Path(__file__).parent.parent.parent / "config" / f"{config_name}.yaml"
            )
            config = load_config(config_path)

            # Override simulation duration for CI/test environments to speed up tests
            is_test_mode = (
                os.getenv("CI") == "true" or os.getenv("PLAYWRIGHT_TEST") == "true"
            )
            if is_test_mode:
                # Override duration and arrival rate to allow transfers to complete
                # A complete transfer cycle takes 1-4 hours, so we need 3 hours
                # to allow several transfers to finish
                config.demand.arrival_rate_per_hour = 10.0

                # Also override arrival rates for each transfer_origin
                for origin in config.transfer_origins:
                    origin["arrival_rate"] = 10.0

                logger.info(
                    "Running in TEST MODE - using accelerated simulation parameters "
                    f"(3 hr duration, 10.0 arrivals/hour per origin)"
                )
                config.simulation.duration_hours = 3.0  # 3 hours
                config.simulation.warm_up_hours = 0
                config.simulation.replications = 1

        # Load hospitals
        hospitals = []
        for hosp_config in config.hospitals:
            location = Location(
                latitude=hosp_config["latitude"],
                longitude=hosp_config["longitude"],
                name=hosp_config["name"],
                id=hosp_config["id"],  # Set ID for cache lookups
            )
            hospital = Hospital(
                id=hosp_config["id"],
                name=hosp_config["name"],
                location=location,
                total_beds=hosp_config["total_beds"],
                available_beds=hosp_config["available_beds"],
                trauma_level=hosp_config.get("trauma_level"),
            )
            hospital.type = hosp_config.get("type", "Unknown")
            hospital.has_emergency = hosp_config.get("has_emergency", True)
            hospitals.append(hospital)

        logger.info(
            f"Starting simulation: config={config_name}, strategy={dispatch_strategy}, "
            f"hospitals={len(hospitals)}"
        )
        # Debug log hospital info
        for h in hospitals[:3]:
            logger.debug(
                f"Hospital: {h.name}, beds={h.available_beds}/{h.total_beds}, "
                f"type={getattr(h, 'type', 'N/A')}, "
                f"emergency={getattr(h, 'has_emergency', False)}"
            )

        # Add custom attributes to New Relic transaction
        add_custom_attribute("simulation.config_name", config_name)
        add_custom_attribute("simulation.dispatch_strategy", dispatch_strategy)
        add_custom_attribute("simulation.hospital_count", len(hospitals))
        add_custom_attribute(
            "simulation.duration_hours", config.simulation.duration_hours
        )

        # Run simulation in executor to avoid blocking async event loop
        strategy = DispatchStrategy(dispatch_strategy)
        loop = asyncio.get_running_loop()
        metrics = await loop.run_in_executor(
            None, run_multi_hospital_simulation, config, hospitals, strategy
        )

        logger.info(
            f"Simulation completed: {metrics.completed_transfers} transfers, "
            f"{len(metrics.events)} events"
        )

        # Add completion metrics to New Relic transaction
        add_custom_attribute(
            "simulation.completed_transfers", metrics.completed_transfers
        )
        add_custom_attribute("simulation.total_events", len(metrics.events))

        # Convert metrics to results dict
        results = metrics_to_results_dict(metrics)

        # Save to database if requested
        run_id = None
        if save_to_db and db:
            try:
                run_id = await save_simulation_to_database(
                    db,
                    config_name,
                    dispatch_strategy,
                    config._raw_config if hasattr(config, "_raw_config") else {},
                    metrics,
                )
                logger.info(f"Saved simulation results to database: run_id={run_id}")
                add_custom_attribute("simulation.run_id", run_id)
            except Exception as e:
                logger.error(f"Failed to save results to database: {e}")
                # Continue even if database save fails

        # Return results with run_id
        response = {
            "run_id": run_id,
            "config_name": config_name,
            "dispatch_strategy": dispatch_strategy,
            **results,
        }

        return JSONResponse(content=response)

    except Exception as e:
        logger.error(f"Simulation failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


# =============================================================================
# Cost Analysis Endpoints
# =============================================================================


@app.get("/api/costs/parameters")
async def get_cost_parameters() -> JSONResponse:
    """
    Get current cost parameters for economic analysis.

    Returns default cost parameters used for cost-benefit calculations.
    """
    params = CostParameters()
    return JSONResponse(content={"parameters": params.to_dict()})


@app.post("/api/costs/analyze/{run_id}")
async def analyze_costs(
    run_id: int, custom_params: dict[str, float] | None = None
) -> JSONResponse:
    """
    Calculate cost breakdown for a specific simulation run.

    Args:
        run_id: Simulation run ID to analyze
        custom_params: Optional custom cost parameters to override defaults
    """
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    try:
        # Get simulation results
        results = await db.get_simulation_results(run_id=run_id)
        if not results:
            raise HTTPException(status_code=404, detail=f"Run {run_id} not found")

        result = results[0]
        results_json = result.get("results_json", {})

        # Extract metrics from results
        summary = results_json.get("summary", {})
        transfers = results_json.get("transfers", [])

        # Calculate additional metrics needed for cost analysis
        total_transfers = summary.get("total_requests", len(transfers))
        completed_transfers = summary.get("completed", 0)

        # Calculate mean times (convert from hours to minutes if needed)
        mean_wait_time = summary.get("avg_wait_time", 0) * 60  # to minutes
        mean_transport_time = summary.get("avg_transport_time", 0) * 60  # to minutes
        mean_total_time = mean_wait_time + mean_transport_time

        metrics = {
            "total_transfers": total_transfers,
            "completed_transfers": completed_transfers,
            "mean_wait_time": mean_wait_time,
            "mean_transport_time": mean_transport_time,
            "mean_total_time": mean_total_time,
        }

        # Use custom params or defaults
        if custom_params:
            cost_params = CostParameters(**custom_params)
        else:
            cost_params = CostParameters()

        # Calculate cost breakdown
        policy_name = result.get("dispatch_strategy", "unknown")
        breakdown = calculate_policy_costs(
            policy_id=str(run_id),
            policy_name=policy_name,
            metrics=metrics,
            cost_params=cost_params,
        )

        logger.info(
            f"Cost analysis completed for run {run_id}: net_benefit=${breakdown.net_benefit:,.2f}"
        )

        return JSONResponse(
            content={
                "run_id": run_id,
                "config_name": result.get("config_name"),
                "dispatch_strategy": policy_name,
                "cost_analysis": breakdown.to_dict(),
                "metrics_used": metrics,
            }
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Cost analysis failed for run {run_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/costs/compare")
async def compare_costs(run_id_baseline: int, run_id_alternative: int) -> JSONResponse:
    """
    Compare costs between two simulation runs.

    Args:
        run_id_baseline: Baseline simulation run ID
        run_id_alternative: Alternative simulation run ID to compare
    """
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    try:
        cost_params = CostParameters()

        # Analyze both runs
        breakdowns = []
        for run_id in [run_id_baseline, run_id_alternative]:
            results = await db.get_simulation_results(run_id=run_id)
            if not results:
                raise HTTPException(status_code=404, detail=f"Run {run_id} not found")

            result = results[0]
            results_json = result.get("results_json", {})
            summary = results_json.get("summary", {})
            transfers = results_json.get("transfers", [])

            total_transfers = summary.get("total_requests", len(transfers))
            completed_transfers = summary.get("completed", 0)
            mean_wait_time = summary.get("avg_wait_time", 0) * 60
            mean_transport_time = summary.get("avg_transport_time", 0) * 60

            metrics = {
                "total_transfers": total_transfers,
                "completed_transfers": completed_transfers,
                "mean_wait_time": mean_wait_time,
                "mean_transport_time": mean_transport_time,
                "mean_total_time": mean_wait_time + mean_transport_time,
            }

            breakdown = calculate_policy_costs(
                policy_id=str(run_id),
                policy_name=result.get("dispatch_strategy", "unknown"),
                metrics=metrics,
                cost_params=cost_params,
            )
            breakdowns.append(breakdown)

        # Compare policies
        comparison = compare_policies_economically(breakdowns[0], breakdowns[1])

        logger.info(
            f"Cost comparison: run {run_id_baseline} vs {run_id_alternative}, "
            f"incremental net benefit=${comparison.incremental_net_benefit:,.2f}"
        )

        return JSONResponse(content={"comparison": comparison.to_dict()})

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Cost comparison failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Note: Analytics endpoints (/api/analytics/*) are now in routers/analytics.py
# Note: Report endpoints (/api/reports/*) are now in routers/reports.py


# Note: _compute_kpis function moved to routers/reports.py


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)

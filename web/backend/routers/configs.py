"""
Configuration CRUD endpoints for AirMedSim API.

Manages simulation configurations stored in the database.
"""

import logging

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/configs", tags=["configs"])


def get_db():
    """Get database instance - imported at runtime to avoid circular imports."""
    from api import db

    return db


@router.post("")
async def create_config(request: dict):
    """
    Create a new simulation configuration.

    Args:
        request: Dict with 'name', 'config', optional 'description'
    """
    db = get_db()
    try:
        name = request.get("name")
        config = request.get("config")
        description = request.get("description")

        if not name or not config:
            raise HTTPException(
                status_code=400, detail="Missing required fields: name, config"
            )

        if db is None:
            raise HTTPException(status_code=503, detail="Database not initialized")

        config_id = await db.create_simulation_config(
            name=name, config=config, description=description
        )

        logger.info(f"Created simulation config: {name} (id={config_id})")
        return JSONResponse(
            content={"id": config_id, "name": name, "message": "Config created"},
            status_code=201,
        )

    except Exception as e:
        logger.error(f"Failed to create config: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("")
async def list_configs(is_active: bool = True):
    """
    List all simulation configurations.

    Args:
        is_active: Only return active configurations (default: true)
    """
    db = get_db()
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    try:
        configs = await db.list_simulation_configs(is_active=is_active)
        return JSONResponse(content={"configs": configs, "count": len(configs)})
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{config_name}")
async def get_config_by_name(config_name: str):
    """
    Get a specific simulation configuration by name.

    Args:
        config_name: Name of the configuration
    """
    db = get_db()
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    try:
        config = await db.get_simulation_config(config_name)

        if not config:
            raise HTTPException(
                status_code=404, detail=f"Config not found: {config_name}"
            )

        logger.info(f"Retrieved config: {config_name}")
        return JSONResponse(content=config)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get config: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/{config_name}")
async def update_config(config_name: str, request: dict):
    """
    Update an existing simulation configuration.

    Args:
        config_name: Name of the configuration to update
        request: Dict with 'config', optional 'description'
    """
    db = get_db()
    try:
        config = request.get("config")
        description = request.get("description")

        if not config:
            raise HTTPException(
                status_code=400, detail="Missing required field: config"
            )

        if db is None:
            raise HTTPException(status_code=503, detail="Database not initialized")

        await db.update_simulation_config(
            name=config_name, config=config, description=description
        )

        logger.info(f"Updated simulation config: {config_name}")
        return JSONResponse(content={"message": "Config updated"})

    except Exception as e:
        logger.error(f"Failed to update config: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{config_name}")
async def delete_config(config_name: str):
    """
    Delete (soft delete) a simulation configuration.

    Args:
        config_name: Name of the configuration to delete
    """
    db = get_db()
    if db is None:
        raise HTTPException(status_code=503, detail="Database not initialized")

    try:
        await db.delete_simulation_config(config_name)
        logger.info(f"Deleted simulation config: {config_name}")
        return JSONResponse(content={"message": "Config deleted"})

    except Exception as e:
        logger.error(f"Failed to delete config: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Note: Legacy endpoint /api/config is in api.py for backward compatibility

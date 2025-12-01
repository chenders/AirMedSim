"""
Structured logging configuration for AirMedSim.

Provides JSON-formatted logging with context fields for production environments
and human-readable logging for development.
"""

import logging
import sys
import json
from typing import Any, Dict
from datetime import datetime
import os

# Conditional New Relic import for logs-in-context correlation
try:
    from newrelic.agent import get_linking_metadata

    NEWRELIC_AVAILABLE = True
except ImportError:
    NEWRELIC_AVAILABLE = False


class JSONFormatter(logging.Formatter):
    """
    JSON formatter for structured logging.

    Outputs log records as JSON objects with standard fields plus custom context.
    """

    def __init__(self, service_name: str = "airmedsim", include_traceback: bool = True):
        """
        Initialize JSON formatter.

        Args:
            service_name: Name of the service for log identification
            include_traceback: Whether to include exception tracebacks
        """
        super().__init__()
        self.service_name = service_name
        self.include_traceback = include_traceback

    def format(self, record: logging.LogRecord) -> str:
        """Format log record as JSON."""
        # Base log structure
        log_data: Dict[str, Any] = {
            "timestamp": datetime.utcfromtimestamp(record.created).isoformat() + "Z",
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "service": self.service_name,
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }

        # Add exception info if present
        if record.exc_info and self.include_traceback:
            exc_type = record.exc_info[0]
            log_data["exception"] = {
                "type": exc_type.__name__ if exc_type else "Unknown",
                "message": str(record.exc_info[1]),
                "traceback": self.formatException(record.exc_info),
            }

        # Add New Relic trace correlation metadata (logs-in-context)
        if NEWRELIC_AVAILABLE:
            try:
                linking_metadata = get_linking_metadata()
                if linking_metadata:
                    # Add trace correlation fields for New Relic logs-in-context
                    if linking_metadata.get("trace.id"):
                        log_data["trace.id"] = linking_metadata["trace.id"]
                    if linking_metadata.get("span.id"):
                        log_data["span.id"] = linking_metadata["span.id"]
                    if linking_metadata.get("entity.name"):
                        log_data["entity.name"] = linking_metadata["entity.name"]
                    if linking_metadata.get("entity.guid"):
                        log_data["entity.guid"] = linking_metadata["entity.guid"]
                    if linking_metadata.get("hostname"):
                        log_data["hostname"] = linking_metadata["hostname"]
            except Exception:
                pass  # Don't let logging metadata failures break logging

        # Add custom context fields if present
        # These can be added via logger.info("msg", extra={"request_id": "123"})
        for key, value in record.__dict__.items():
            if key not in [
                "name",
                "msg",
                "args",
                "created",
                "filename",
                "funcName",
                "levelname",
                "levelno",
                "lineno",
                "module",
                "msecs",
                "message",
                "pathname",
                "process",
                "processName",
                "relativeCreated",
                "thread",
                "threadName",
                "exc_info",
                "exc_text",
                "stack_info",
            ]:
                log_data[key] = value

        return json.dumps(log_data)


class ColoredFormatter(logging.Formatter):
    """
    Colored formatter for human-readable development logging.
    """

    # ANSI color codes
    COLORS = {
        "DEBUG": "\033[36m",  # Cyan
        "INFO": "\033[32m",  # Green
        "WARNING": "\033[33m",  # Yellow
        "ERROR": "\033[31m",  # Red
        "CRITICAL": "\033[35m",  # Magenta
        "RESET": "\033[0m",  # Reset
    }

    def format(self, record: logging.LogRecord) -> str:
        """Format log record with colors."""
        color = self.COLORS.get(record.levelname, self.COLORS["RESET"])
        reset = self.COLORS["RESET"]

        # Format: [LEVEL] timestamp - module:function:line - message
        formatted = (
            f"{color}[{record.levelname}]{reset} "
            f"{datetime.utcfromtimestamp(record.created).strftime('%H:%M:%S')} - "
            f"{record.module}:{record.funcName}:{record.lineno} - "
            f"{record.getMessage()}"
        )

        # Add request_id if present
        if hasattr(record, "request_id"):
            formatted += f" [request_id={record.request_id}]"

        # Add duration_ms if present
        if hasattr(record, "duration_ms"):
            formatted += f" [duration={record.duration_ms}ms]"

        # Add exception if present
        if record.exc_info:
            formatted += f"\n{self.formatException(record.exc_info)}"

        return formatted


def setup_logging(
    level: str = "INFO",
    format_type: str = "json",
    service_name: str = "airmedsim",
) -> None:
    """
    Configure logging for the application.

    Args:
        level: Log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        format_type: "json" for structured logging or "colored" for dev
        service_name: Name of the service for log identification
    """
    # Get numeric log level
    numeric_level = getattr(logging, level.upper(), logging.INFO)

    # Create formatter
    formatter: logging.Formatter
    if format_type == "json":
        formatter = JSONFormatter(service_name=service_name)
    else:
        formatter = ColoredFormatter()

    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(numeric_level)

    # Remove existing handlers
    root_logger.handlers.clear()

    # Add console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(numeric_level)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)

    # Suppress noisy third-party loggers
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("asyncio").setLevel(logging.WARNING)
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)


def get_log_config_from_env() -> Dict[str, str]:
    """
    Get logging configuration from environment variables.

    Returns:
        Dictionary with log_level and log_format
    """
    env = os.getenv("ENVIRONMENT", "development").lower()

    # Default configurations by environment
    config = {
        "production": {"log_level": "INFO", "log_format": "json"},
        "staging": {"log_level": "INFO", "log_format": "json"},
        "development": {"log_level": "DEBUG", "log_format": "colored"},
        "test": {"log_level": "WARNING", "log_format": "colored"},
    }

    env_config = config.get(env, config["development"])

    # Allow override via environment variables
    return {
        "log_level": os.getenv("LOG_LEVEL", env_config["log_level"]),
        "log_format": os.getenv("LOG_FORMAT", env_config["log_format"]),
        "service_name": os.getenv("SERVICE_NAME", "airmedsim"),
    }


def configure_logging_from_env() -> None:
    """Configure logging based on environment variables."""
    config = get_log_config_from_env()
    setup_logging(
        level=config["log_level"],
        format_type=config["log_format"],
        service_name=config["service_name"],
    )

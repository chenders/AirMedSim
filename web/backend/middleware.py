"""
FastAPI middleware for request tracking and logging.
"""

import logging
import time
import uuid
from typing import Callable, Awaitable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

# Conditional New Relic import - gracefully handle if not installed
try:
    import newrelic.agent

    NEWRELIC_AVAILABLE = True
except ImportError:
    NEWRELIC_AVAILABLE = False


class RequestIDMiddleware(BaseHTTPMiddleware):
    """
    Middleware to add unique request IDs to all requests and responses.

    This enables request tracing across logs and services. Request IDs can be:
    - Provided by the client via X-Request-ID header
    - Generated automatically if not provided

    The request ID is:
    - Added to request.state for use in request handlers
    - Included in response headers
    - Available for logging context
    """

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        # Get request ID from header or generate new one
        request_id = request.headers.get("X-Request-ID")
        if not request_id:
            request_id = str(uuid.uuid4())

        # Store in request state for access in handlers
        request.state.request_id = request_id

        # Add request ID to New Relic transaction for correlation
        if NEWRELIC_AVAILABLE:
            newrelic.agent.add_custom_attribute("request.id", request_id)

        # Process request and add ID to response headers
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id

        return response


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """
    Middleware to log all HTTP requests with timing and status information.

    Logs include:
    - Request method, path, and query parameters
    - Request ID for tracing
    - Response status code
    - Request duration in milliseconds
    - Client IP address
    """

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        # Get logger
        logger = logging.getLogger(__name__)

        # Get request ID from state (set by RequestIDMiddleware)
        request_id = getattr(request.state, "request_id", "unknown")

        # Record start time
        start_time = time.time()

        # Log request start
        logger.info(
            f"Request started: {request.method} {request.url.path}",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "query_params": str(request.query_params),
                "client_ip": request.client.host if request.client else None,
            },
        )

        # Process request
        try:
            response = await call_next(request)

            # Calculate duration
            duration_ms = (time.time() - start_time) * 1000

            # Add custom attributes to New Relic transaction
            if NEWRELIC_AVAILABLE:
                newrelic.agent.add_custom_attribute(
                    "response.status_code", response.status_code
                )
                newrelic.agent.add_custom_attribute(
                    "response.duration_ms", round(duration_ms, 2)
                )
                client_ip = request.client.host if request.client else "unknown"
                newrelic.agent.add_custom_attribute("client.ip", client_ip)

            # Log request completion
            logger.info(
                f"Request completed: {request.method} {request.url.path} - {response.status_code}",
                extra={
                    "request_id": request_id,
                    "method": request.method,
                    "path": request.url.path,
                    "status_code": response.status_code,
                    "duration_ms": round(duration_ms, 2),
                    "client_ip": request.client.host if request.client else None,
                },
            )

            return response

        except Exception as e:
            # Calculate duration
            duration_ms = (time.time() - start_time) * 1000

            # Report error to New Relic
            if NEWRELIC_AVAILABLE:
                newrelic.agent.notice_error()
                newrelic.agent.add_custom_attribute(
                    "response.duration_ms", round(duration_ms, 2)
                )

            # Log error
            logger.error(
                f"Request failed: {request.method} {request.url.path} - {str(e)}",
                extra={
                    "request_id": request_id,
                    "method": request.method,
                    "path": request.url.path,
                    "duration_ms": round(duration_ms, 2),
                    "client_ip": request.client.host if request.client else None,
                    "error": str(e),
                },
                exc_info=True,
            )

            raise

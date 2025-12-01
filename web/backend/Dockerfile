# syntax=docker/dockerfile:1.4
# Multi-stage build for production backend
# Optimized for layer caching and build performance

# Stage 1: Builder
FROM python:3.11-slim as builder

WORKDIR /app

# Install system dependencies for building (cached layer - rarely changes)
RUN --mount=type=cache,target=/var/cache/apt,sharing=locked \
    --mount=type=cache,target=/var/lib/apt,sharing=locked \
    apt-get update && apt-get install -y \
    curl \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Install Poetry (cached layer - version pinned)
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install --no-cache-dir poetry==2.1.3

# Copy poetry files
COPY pyproject.toml poetry.lock ./

# Export dependencies to requirements.txt (no dev dependencies)
RUN poetry export -f requirements.txt --output requirements.txt --without-hashes --only main

# Stage 2: Production
FROM python:3.11-slim

WORKDIR /app

# Install runtime system dependencies only (cached layer)
# WeasyPrint requires: pango, fontconfig, cairo, gdk-pixbuf for PDF generation
RUN --mount=type=cache,target=/var/cache/apt,sharing=locked \
    --mount=type=cache,target=/var/lib/apt,sharing=locked \
    apt-get update && apt-get install -y \
    curl \
    libpango-1.0-0 \
    libpangocairo-1.0-0 \
    libharfbuzz0b \
    libfontconfig1 \
    libgdk-pixbuf-2.0-0 \
    libcairo2 \
    libffi-dev \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user for security
RUN groupadd -r appuser && useradd -r -g appuser appuser

# Copy requirements from builder
COPY --from=builder /app/requirements.txt .

# Install Python dependencies with cache mount
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install --no-cache-dir -r requirements.txt \
    && pip install --no-cache-dir gunicorn==21.2.0 \
    && pip install --no-cache-dir newrelic==10.4.0

# Copy application code
COPY . .

# Copy New Relic config
COPY newrelic.ini .

# Create necessary directories and set permissions
RUN mkdir -p /app/logs && chown -R appuser:appuser /app

# Switch to non-root user
USER appuser

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Run with conditional New Relic wrapper for production (gracefully skips if no license key)
CMD ["sh", "-c", "if [ -n \"$NEW_RELIC_LICENSE_KEY\" ]; then exec newrelic-admin run-program gunicorn api:app --bind 0.0.0.0:8000 --workers ${WORKERS:-4} --worker-class uvicorn.workers.UvicornWorker --access-logfile - --error-logfile - --log-level ${LOG_LEVEL:-info} --timeout 120 --keepalive 5; else exec gunicorn api:app --bind 0.0.0.0:8000 --workers ${WORKERS:-4} --worker-class uvicorn.workers.UvicornWorker --access-logfile - --error-logfile - --log-level ${LOG_LEVEL:-info} --timeout 120 --keepalive 5; fi"]

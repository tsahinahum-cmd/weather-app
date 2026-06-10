# =============================================================================
# Dockerfile – Weather App
# =============================================================================
# Multi-stage build:
#   Stage 1 (builder) – installs Python dependencies into a clean venv
#   Stage 2 (runtime) – copies only the venv + source; no build toolchain
#
# Build:
#   docker build -t weather-app:latest .
#
# Run:
#   docker run --rm \
#     -e OPENWEATHER_API_KEY=<your_key> \
#     weather-app:latest "Tel Aviv" 2024-12-25
# =============================================================================

# ── Stage 1: builder ──────────────────────────────────────────────────────────
FROM python:3.12-slim AS builder

# Keeps Python from generating .pyc files and buffering stdout/stderr
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /build

# Copy only requirements first to leverage Docker layer caching
COPY app/requirements.txt .

# Create a virtual environment and install dependencies
RUN python -m venv /opt/venv && \
    /opt/venv/bin/pip install --upgrade pip --no-cache-dir && \
    /opt/venv/bin/pip install --no-cache-dir -r requirements.txt


# ── Stage 2: runtime ─────────────────────────────────────────────────────────
FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    # Make the venv the default Python
    PATH="/opt/venv/bin:$PATH"

# Create a non-root user for security best-practice
RUN useradd --create-home --shell /bin/bash appuser

WORKDIR /app

# Copy the venv from the builder stage
COPY --from=builder /opt/venv /opt/venv

# Copy application source
COPY app/weather.py .

# Drop to non-root user
USER appuser

# OPENWEATHER_API_KEY must be supplied at runtime via -e or a k8s secret
# The entrypoint expects two positional arguments: <city> <YYYY-MM-DD>
ENTRYPOINT ["python", "weather.py"]

# Default arguments (overridden at runtime)
CMD ["--help"]

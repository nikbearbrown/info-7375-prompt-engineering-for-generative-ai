# Waypoint API (FastAPI). Keys are never baked in: docker-compose passes backend/.env as env_file at runtime.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY waypoint ./waypoint
COPY data ./data

# SQLite API cache (waypoint/net.py) and gate decisions log live here; mount a volume to keep them.
RUN mkdir -p /app/var
VOLUME ["/app/var"]

EXPOSE 8000
CMD ["uvicorn", "waypoint.api:app", "--host", "0.0.0.0", "--port", "8000"]

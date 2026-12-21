# Reminx agent service (M5 phase 2). Private network only; no public domain.
FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.13.17 /uv /usr/local/bin/uv

ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never PYTHONUNBUFFERED=1

WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY reminx_agent ./reminx_agent
RUN uv sync --frozen --no-dev

RUN useradd --system --uid 10001 agent
USER agent

ENV PATH="/app/.venv/bin:$PATH" PORT=8000
EXPOSE 8000
CMD ["python", "-m", "reminx_agent.server"]

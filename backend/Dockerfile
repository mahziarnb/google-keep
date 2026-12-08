# Backend image, also used by the worker and migrate services (ADR-001).

# --- Build stage: install locked dependencies into a virtualenv ---
FROM python:3.12.16-slim AS build

COPY --from=ghcr.io/astral-sh/uv:0.11.28 /uv /usr/local/bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never

WORKDIR /app
COPY pyproject.toml uv.lock ./
# --frozen: use uv.lock exactly, fail if it is out of date.
RUN uv sync --frozen --no-dev

COPY app ./app
# Migrations, run by the migrate service (ADR-001).
COPY alembic.ini ./
COPY alembic ./alembic

# --- Runtime stage: no uv, no build tools, non-root user ---
FROM python:3.12.16-slim AS runtime

RUN groupadd --system --gid 10001 app \
    && useradd --system --uid 10001 --gid app --no-create-home app

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app
COPY --from=build --chown=app:app /app /app
# Mount point for user files (ADR-005), writable by the app user.
RUN mkdir -p /app/storage && chown app:app /app/storage

USER app
EXPOSE 8000

# Exactly one Uvicorn worker (ADR-007).
CMD ["uvicorn", "--factory", "app.main:create_app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]

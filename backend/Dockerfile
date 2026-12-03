FROM python:3.12-slim

# uv: fast, reproducible installs from uv.lock
COPY --from=ghcr.io/astral-sh/uv:0.5.11 /uv /usr/local/bin/uv

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 UV_LINK_MODE=copy \
    PATH="/app/.venv/bin:$PATH"
WORKDIR /app

# Dependencies first: this layer is cached until pyproject.toml / uv.lock change.
# --locked fails the build if uv.lock is out of date, instead of silently drifting.
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project

COPY . .

# Never run as root inside a container
RUN useradd --create-home appuser && mkdir /data && chown -R appuser /app /data
USER appuser

EXPOSE 8000
# One image, three jobs (see docker-compose.yml):
#   API (this default)    |   migrations: alembic upgrade head   |   worker: python -m app.worker
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips='*'"]

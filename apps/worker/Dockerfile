FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.11 /uv /bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PATH="/code/.venv/bin:$PATH"

RUN useradd --system --create-home --uid 10001 app
WORKDIR /code

# Build context: the repository root (one uv workspace, one lockfile).
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --frozen --no-dev --package blossom-worker --no-install-workspace

COPY packages/domain packages/domain
COPY apps/worker apps/worker
RUN uv sync --frozen --no-dev --package blossom-worker

USER app
CMD ["python", "-m", "blossom.workers.refund_dispatcher"]

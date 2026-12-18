FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.11 /uv /bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PATH="/code/.venv/bin:$PATH"

RUN useradd --system --create-home --uid 10001 app
WORKDIR /code

# Build context: the repository root (one uv workspace, one lockfile).
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --frozen --no-dev --package blossom-db --no-install-workspace

COPY packages/domain packages/domain
COPY packages/db packages/db
RUN uv sync --frozen --no-dev --package blossom-db

USER app
WORKDIR /code/packages/db
CMD ["sh", "scripts/migrate.sh"]

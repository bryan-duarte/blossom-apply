FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.11 /uv /bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PATH="/code/.venv/bin:$PATH"

RUN useradd --system --create-home --uid 10001 app
WORKDIR /code

COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --frozen --no-dev --no-install-project

COPY core_banking_mock ./core_banking_mock

USER app
EXPOSE 8100
CMD ["uvicorn", "core_banking_mock.main:app", "--host", "0.0.0.0", "--port", "8100"]

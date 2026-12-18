# Blossom refund review

A credit-union support tool. A member (Ana) writes in, an AI agent investigates fee-refund requests and drafts a refund request, and staff (Luis, and a supervisor over Luis's limit) approve or reject it. The agent never moves money.

## Run it

```bash
cp .env.example .env   # add your API keys
docker compose up --build
```

| Service | URL |
| --- | --- |
| Web app | http://localhost:5173 (`/ana`, `/luis`, `/rules`, `/roles`) |
| API | http://localhost:8000 (`/docs` for OpenAPI) |
| Core-banking mock | http://localhost:8100 |

Without API keys the stack still starts, but screening, the agent and embeddings are off.

## Repository layout

```
apps/
  api/                 FastAPI app: routers and error handlers (the only code that imports FastAPI)
  worker/              Refund dispatcher (outbox → core banking)
  web/                 React + TanStack Router front end
  core-banking-mock/   Simulated core banking: member profile and refunds
packages/
  domain/              Feature modules, contracts, clients, shared core (settings, DB engines, AWS)
  db/                  Alembic migrations (core, ops), seed data and setup scripts; the `migrate` job
  api-client/          TypeScript types generated from the API's OpenAPI schema
infra/postgres/        Database init script (creates the three databases)
```

The Python code is one `blossom` namespace package split across `packages/domain`, `apps/api` and `apps/worker`. One uv workspace and one lockfile hold every Python package. One pnpm workspace holds the JavaScript packages, and Turborepo runs their tasks.

Where to find the parts the brief names:

| Brief | Location |
| --- | --- |
| `api` | `apps/api/src/blossom/api/` |
| `agents`, `tools` | `packages/domain/src/blossom/modules/investigation/` (`agent.py`, `tools.py`, `prompts.py`) |
| `db` | `packages/db/` (migrations, seed) and `packages/domain/src/blossom/core/db/` (engines, schemas) |

## Architecture rules

[import-linter](https://import-linter.readthedocs.io/) enforces these rules (see the root `pyproject.toml`):

- Only `blossom.api` imports FastAPI.
- `blossom.contracts` holds leaf DTOs and imports nothing from the app.
- `blossom.core` is shared infrastructure and imports no feature code.
- Feature modules are independent. They talk to each other only through `blossom.clients`.
- The API never imports module internals.
- Shared packages never import the apps.

## Develop

```bash
make install   # uv sync + pnpm install
make check     # every quality gate; CI runs the same target
make help      # all tasks
```

After you change an API schema, run `make api-client` and commit the generated files. `make check` fails if they are out of date.

Install the git hooks once with `uv run pre-commit install`.

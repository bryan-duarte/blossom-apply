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
  domain/              Feature modules (each with its contract and client), prompts, shared core
  db/                  Alembic migrations (core, ops), seed data and setup scripts; the `migrate` job
  api-client/          TypeScript types generated from the API's OpenAPI schema
infra/postgres/        Database init script (creates the three databases)
```

The Python code is one `blossom` namespace package split across `packages/domain`, `apps/api` and `apps/worker`. One uv workspace and one lockfile hold every Python package. One pnpm workspace holds the JavaScript packages, and Turborepo runs their tasks.

Where to find the parts the brief names:

| Brief | Location |
| --- | --- |
| `api` | `apps/api/src/blossom/api/` |
| `agents`, `tools` | `packages/domain/src/blossom/modules/investigation/` (`agent.py`, `tools.py`) |
| `prompts` | `packages/domain/src/blossom/prompts/`, one prompt class per file, grouped by feature |
| `db` | `packages/db/` (migrations, seed) and `packages/domain/src/blossom/core/db/` (engines, schemas) |

## Architecture rules

[import-linter](https://import-linter.readthedocs.io/) enforces these rules (see the root `pyproject.toml`):

- Only `blossom.api` imports FastAPI.
- Each feature module owns a public `contract.py` (leaf DTOs) and `client.py` (the Protocol other modules call). Everything else in a module is private.
- Feature modules are independent. They import only the `contract.py` and `client.py` of another module.
- `blossom.core` is shared infrastructure. It imports no feature module, not even a contract.
- `blossom.prompts` holds every prompt. It imports only module contracts and core, also through other imports.
- The API imports only module contracts (and `modules/cases/detail.py`) and the container, also through other imports. Each container field is the inbound Protocol of a module's `client.py`, so a router can call only the use cases it declares (mypy checks it).
- Shared packages never import the apps.

## Prompts

Every prompt is a frozen dataclass in `blossom/prompts/<feature>/`, one prompt per file, as in panoptico. The typed fields are the values the text needs, `prompt_str` gives the text, and `version` goes up each time the text changes. Jev prompts subclass `QuestionsPromptBase` and also give the typed `questions`.

## Develop

```bash
make install   # uv sync + pnpm install
make check     # every quality gate
make help      # all tasks
```

After you change an API schema, run `make api-client` and commit the generated files. `make check` fails if they are out of date.

Install the git hooks once with `uv run pre-commit install`.

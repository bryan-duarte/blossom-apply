# Common tasks. Run `make help` to list them.
PY_TYPED := packages/domain/src apps/api/src apps/worker/src evals/src apps/mcp/src packages/testkit/src
# Python tasks that read the main databases from your machine: the compose host becomes localhost.
HOST_DB_ENV = $(shell sed -n 's/@postgres:5432/@localhost:5432/p' .env 2>/dev/null)

.PHONY: mcp-tests help install up down lint typecheck format-check build api-client check-api-client check \
	test test-integration \
	eval-db evals evals-validate candidates compare-models mcp e2e e2e-report

help: ## List the tasks
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*## "}; {printf "  %-18s %s\n", $$1, $$2}'

install: ## Install Python and JavaScript dependencies
	uv sync
	pnpm install

up: ## Start the whole stack with Docker
	docker compose up --build

down: ## Stop the stack
	docker compose down

lint: ## Ruff, import-linter, ESLint
	uv run ruff check .
	uv run ruff format --check .
	uv run lint-imports
	pnpm lint

typecheck: ## mypy and tsc
	uv run mypy $(PY_TYPED)
	uv run mypy apps/core-banking-mock/core_banking_mock
	pnpm typecheck

format-check: ## Prettier
	pnpm format:check

build: ## Build the web app
	pnpm build

api-client: ## Generate packages/api-client from the API's OpenAPI schema
	uv run python apps/api/scripts/export_openapi.py > packages/api-client/openapi.json
	pnpm --filter @blossom/api-client generate

check-api-client: api-client ## Fail if the generated API client is out of date
	git diff --exit-code -- packages/api-client

check: lint typecheck format-check build check-api-client ## Every quality gate

test: ## Unit tests: the refund rules and the decision policy (no container)
	uv run pytest -m "not integration"

test-integration: ## Integration and API tests on Postgres and WireMock (TESTS.md); it starts both
	docker compose --profile test up -d --wait postgres wiremock
	uv run pytest -m integration

eval-db: ## Create, migrate and seed the eval databases (needs the stack up)
	uv run python packages/db/scripts/prepare_eval_db.py

evals: eval-db ## Paid: run the golden cases through the full pipeline and print the pass rate
	uv run blossom-evals run $(ARGS)

evals-validate: ## Check the golden dataset files (no paid call)
	uv run blossom-evals validate

candidates: ## Review eval candidates: ARGS="list", "accept <id> --as S02", "discard ...", "export"
	env $(HOST_DB_ENV) uv run blossom-evals candidates $(ARGS)

compare-models: eval-db ## Paid: model mix against Sonnet 5.5 only; the result shows on /advanced
	env $(HOST_DB_ENV) uv run blossom-evals compare $(ARGS)

mcp: ## Run the analyst MCP server on your machine (http://localhost:8200/mcp)
	env $(HOST_DB_ENV) CORE_BANKING_URL=http://localhost:8100 uv run python -m blossom.mcp

e2e: ## Playwright UI and MCP Inspector checks against the compose stack; it starts the stack and seeds two cases
	pnpm --filter @blossom/e2e exec playwright install chromium
	pnpm --filter @blossom/e2e test

e2e-report: ## Open the HTML report of the last e2e run, with a screenshot per step
	pnpm --filter @blossom/e2e report

mcp-tests: ## Only the MCP Inspector checks of the e2e suite (one screenshot per step in the report)
	pnpm --filter @blossom/e2e exec playwright install chromium
	pnpm --filter @blossom/e2e test:mcp

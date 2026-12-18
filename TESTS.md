# Tests

This file gives the rules of the Blossom test suite. Read it before you write, move or delete a test.
Each rule has a number. Reviews cite the number.

## The three tiers

| Tier | What it proves | Where | Needs | Command |
|---|---|---|---|---|
| Unit | Logic in one module, with no I/O: the refund rules, the decision policy | `<package>/tests/unit/` | Nothing | `make test` |
| Integration | A module with its real database and the wire formats of its partners; the API through real HTTP | `<package>/tests/integration/` | Docker: Postgres and WireMock | `make test-integration` |
| E2E | The running product, as a staff member and as an agent see it | `tests/e2e/` | The whole Compose stack | `make e2e` |

The evals (`make evals`) are not tests. They measure the agent against the golden cases and cost money.

## Where a test goes

```mermaid
flowchart TD
  start[New behavior to test] --> io{Does it read or write a database or call another host?}
  io -- No --> unit[Unit test]
  io -- Yes --> ui{Does it need the browser or the MCP Inspector?}
  ui -- No --> integ[Integration test on Postgres and WireMock]
  ui -- Yes --> e2e[E2E test]
```

```
packages/domain/tests/unit/test_<module>.py
packages/domain/tests/integration/test_<module>.py
apps/api/tests/integration/test_<router>_api.py
packages/testkit/src/blossom_testkit/   # all shared Python test code: the pytest plugin and helpers
testing/wiremock/mappings/              # the WireMock answers for core banking and Jev
tests/e2e/specs/<flow>.spec.ts          # Playwright
```

## Containers

The integration tier uses two containers of `docker-compose.yml`:

| Service | Profile | Host port variable (default) | Used by |
|---|---|---|---|
| `postgres` | none | `POSTGRES_PORT` (5432) | Every integration test |
| `wiremock` | `test` | `WIREMOCK_PORT` (8089) | Core banking and Jev in the integration tests |

- The tests use their own databases in that Postgres: `blossom_test_core`, `blossom_test_ops` and `blossom_test_agents`. The plugin creates and migrates them at the start of each run, so the data of `make up` stays as it is.
- To run the tests next to another stack on the same machine, give each checkout its own `COMPOSE_PROJECT_NAME`, `POSTGRES_PORT` and `WIREMOCK_PORT`. The plugin reads the same variables.
- The tests read the role passwords from `.env`. Copy `.env.example` to `.env` first.

Run one file: `uv run pytest packages/domain/tests/integration/test_refund_queries.py`.

## WireMock lanes

- A base URL has the form `http://localhost:<WIREMOCK_PORT>/lanes/<scenario>/<service>`, for example `.../lanes/flagged/core-banking`. `containers.lane("core-banking", "flagged")` builds it.
- The scenario in the path selects the answer, so each test picks its own case and no test changes WireMock for another test.
- `core-banking`: `ok`, `flagged` (fraud flag and unpaid debts), `not-found`, `refused` (a refund refused with 422).
- `jev`: `ok` (a calm fee refund request), `threat`, `partial` (questions with no answer).
- Every service: `server-error`, `malformed` (a body that is not JSON) and `connection-reset`.
- WireMock reads the mappings when it starts. After you add a mapping, run `docker compose restart wiremock`.

## Tools

| Tool | What it does in this suite |
|---|---|
| pytest with the `blossom_testkit` plugin | Runs the tests. The plugin sets the `integration` marker from the folder and gives the fixtures: `containers`, `test_databases`, `wiremock`, `member_id`, `core_admin_engine`, `ops_admin_engine`, `agent_core_sessions`. |
| anyio (pytest plugin) | Runs the async tests. Put `pytestmark = pytest.mark.anyio` in each async test file. pytest-asyncio is off (`-p no:asyncio`). |
| `pytest.mark.parametrize` | Runs one test body on many inputs: limits, empty values, failed hosts. |
| pytest-timeout | Stops a test that hangs (120 s). |
| WireMock | Answers for every outside HTTP host: core banking and Jev. |
| httpx `ASGITransport` | Sends real HTTP requests to the FastAPI app, with its lifespan, its middleware and its error handlers. |
| Playwright | Drives the web app and the MCP Inspector (`tests/e2e/`). |

## Rules

Read rules 12 to 16 first. They tell what a test is for. The other rules tell how to write it.

### Structure

1. Put each Python test in `<package>/tests/unit/` or `<package>/tests/integration/`. The folder sets the tier.
2. Name a test file after the module that it tests. Do not name a file after a bug or a ticket.
3. Give each test file a basename that is unique in the repository.
4. Put shared test code in `packages/testkit`. Do not add a `conftest.py`. Do not edit `sys.path`.

### Test doubles

5. Do not write a fake, a stub or a mock of a repository, a database session or an HTTP client. Use the test databases on Postgres.
6. Use WireMock for every outside host. Add a mapping in `testing/wiremock/mappings/` and select it with a lane.
7. Do not use `unittest.mock`, `respx` or httpx `MockTransport`.

### Isolation and determinism

8. Use the `member_id` fixture in each integration test, and seed only rows of that member. Assert only on that member's rows.
9. Do not empty a table, and do not assert on a whole table or on the count of all rows.
10. Do not sleep for a fixed time. Do not skip a test, and do not mark a test as flaky. Fix the test or delete it.

### Writing a test

11. Name a test as a sentence about the behavior: `test_a_block_wins_over_a_review`. Test one behavior in each test. Separate arrange, act and assert with one blank line. Do not put `if`, `for` or `try` in a test body.

### What a test is for

12. Test behavior, not implementation. Assert only on results that a caller can see: the return value or the raised error, the HTTP status and body, the rows of the test member. Do not assert on the order of internal calls or on a private helper.
13. Before you add an assertion, ask: can a correct refactor make it fail? If yes, change it to a visible result.
14. Write each test to find a defect. Before you write it, name the bug that it can catch: a wrong filter that lets another member's rows through, an off-by-one at a limit, a failed host that the code hides, a retry that does not return the first result. If you cannot name a bug, do not write the test.
15. Test the inputs where code breaks: the limit and one cent over it, an empty value, a row of another member, a host that fails or answers with bad data, a second call of the same operation. One test is enough for the normal path.
16. Make sure that a new test can fail. Write it before the fix and see it fail, or break the code under test for a moment (invert a condition, remove a filter) and see the test fail. A test that still passes against broken code is not done.

## Writing a test, step by step

1. Read the code under test and its callers. Write down the behavior that a caller can see (rule 12).
2. Name the defect that the test can catch (rule 14).
3. Find the tier with "Where a test goes".
4. List the inputs where the code breaks (rule 15). Use `parametrize` for them.
5. Use the real dependency: the test databases or a WireMock lane (rules 5 and 6).
6. Write the test (rule 11).
7. Prove that the test can fail (rule 16).
8. Run `make test`. If the change touches a database or another host, also run `make test-integration`.
9. If a test finds a real bug, fix the code in the same change and describe the bug in the PR body.

## Reviewing a test

1. Ask which defect the test can catch (rule 14). If the answer is "none", report it.
2. Check that each assertion is on a visible result (rules 12 and 13).
3. Check that the inputs reach the edges (rule 15).
4. Check the test doubles (rules 5 to 7) and the isolation (rules 8 to 10).
5. When a change edits a test together with the code, check that the test still fails on the old defect.

## CI

| Workflow | Job | Runs |
|---|---|---|
| `ci.yml` | `checks` | `make check`: ruff, mypy, import-linter, ESLint, Prettier, tsc, the build and the API client check |
| `ci.yml` | `tests` | `make test`, then `make test-integration` on the Compose `postgres` and `wiremock` services |

CI runs on each pull request to `main` and on each push to `main`. The e2e tier and the evals do not run in CI: they need the whole stack and paid model keys.

# Research notes for stage 1 (2026-12-17)

Facts from official docs, released package source, and the owner's `belo-hackathon` / `blinka-hackathon` repos. Each item says what it changes in the plan.

## Versions (latest stable on 2026-12-17)

| Package | Version |
| --- | --- |
| deepagents | 0.7.53 (needs langchain>=1.6, langgraph>=1.3.3, langchain-anthropic>=1.9.1) |
| langgraph / langchain / langchain-anthropic | 1.3.4 / 1.7.0 / 1.9.1 |
| langgraph-checkpoint-postgres | 3.3.0 |
| langsmith / anthropic | 0.18.0 / 2.22.0 |
| fastapi | 0.168.3 (native SSE since 0.135) |
| SQLAlchemy / pgvector-python | 2.1.10 / 0.5.1 |
| aiobotocore | 3.10.0 |
| typesafe-sdk | 0.7.6 |
| Vite / React / TanStack Router / TanStack Query / Tailwind | 8.4 / 19.3 / 1.171 / 5.108 / 4.3 |
| Postgres image | `pgvector/pgvector:1.0.0-pg17-trixie` (pin it; `pg17` tag moved to pgvector 1.0 on 2026-12-08) |

## Deep Agents + LangGraph

- `create_deep_agent(model, tools, system_prompt, middleware, subagents, interrupt_on, response_format, checkpointer, store, ...)`.
- Default tools: `ls, read_file, write_file, edit_file, glob, grep, execute, task`. **`write_todos` is no longer default** → add `TodoListMiddleware()` if we want planning.
- Hide built-ins with `register_harness_profile(..., HarnessProfile(excluded_tools=...))` or `FilesystemMiddleware(tools=[...])`. No built-in profile for `claude-haiku-5-5`.
- HITL: `interrupt_on={"tool": {"allowed_decisions": ["approve","edit","reject"]}}`. Resume: `Command(resume={"decisions": [...]})`, same `thread_id`.
- **Race:** OSS LangGraph has no per-thread lock. Two concurrent resumes can both run the approved tool. Fix: per-thread advisory lock + check that the pending interrupt id matches + idempotent gated tool.
- On resume the node re-runs from its start: code before `interrupt()` must be idempotent.
- `AsyncPostgresSaver` on a psycopg pool with `autocommit=True, prepare_threshold=0, row_factory=dict_row`; call `setup()` once. Separate DB = separate conn string.
- Streaming: `astream(stream_mode=["updates","messages","custom"], subgraphs=True, version="v2")`. Tokens in `AIMessage.usage_metadata`. Interrupts in `data["__interrupt__"]`.
- `ChatAnthropic.timeout` default is **None** → always set it. `AnthropicPromptCachingMiddleware` is on by default in deepagents.
- LangSmith: env vars only (`LANGSMITH_TRACING`, `LANGSMITH_API_KEY`, `LANGSMITH_PROJECT`). `wrap_anthropic(AsyncAnthropic())` for raw SDK calls.

## Bedrock Guardrails + embeddings + RAG

- `ApplyGuardrail(source="INPUT", content=[{"text":{"text":...}}])` → `action`, `outputs[0].text` (masked text), `assessments[]`.
- **Pitfall:** if PROMPT_ATTACK is `BLOCK`, the response has only the canned message and we lose the masked text. → Set PROMPT_ATTACK `inputAction: "NONE"` (detect mode) and read `contentPolicy.filters[type=PROMPT_ATTACK].detected`.
- `assessments[].piiEntities[].match` holds the **raw PII** → never log raw assessments.
- Tier `STANDARD` = better prompt-attack detection + Spanish support, needs cross-Region profile `us.guardrail.v1:0` (data may leave the Region). `CLASSIC` = default.
- Create with boto3 `create_guardrail` + `create_guardrail_version`; pin a numeric version.
- Use **aiobotocore** directly (aioboto3 is stale, pins old aiobotocore).
- Titan Text Embeddings V2: `amazon.titan-embed-text-v2:0`, dims 1024/512/256, `normalize: true`, one text per call.
- Hybrid search: hand-written SQL (pgvector HNSW cosine + `tsvector` GIN + `websearch_to_tsquery` + RRF k=60). langchain-postgres does RRF in Python and owns its schema → skip it.

## Jev (TypeSafe) on OpenRouter

- Endpoint: **`POST https://openrouter.ai/api/v1/decisions`** (`/api/alpha/decisions` is the old route).
- Pin **`typesafe/jev-1.16`** (LTS until 2028-12, $0.021/M input until 2026-12-31 then $0.042; output free).
- Question types: `noul` (yes/no, P(yes)), `choice` (pick one + probabilities), `score` (ordered scale), `box`. No `rank`. Any answer may be `refusal`.
- Practice: one snap judgment per question; combine in our own code; `noul` ≥0.7 yes, ≤0.3 no, between → human; fail closed on refusal/missing.
- Response has `usage.cost` and the dated snapshot in `model` → log both.

## Frontend + FastAPI

- Vite `react-ts` template now ships oxlint + TypeScript 7. The test requires ESLint + Prettier, and typescript-eslint needs TS < 6.1 → **pin `typescript@~6.0.3`** and add ESLint flat config.
- TanStack Router: plugin before `react()` in `vite.config.ts`. Tailwind v4: `@tailwindcss/vite` + `@import "tailwindcss";`.
- TanStack Query: create the idempotency key when the user acts (in mutation variables), not inside `mutationFn`. Use `scope: { id: "case-<id>" }` to serialize mutations per case.
- SSE: FastAPI native `fastapi.sse.EventSourceResponse` (no `sse-starlette`). Client: `EventSource` + `queryClient.setQueryData`.
- slowapi: in-memory per process; Redis needed for multi-worker.

## Idempotency and races (Postgres)

- **One active run per case:** partial unique index `agent_runs(case_id) WHERE status IN ('queued','running')` + lease/heartbeat.
- **Decision safe to send twice:** `idempotency_keys(principal, key, request_hash, status, response)`; `INSERT ... ON CONFLICT DO NOTHING`; same hash → replay, different hash → 422, in progress → 409; compare-and-set `UPDATE cases ... WHERE status=:expected AND version=:v RETURNING`.
- **Refund exactly once:** outbox row `refunds(case_id UNIQUE, idem_key)` in the decision transaction; worker claims with `FOR UPDATE SKIP LOCKED`, no row lock during HTTP; core-banking mock de-duplicates on `idem_key`; reconcile at startup.
- IETF Idempotency-Key header draft -09: 400 missing, 409 in flight, 422 key reused with other payload.

## From belo / blinka (reuse)

- **Neither repo uses Jev.** Belo uses the OpenAI Decisions API (`gpt-6-luna`); Blinka uses an LLM checker. Their typed-question wrapper ports to Jev with small changes.
- Reuse: typed-question DTOs with "safe default when missing"; pure rule functions with IDs and BLOCK/REVIEW/PASS, a crashing rule → REVIEW; "the agent never moves money"; checker that can only raise the verdict; CAS state machine; idempotent transfer reference + reconcile at startup; `asyncio.shield` on money calls; guardrail Protocol with chunking; import-linter contracts; run-event recorder + Postgres NOTIFY for live UI; test DB isolation; `ScriptedChatModel` for agent tests.
- Avoid: clients without timeouts, session-level advisory locks (use `pg_advisory_xact_lock`), guardrail calls on static strings, duplicate class names across contracts.

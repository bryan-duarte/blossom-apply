# Stage 2 backlog

Items moved out of stage 1. Tag **[required]** = in the test's mandatory list (must ship before submission). Tag **[bonus]** = in section 06 "Bonus points". Tag **[owner]** = asked by the owner.

## Tests and quality

- [ ] **[required]** Unit tests (pytest) for data queries: posting order, refund history in last 12 months, fee detection.
- [ ] **[required]** Unit tests for decision rules: refund limits, good standing, approval limit, safety-net risk rules.
- [ ] **[required]** One API test (for example, `POST /cases/{id}/decision` sent twice gives one refund).
- [ ] **[required]** Frontend unit tests with Vitest.
- [ ] **[required]** pre-commit hooks: ruff (lint + format), mypy, ESLint, Prettier (configs can exist from stage 1).
- [ ] **[required]** CI (GitHub Actions) runs all quality gates plus the tests.
- [ ] **[bonus]** Playwright end-to-end: happy path + one failure (for example, LLM down → manual review).

## Evals

- [ ] **[bonus]** At least 10 eval cases (refund, no refund, edge cases: two fees on one day, refund limit reached, unpaid debt, fraud flag, Spanish message, prompt injection, fee not found) and a script that prints the pass rate.
- [ ] **[bonus]** Feedback loop: when Luis edits or rejects a draft, the case becomes a new eval.
- [ ] **[owner]** Evals for the Jev screening decisions (topic + scam signals) and for the guardrail layer.

## Observability and cost

- [ ] **[bonus]** Structured logs with a request id.
- [ ] **[bonus]** Latency and tokens per agent step and per tool call.
- [ ] **[owner]** LangSmith tracing turned on (env vars + `wrap_anthropic` for direct SDK calls).
- [ ] **[bonus]** Cost per case shown in the UI.
- [ ] **[bonus]** Prompt caching where it helps (system prompt + policy context).
- [ ] **[bonus]** Model per step: fast, cheap model to classify, stronger one only to write the reply, with the savings measured.

## Personal data

- [ ] **[bonus]** PII masked in logs (log filter), not only in prompts (prompt masking is in stage 1).
- [ ] **[bonus]** Full values shown only where Luis needs them (for example, a "show" control on the account number), and that action is audited.

## Language and UX

- [ ] **[bonus]** Detect Spanish or English and reply in the same language and tone.
- [ ] **[owner]** Multi-language support: add `es` to the UI catalog, the reason-code catalog and the policy documents (stage 1 is English-only but built for it).

## Datasets from Luis's decisions

- [ ] **[owner]** Export approved / edited / rejected refund requests (with reason codes, evidence and the final reply) as a dataset for evals and prompt tuning.
- [ ] UI polish pass: subtle motion, empty / loading / error states, copy review for plain language.

## Platform

- [ ] **[bonus]** Tools exposed as an MCP server.
- [ ] **[bonus]** Deployment: a public URL with a health check.

## Deliverables (not code)

- [ ] **[required]** System design diagram: cloud, backend, frontend, database, production-ready version.
- [ ] **[required]** Agent flow diagram: structure, system prompts, tool calls, fallbacks, handoffs.
- [ ] **[required]** End-to-end demo (live, video in the repo, or deployed).
- [ ] Short write-up of Jev: what it is, where it fits, what it saved (the "learning speed" criterion).

## Already in stage 1 (not here)

Bonus items that stage 1 covers because the owner's design depends on them: Jev, prompt injection layer, policy search (RAG), audit trail, PII masking in prompts, live agent steps (SSE).

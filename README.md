<p align="center">
  <img src="assets/readme/hero.webp" alt="A navy card with a fee receipt, a frosted glass panel and a terracotta sphere" width="100%">
</p>

<h1 align="center">Blossom refund review</h1>

<p align="center">
  An AI assistant that investigates fee refund requests for a credit union,<br>
  and a single screen where a staff member makes the final call in seconds.
</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.12-001D3D?style=flat-square">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-001D3D?style=flat-square">
  <img alt="LangGraph" src="https://img.shields.io/badge/LangGraph%20%2B%20deepagents-001D3D?style=flat-square">
  <img alt="React" src="https://img.shields.io/badge/React%20%2B%20TanStack-001D3D?style=flat-square">
  <img alt="Postgres" src="https://img.shields.io/badge/Postgres%20%2B%20pgvector-001D3D?style=flat-square">
  <img alt="Claude" src="https://img.shields.io/badge/Claude%20Haiku%205.5-DC634B?style=flat-square">
  <img alt="Jev" src="https://img.shields.io/badge/Jev%201.16-DC634B?style=flat-square">
</p>

---

Ana's debit card paid a $60 bill with $20 in her account. Her $1,400 paycheck arrived the same day, but the nightly run posted the bill first, charged a $35 Courtesy Pay fee, and only then added the paycheck. She writes: *"My paycheck came the same day. Can you refund this?"*

Today Luis handles that message across two systems, a policy binder and a supervisor. In this project the assistant does the reading and Luis does the deciding. The assistant can look at everything and move nothing; the refund only happens when a person clicks Approve.

<p align="center">
  <img src="assets/readme/luis-case.webp" alt="The case page Luis sees: the case list, the member's message and the checks in the work area, and a decision rail with a $35 refund recommendation, 8 of 8 rules passed, the reply and the approve and reject buttons" width="100%">
  <br><sub>The case page. The recommendation, the evidence and the one button Luis needs are on the first screen.</sub>
</p>

## Run it

```bash
cp .env.example .env   # add your API keys
docker compose up --build
```

Sign in with `DEMO_EMAIL` and `DEMO_PASSWORD` from `.env`. The "Test mode" bar at the top switches between Ana (member), Luis (reviewer) and Marta (admin).

| Service | URL |
| --- | --- |
| Web app | http://localhost:5173 (`/ana`, `/luis`, `/rules`, `/documents`, `/roles`, `/advanced`) |
| API | http://localhost:8000 (OpenAPI at `/docs`) |
| Core banking mock | http://localhost:8100 |
| MCP server | http://localhost:8200/mcp (one bearer token per staff member, see [apps/mcp/README.md](apps/mcp/README.md)) |

Without API keys the stack still starts. The safety filter, the assistant and the policy embeddings stay off, and every new case goes to a person with the reason shown.

## How the flow works

<p align="center">
  <img src="assets/readme/flow.webp" alt="Three glass tiles: a message, a stack of evidence cards, and a terracotta sphere with a check mark" width="70%">
</p>

The flow is sequential with gates. Each gate can stop the case and send it to a person, and every stop carries a reason Luis can read. Cheap, typed checks run first; the language model only runs when the case is clearly a fee refund and low risk.

```mermaid
flowchart TD
    M([Member message]) --> G[Safety filter<br/><sub>Bedrock Guardrails: prompt attacks, masks personal data</sub>]
    G -->|blocked or down| P
    G --> J[Typed screening<br/><sub>Jev 1.16: topic, language, injection and risk signals</sub>]
    J --> S[Screening rules S01 to S06<br/><sub>plain code, no model</sub>]
    S -->|not a fee refund, or not low risk| P
    S -->|fee refund, 70%+ sure, low risk| A

    subgraph A [Investigation agent, Claude Haiku 5.5, Sonnet 5.5 as fallback]
        direction TB
        T1[get_case] --> T2[list_fee_day_transactions<br/>in posting order]
        T2 --> T3[get_refund_history<br/>get_member_standing<br/>get_refund_rules]
        T3 --> R[policy-researcher subagent<br/>search_policies]
        R --> D{Decide}
    end

    D -->|create_refund_request| C[Checks in code<br/><sub>rules R01 to R08, quotes must match the policy text word for word, Jev evidence check</sub>]
    C -->|fails twice| P
    D -->|hand_off_to_person| P
    C -->|passes| L[[Luis approves, edits or rejects]]
    L -->|over $50| SUP[[An admin approves too]]
    L -->|approved| O[(Outbox)]
    SUP --> O
    O --> W[Worker] --> CB[Core banking<br/>posts the refund]
    P[[Needs a person<br/>with the reason in plain words]]

    classDef navy fill:#001D3D,stroke:#001D3D,color:#FFFFFF
    classDef clay fill:#EFEEED,stroke:#001D3D,color:#001D3D
    classDef terra fill:#DC634B,stroke:#DC634B,color:#FFFFFF
    class G,J,S,C,W clay
    class L,SUP,CB navy
    class P terra
```

The agent is built with LangChain `deepagents` on LangGraph, with a Postgres checkpointer. Its system prompt and every other prompt live in [packages/domain/src/blossom/prompts/](packages/domain/src/blossom/prompts/), one versioned dataclass per file.

## How each requirement is met

### Agentic logic: act, ask, stop, hand off

The agent acts only through tools. It can read the case, the fee day in posting order, past refunds, the member's standing and the current rules. To finish it must call one of two tools: `create_refund_request` or `hand_off_to_person` with a reason such as `fee_ambiguous`, `fraud_flag` or `tool_unavailable`.

A proposal does not reach Luis on the model's word. Code re-checks it against eight rules (fee found, same-day deposit, at most 2 refunds in 12 months, no unpaid debts, no fraud flag, within the approval limit, low screening risk, confidence of at least 75%). Every policy quote must match a stored policy chunk exactly. A second Jev call then checks that the evidence supports the proposal. If any check fails the agent gets one try to fix it, and after that the case goes to a person.

A run is capped at 25 tool calls and 15 model calls. A run that ends without an outcome also goes to a person.

Luis can also ask the assistant follow-up questions on the case page. The same safety filter reads each question first.

### One page for Luis

The page shows the state at the top and the next step right under it. Luis sees the amount, how sure the assistant is, how many rules passed, past refunds and who has to approve. One sentence says what Approve does: "Approve sends $35.00 to the member and the reply below. Nothing moves until you approve."

The decision rail on the right keeps the recommendation, the reply he can edit and the Approve and Reject buttons in one place. The work area on the left holds the evidence in tabs, in the order he would check it: Overview has the member's message, what the checks found and each rule with a link to the transactions behind it; Transactions has the fee day in posting order with the fee marked; Policy has the text the assistant quoted. The Assistant tab shows each assistant step live, the cost of the run, a chat to ask about the case and the decision history.

<table>
  <tr>
    <td width="50%"><img src="assets/readme/luis-manual.webp" alt="A case that needs a person: the decision rail shows the reason first and a button to run the assistant again"></td>
    <td width="50%"><img src="assets/readme/ana.webp" alt="Ana's activity screen with her $35 Courtesy Pay fee open: the In review badge, a live status line and the day in posting order"></td>
  </tr>
  <tr>
    <td><sub>When the assistant stops, the reason comes first, in plain words.</sub></td>
    <td><sub>Ana's side: she disputes a fee from her activity list and sees each step of the review live.</sub></td>
  </tr>
</table>

The copy follows [DESIGN.md](DESIGN.md): no internal terms or IDs on screen, roles shown as Reviewer, Admin, Assistant and Member, and every consequence sentence has to be true in the backend. The palette is Navy `#001D3D`, Clay `#EFEEED`, Terracotta `#DC634B` and White, plus greys and two status colors.

### Approval limits and the second approver

Admins set the rules on `/rules`: refunds allowed per year, the reviewer limit ($50 by default), the admin limit and the confidence the assistant needs. Every save makes a new version, and open requests show which version they were checked against. Over the reviewer limit, Luis's approval moves the case to "Waiting for an admin", and a different person has to approve it.

<p align="center">
  <img src="assets/readme/refund-rules.webp" alt="The refund rules page with the reviewer and admin approval limits" width="100%">
</p>

### API

| Method | Path | What it does |
| --- | --- | --- |
| `GET` | `/health` | Health check |
| `GET` | `/cases` | The queue |
| `GET` | `/cases/{id}` | One case with its evidence |
| `POST` | `/cases/{id}/run` | Starts the agent flow (202) |
| `POST` | `/cases/{id}/decision` | Approve, edit or reject |
| `GET` | `/runs/{id}/events` | Live run steps over SSE, resumable with `Last-Event-ID` |

The decision endpoint is safe to send twice. It needs an `Idempotency-Key` header, stores the key with a hash of the body, and replays the first response on a repeat. It also checks `expected_version`, so a reviewer who decides on a stale screen gets a clear conflict instead of a double refund.

### The refund is one explicit action

Approving writes the decision and an outbox row in one transaction. A worker sends the outbox to core banking with an idempotency key, retries with backoff up to 8 times, and checks on start whether a refund already posted. The agent never holds the database role that can do this.

### Database and state

Postgres 17 with pgvector, SQLAlchemy (async) and Alembic. The brief's five tables (`conversations`, `messages`, `accounts`, `sub_accounts`, `transactions`) live in the `blossom_core` database. Cases, agent runs, run events, refund requests, decisions and the audit log live in `blossom_ops`, and the agent checkpoints in `blossom_agents`. Everything survives a restart.

The `migrate` service creates the roles, runs both migration trees and seeds Ana plus nine other scenario members and seven policy documents. The agent reads through `agent_ro`, a role with `SELECT` only.

### Fallbacks and errors

| What goes wrong | What Luis sees |
| --- | --- |
| No API key, or the model API is down | The case goes to a person: the assistant is unavailable |
| The model stays busy after retries | Sonnet 5.5 takes over; if that fails too, the case goes to a person |
| A run takes longer than 240 s | The case goes to a person: the assistant took too long |
| The safety filter or Jev is down | The case waits for a person instead of running unchecked |
| The assistant is unsure which transaction is the fee | It hands off with `fee_ambiguous` |
| Confidence under the admin's threshold | Rule R08 fails and the case goes to a person |

Every model call has a 30 s timeout, Jev 10 s, the safety filter 12 s, core banking 5 s, and each database statement 5 s. Model calls retry twice with jittered backoff on 408, 429, 5xx and 529. Pydantic validates every input and errors come back as `{code, message, fields}`. The UI shows a friendly message and never a stack trace. The API is rate limited per client: 60 requests a minute, 10 on routes that change data.

### Security and personal data

Secrets come only from environment variables (Secrets Manager in the AWS task definitions). The agent only sees the message after the safety filter masks personal data. A log filter hides emails, card numbers (Luhn checked), SSNs, phone numbers and long digit runs in every log line. The UI shows account numbers as `••9790`.

Prompt injection meets four layers: the safety filter, the Jev injection signal with the screening rules, an untrusted-content policy in the system prompt, and the rule checks in code.

### Tracing with LangSmith

Every AI step sends a trace to [LangSmith](https://docs.langchain.com/langsmith), under the agent `blossom-refunds`. One investigation is one trace: the deep agent, each Claude call with its tokens and cache hits, each tool, the `policy-researcher` subagent, the Titan embeddings behind the policy search, and the Jev evidence check. A follow-up question from Luis is a second turn of the same LangSmith thread, so the whole conversation about a case reads top to bottom.

<p align="center">
  <img src="assets/readme/langsmith-trace.webp" alt="The LangSmith waterfall of one investigation run: 25 seconds from the first Claude call through get_case, the fee-day transactions, the refund history, the member standing and the rules, the policy-researcher subagent with three policy searches and their Titan embeddings, then create_refund_request with the Jev evidence check. The side panel shows the input prompt, the output with the refund request id and status succeeded, and the metadata: case_id, run_id, run_kind, thread_id and the primary model" width="100%">
  <br><sub>One investigation in LangSmith: 25 s, 42K tokens, $0.002. The waterfall shows the order of the steps and where the time went.</sub>
</p>

| Trace | What it records |
| --- | --- |
| `member-intake` | A new member message: the two `input-guardrail` checks, then `screening` with its `jev-decision`. Ends with the case status, topic and risk |
| `investigation-run`, `follow-up-run` | One agent run, with the LangGraph agent, the model calls, the tools and the subagent under it. Ends with the outcome |
| `evidence-check`, `jev-decision` | The Jev check of a refund request, with the OpenRouter model and its cost |
| `titan-embedding` | One Bedrock embedding: the token count and the cost, never the vector |
| `golden-case-drafter` | The Claude call that drafts an eval case from Luis's feedback |

Each step carries the request, case and run ids, so one filter finds everything about a case. Steps that call a model carry their tokens and cost; for Bedrock and Jev the cost is the one the app computes. [core/tracing.py](packages/domain/src/blossom/core/tracing.py) holds the shared helper.

A trace never holds a member message before the safety filter masks it. The intake and guardrail steps keep only ids and the size of the text, and the follow-up trace keeps the masked question, not the original. Where the member typed a phone number, the trace shows `{PHONE}`.

To turn it on, set these in `.env`. The SDK reads them from the environment, and Docker Compose passes them to the API, the worker and the MCP server:

```bash
LANGSMITH_TRACING=true
LANGSMITH_API_KEY=lsv2_...
LANGSMITH_AGENT_ID=blossom-refunds
LANGSMITH_AGENT_ENVIRONMENT=local   # development, staging or production when deployed
```

Do not also set `LANGSMITH_PROJECT`: with both a project and an agent id set, the SDK drops every trace.

### End-to-end tests

Playwright drives the real stack in Chromium. `make e2e` starts the stack, resets two seeded cases and runs 8 tests: Luis edits the reply and approves a refund, Luis sees a conflict when an admin decided first, and 6 checks of the MCP server through the MCP Inspector (discovery, authentication and roles, read tools and errors, no decision without a confirmation, resources and prompt, and one paid question to the agent).

<p align="center">
  <img src="assets/readme/e2e-report.webp" alt="The Playwright HTML report: 8 of 8 tests passed in 42.9 seconds, with the happy path, the six MCP server checks and the stale decision conflict, each with a View Trace link" width="80%">
  <br><sub>The last run: 8 passed, 0 failed, 42.9 s.</sub>
</p>

<table>
<tr>
<td width="50%"><img src="assets/readme/e2e-web-approve.webp" alt="The web app test at its end: Luis's case page after the approval, with the History entry Approved by Reviewer, reply edited, and the decision rail with Refund on its way and the edited reply"></td>
<td width="50%"><img src="assets/readme/e2e-mcp-inspector.webp" alt="The MCP Inspector test: decide_case without a confirmation returns Cancelled; nothing changed, and get_case shows the case still awaiting a decision"></td>
</tr>
<tr>
<td><sub>The web app test: Luis edited the reply and approved the refund. The History shows the decision and the edit.</sub></td>
<td><sub>The MCP Inspector test: <code>decide_case</code> without a confirmation cancels and the case stays open.</sub></td>
</tr>
</table>

[tests/e2e/RESULTS.md](tests/e2e/RESULTS.md) is the report of this run: what each test checks, its result and its time. `make e2e-report` opens the HTML report of the last run, with a screenshot of each step and a Playwright trace of each test.

### Bonus points

| Item | How |
| --- | --- |
| Jev | Typed decisions for screening, the evidence check, and as the eval judge |
| Evals | 34 golden cases in [evals/golden/](evals/golden/) across refunds, hand-offs, safety, language and policy. `make evals` prints the pass rate and fails under 80% |
| Prompt injection | The four layers above, with 7 safety eval cases |
| Policy search | 7 policy documents, Titan embeddings, hybrid vector and keyword search fused with RRF. The agent quotes the rule it applies |
| Audit | Every decision is stored with who, when, what and why |
| Observability | JSON logs with a request id, run id and case id. Latency, tokens and cost per model call and per tool call. Every AI step traced in LangSmith |
| Personal data | Masked in prompts and logs, shown in full only where Luis needs it |
| Feedback loop | When Luis edits or rejects, the case becomes an eval candidate. An admin accepts it and `make candidates ARGS="export"` adds it to the golden set |
| Model per step | Jev to sort, Haiku to investigate, Sonnet only as fallback. Savings measured on `/advanced` |
| Language | Detects Spanish or English and replies in the same one |
| Streaming | Each agent step shows live over SSE |
| MCP | The review tools as an MCP server, with a confirmation step before any decision |
| Cost | Cost per case on the case page, Anthropic prompt caching on the agent |
| End-to-end tests | Playwright: the happy path, a stale decision conflict and 6 MCP server checks, [8 of 8 passing](#end-to-end-tests) |

The model mix costs about 92% less than running Sonnet 5.5 on every step, with the same pass rate on the last comparison run (3 cases, so treat it as a first signal):

<p align="center">
  <img src="assets/readme/model-comparison.webp" alt="Model comparison: the mix costs $0.0054 per case against $0.07 for Sonnet only, both at 100% pass rate" width="100%">
</p>

## System design

Locally everything runs in Docker Compose. The plan originally was to deploy this on AWS, but due to time restrictions I used a managed service, [Railway](https://railway.com), to deploy faster. Each Docker Compose service is one Railway service, built from the same Dockerfile. The live app is at https://web-production-ffa7b5a9.up.railway.app.

```mermaid
flowchart LR
    U([Luis and Ana]) --> WEB[Web<br/>React app]
    AG([Staff AI agents]) --> MCP

    subgraph RW [Railway project]
        WEB --> API[API<br/>FastAPI]
        MCP[MCP server]
        W[Refund worker]
        MG[Migrate<br/>one-time job]
        API & MCP & W & MG --> PG[(Postgres 17<br/>pgvector)]
        API & MCP & W --> CB[Core banking<br/>mock]
    end

    subgraph AI [AI services]
        AN[Anthropic<br/>Haiku, Sonnet]
        OR[OpenRouter<br/>Jev]
        BR[Bedrock<br/>Guardrails, Titan]
        LS[LangSmith<br/>traces]
    end

    API & MCP --> AI

    classDef navy fill:#001D3D,stroke:#001D3D,color:#FFFFFF
    classDef clay fill:#EFEEED,stroke:#001D3D,color:#001D3D
    classDef terra fill:#DC634B,stroke:#DC634B,color:#FFFFFF
    class API,MCP,W,MG navy
    class PG,WEB,CB clay
    class BR,AN,OR,LS terra
```

Railway gives each public service (web, API, MCP server) an HTTPS domain. The other services talk on the Railway private network. Postgres keeps the core, ops and agents databases on a Railway volume, and the secrets are Railway variables. Railway cannot mount the Postgres init folder, so [infra/postgres/Dockerfile](infra/postgres/Dockerfile) builds the init scripts into the image.

### The original AWS plan

[infra/aws/](infra/aws/) has the ECS Fargate task definitions, log groups and IAM roles for the API, worker and MCP server; the network, load balancer and database are not scripted yet.

```mermaid
flowchart LR
    U([Luis and Ana]) --> CF[CloudFront + S3<br/>React app]
    U --> ALB[Load balancer + WAF]
    AG([Staff AI agents]) --> ALB
    ALB --> API[API<br/>FastAPI on Fargate]
    ALB --> MCP[MCP server<br/>Fargate]
    API --> RDS[(RDS Postgres 17 + pgvector<br/>core, ops, agents)]
    MCP --> RDS
    W[Refund worker<br/>Fargate] --> RDS
    W --> CB[Core banking]
    API --> BR[Bedrock<br/>Guardrails, Titan embeddings]
    API --> AN[Anthropic API<br/>Haiku, Sonnet]
    API --> OR[OpenRouter<br/>Jev]
    API & W & MCP --> CW[CloudWatch<br/>logs and metrics]
    SM[Secrets Manager] -.-> API & W & MCP

    classDef navy fill:#001D3D,stroke:#001D3D,color:#FFFFFF
    classDef clay fill:#EFEEED,stroke:#001D3D,color:#001D3D
    classDef terra fill:#DC634B,stroke:#DC634B,color:#FFFFFF
    class API,MCP,W navy
    class RDS,CF,ALB,CW,SM clay
    class BR,AN,OR terra
```

## Repository layout

```
apps/
  api/                 FastAPI routers and error handlers
  worker/              Refund dispatcher (outbox to core banking)
  mcp/                 Review tools as an MCP server
  web/                 React + TanStack Router front end
  core-banking-mock/   Simulated core banking
packages/
  domain/              Feature modules, agent, tools and prompts
  db/                  Alembic migrations, seed data and setup scripts
  api-client/          TypeScript types generated from the OpenAPI schema
evals/                 Golden cases, Jev-judged evals and the model comparison
tests/e2e/             Playwright UI tests and MCP Inspector checks
infra/                 Postgres init scripts and AWS task definitions
```

The brief asks for `frontend/` and `backend/`. This repo is a monorepo with one folder per process that deploys on its own:

| Brief | Here |
| --- | --- |
| `frontend` | [apps/web/](apps/web/) |
| `backend` api | [apps/api/](apps/api/) |
| `backend` agents, tools | [packages/domain/src/blossom/modules/investigation/](packages/domain/src/blossom/modules/investigation/) (`agent.py`, `tools.py`) |
| `backend` db | [packages/db/](packages/db/) |
| `evals`, `tests` | [evals/](evals/), [tests/e2e/](tests/e2e/) |

[import-linter](https://import-linter.readthedocs.io/) keeps the boundaries honest: only the API imports FastAPI, feature modules talk to each other only through their `contract.py` and `client.py`, and shared packages never import the apps. The rules are in the root `pyproject.toml`.

## Develop

```bash
make install         # uv sync + pnpm install
make check           # ruff, mypy, import-linter, ESLint, Prettier, tsc and the build
make test            # unit tests: the refund rules and the decision policy
make test-integration # data queries, core banking, screening and the decision API on Postgres and WireMock
make evals           # paid: the golden set through the full pipeline, prints the pass rate
make compare-models  # paid: the model mix against Sonnet 5.5 only, shown on /advanced
make e2e             # Playwright and MCP checks against the running stack
make help            # every task
```

The test tiers and their rules are in [TESTS.md](TESTS.md). CI (`.github/workflows/ci.yml`) runs `make check`, `make test` and `make test-integration` on each pull request.

Install the git hooks once with `uv run pre-commit install`. After you change an API schema, run `make api-client` and commit the generated types; `make check` fails if they are out of date.

## What is still missing

- No demo video in the repo. The app runs on Railway; the AWS task definitions exist, but the AWS load balancer and database are not scripted.
- Traces from `uv run` outside Docker, such as `make evals`, need the `LANGSMITH_*` variables exported in the shell: the app reads `.env` into its settings, not into the process environment.

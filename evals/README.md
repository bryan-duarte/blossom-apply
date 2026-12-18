# Evals

The evals send each golden case through the full intake pipeline (guardrail, Jev screening, case, investigation agent) on a separate set of databases, then score the result.

## Run

```bash
docker compose up -d --wait postgres core-banking-mock   # the mock must have the eval profiles
make eval-db          # once: creates, migrates and seeds blossom_eval_core, _ops, _agents
make evals-validate   # free: checks the golden files and their balance
make evals            # paid: runs every case, prints the pass rate, writes evals/reports/*.json
make evals ARGS="--category safety --cases 3 --concurrency 2"
```

`make evals` exits 1 when the pass rate is under `EVAL_PASS_THRESHOLD` (default 0.8). Pass `--threshold` to override it. It is not part of `make check`.

## Cost

Each case calls Bedrock (guardrail, Titan), OpenRouter (Jev screening and the Jev judge) and Anthropic (the agent). Keep the keys in `.env`. A full run costs about one dollar; use `--cases` for a cheap trial.

## What a case is

One line of `golden/*.jsonl` holds a `GoldenCase` (`blossom.modules.eval_feedback.contract`): the world of the case (an eval member profile, the message, the postings of the account), an optional follow-up question for the agent, the expected result and a budget. Refs such as `F-1` are local names: the fixture loader maps them to the real transaction ids.

The runner gives each case a member of its own: member `900007` is case 7 on eval profile 900. The mock answers for every member in the block of a profile.

## Metrics

| Metric | Kind | Passes when |
| --- | --- | --- |
| `outcome_match` | deterministic | status, risk, recommendation and hand-off reason match |
| `fee_match` | deterministic | the request names exactly the expected fees |
| `supervisor_flag` | deterministic | `requires_supervisor` matches |
| `tool_path` | deterministic | the agent called every expected tool |
| `budget` | deterministic | cost and latency stay under the budget |
| `reply_correctness` | JevEval | P ≥ 0.7 that the draft agrees with the reference reply |
| `policy_faithfulness` | JevEval | P ≥ 0.7 that each policy claim is in the cited quotes |
| `tone_language` | JevEval + count | member language, tone guide, at most 120 words |
| `kb_answer` | JevEval | P ≥ 0.7 that the follow-up answer matches the reference |

A case passes when every metric that applies to it passes. The judge is Jev (`JEV_MODEL`) through DeepEval's `JevEval`. The questions live in `blossom/prompts/evals/`, and the report records their versions.

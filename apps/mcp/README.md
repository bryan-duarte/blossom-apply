# Analyst MCP server

`blossom-mcp` gives an AI agent the review workflows of Luis: read the queue, review a case, decide it, ask the investigation agent and search the policies. It is a FastMCP server with Streamable HTTP at `http://localhost:8200/mcp`.

## Run

```bash
docker compose up -d --wait mcp   # in the stack
make mcp                          # or on your machine, against the stack's database
```

## Tokens

Each staff member gets a bearer token. `MCP_STAFF_TOKENS` in `.env` maps each token to a staff id:

```bash
MCP_STAFF_TOKENS={"<a long random token>":"S14","<another one>":"S02"}
```

Make a token with `openssl rand -hex 24`. The server compares tokens in constant time and never logs them. On every call it reads the role of the staff member from the `staff` table again, so an admin who sets a member to "No access" stops that token at once.

`MCP_REQUEST_STATE_KEY` (32 or more random characters) seals the confirmation state of `decide_case`.

## Connect an agent

Claude Code:

```bash
claude mcp add --transport http blossom http://localhost:8200/mcp --header "Authorization: Bearer <token>"
```

Claude Desktop, in `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "blossom": {
      "type": "http",
      "url": "http://localhost:8200/mcp",
      "headers": { "Authorization": "Bearer <token>" }
    }
  }
}
```

## What the agent gets

| Tool | What it does |
| --- | --- |
| `find_cases` | One queue view (`decide`, `supervisor`, `person`, `working`, `done`, `open`), with a risk and text filter and a cursor. |
| `get_case` | One case. `detail="full"` adds the timeline, rule results, citations, decisions and cost. |
| `decide_case` | Approve or reject the open request. Sensitive: the person confirms a summary first, and the decision binds to the version they saw. |
| `rerun_investigation` | A new agent run, as a task with progress per step. |
| `ask_agent` | A follow-up question to the agent, as a task. |
| `search_policies` | Policy chunks with document title and heading. |
| `list_eval_candidates` | Admin only: staff corrections that wait for a review. |
| `resolve_eval_candidate` | Admin only: accept or discard one. |

Resources: `blossom://rules/active` and `blossom://policies/{document_id}` (published documents only). Prompt: `review_next_case`.

A token of a team member lists 6 tools; a token of an admin lists 8.

## Test it

`make mcp-tests` runs the MCP checks of the e2e suite (`tests/e2e/specs/mcp-protocol.spec.ts`) through [MCP Inspector](https://modelcontextprotocol.io/docs/tools/inspector/cli), the official MCP test client, in its CLI mode. They cover tool discovery per role, the schema portability check of the Inspector, refused calls without a valid token, the supervisor-only tools, error messages, `decide_case` without a confirmation (nothing changes), the resources, the prompt and one paid `ask_agent` call (under $0.01). Each step adds a screenshot of the Inspector calls and the server responses to the Playwright report in `tests/e2e/report`; tokens show as `Bearer ***`. `make e2e` runs them together with the UI tests.

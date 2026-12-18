# End-to-end test results

The last full run of the Playwright suite, for review. [TESTS.md](../../TESTS.md) explains the test tiers and how to write a test.

| | |
| --- | --- |
| Date | 18 December 2026 |
| Command | `make e2e` |
| Browser | Chromium, one worker |
| Stack | The whole Docker Compose stack with real model keys |
| Result | **8 passed, 0 failed, 0 flaky, 0 skipped** |
| Total time | 42.9 s |

<p align="center">
  <img src="../../assets/readme/e2e-report.webp" alt="The Playwright HTML report: 8 of 8 tests passed in 42.9 seconds" width="80%">
</p>

## The tests

| Test | What it checks | Result | Time |
| --- | --- | --- | --- |
| Luis edits the reply and approves a refund | In the web app, Luis edits the reply, adds an eval note and approves $35.00. The history shows "Approved", "reply edited", and the case waits for core banking with one decision | Passed | 2.8 s |
| Luis sees a conflict when an admin decided first | Luis has the case open while an admin approves it through the API. Luis's Approve shows "Someone already decided this case", and the case keeps one decision | Passed | 2.4 s |
| MCP discovery | Each role sees its own tools, with their schemas, the resources and the prompt | Passed | 3.4 s |
| MCP authentication and permissions | A missing or wrong token gets no tools, and a tool call outside the role returns an error | Passed | 1.9 s |
| MCP read tools and errors | The read tools return the case and the policy text. An unknown case, bad input and an unknown resource return errors | Passed | 3.8 s |
| MCP safety | `decide_case` without a confirmation cancels, and the case stays open | Passed | 1.2 s |
| MCP resources and prompt | The server returns its resources and its review prompt | Passed | 1.1 s |
| MCP agent | `ask_agent` answers a policy question with a real model call (paid, under $0.01) | Passed | 9.4 s |

## The web app test

The end of the approve test. Luis approved the $35.00 refund: the rail says "Refund on its way", the reply shows "Edited", and the History in the Assistant tab has "Approved by Reviewer · reply edited".

<p align="center">
  <img src="../../assets/readme/e2e-web-approve.webp" alt="Luis's case page after the approval: the case list, the Assistant tab with the History entry Approved by Reviewer, reply edited, and the decision rail with Refund on its way, 8 of 8 rules passed and the edited reply" width="100%">
</p>

## The MCP Inspector test

The MCP tests drive the official [MCP Inspector](https://github.com/modelcontextprotocol/inspector) in its CLI mode against the MCP server, and the report keeps each command with its output. Here the safety test calls `decide_case` without a confirmation: the server cancels with "Cancelled; nothing changed", and `get_case` shows that the case is still `awaiting_decision`.

<p align="center">
  <img src="../../assets/readme/e2e-mcp-inspector.webp" alt="MCP Inspector CLI output: decide_case returns status cancelled with the message Cancelled; nothing changed, then get_case shows the case still awaiting a decision" width="100%">
</p>

## Run it again

```bash
make e2e          # starts the stack, resets the two e2e cases and runs the suite
make e2e-report   # opens the HTML report: a screenshot per step and a Playwright trace per test
```

The HTML report and the raw results stay on your machine (`tests/e2e/report/` and `tests/e2e/test-results/` are not in git).

import { expect, test } from '@playwright/test'
import { E2E_HAPPY } from '../support/env'
import {
  ANALYST,
  inspect,
  parsedJson,
  SUPERVISOR,
  toolCall,
  toolNames,
  toolResult,
  UNKNOWN_TOKEN,
} from '../support/inspector'
import { mcpStep } from '../support/mcp-evidence'
import { resetE2eCases } from '../support/seed'

// The analyst MCP server, checked through MCP Inspector. No check changes a case: decide_case
// without a confirmation must cancel. Each step adds a screenshot of the calls and responses.
const UNKNOWN_ID = '00000000-0000-4000-8000-000000000099'
const ANALYST_TOOLS = [
  'ask_agent',
  'decide_case',
  'find_cases',
  'get_case',
  'rerun_investigation',
  'search_policies',
]
const SUPERVISOR_TOOLS = [...ANALYST_TOOLS, 'list_eval_candidates', 'resolve_eval_candidate'].sort()
const AGENT_TIMEOUT_MS = 240_000

test.describe('MCP server', () => {
  // The UI specs decide the e2e cases; these checks need the first one open again.
  test.beforeAll(() => resetE2eCases(false))

  test('MCP discovery: tools per role, schemas, resources and prompt', async ({ page }) => {
    await mcpStep(
      page,
      'The analyst sees the six review tools',
      async () => [await inspect(ANALYST, ['--method', 'tools/list'])],
      ([call]) => expect(toolNames(call)).toEqual(ANALYST_TOOLS),
    )
    await mcpStep(
      page,
      'The supervisor also sees the two eval candidate tools',
      async () => [await inspect(SUPERVISOR, ['--method', 'tools/list'])],
      ([call]) => expect(toolNames(call)).toEqual(SUPERVISOR_TOOLS),
    )
    await mcpStep(
      page,
      'Every tool schema passes the Inspector portability check',
      async () => [await inspect(SUPERVISOR, ['--method', 'tools/list', '--strict'])],
      ([call]) => expect(call.exitCode).toBe(0),
    )
    await mcpStep(
      page,
      'The server lists the rules resource, the policy template and the review prompt',
      async () => [
        await inspect(ANALYST, ['--method', 'resources/list']),
        await inspect(ANALYST, ['--method', 'resources/templates/list']),
        await inspect(ANALYST, ['--method', 'prompts/list']),
      ],
      ([resources, templates, prompts]) => {
        expect(resources.stdout).toContain('blossom://rules/active')
        expect(templates.stdout).toContain('blossom://policies/{document_id}')
        expect(prompts.stdout).toContain('review_next_case')
      },
    )
  })

  test('MCP authentication and permissions', async ({ page }) => {
    await mcpStep(
      page,
      'A call without a token is refused',
      async () => [await inspect(null, ['--method', 'tools/list'])],
      ([call]) => {
        expect(call.exitCode).not.toBe(0)
        expect(toolNames(call)).toEqual([])
      },
    )
    await mcpStep(
      page,
      'A call with an unknown token is refused',
      async () => [await inspect(UNKNOWN_TOKEN, ['--method', 'tools/list'])],
      ([call]) => {
        expect(call.exitCode).not.toBe(0)
        expect(toolNames(call)).toEqual([])
      },
    )
    await mcpStep(
      page,
      'The analyst cannot call a supervisor tool',
      async () => [await toolCall(ANALYST, 'list_eval_candidates')],
      ([call]) => expect(toolResult(call).isError).toBe(true),
    )
    await mcpStep(
      page,
      'The supervisor can list the eval candidates',
      async () => [await toolCall(SUPERVISOR, 'list_eval_candidates')],
      ([call]) => expect(toolResult(call).isError).toBe(false),
    )
  })

  test('MCP read tools and errors', async ({ page }) => {
    await mcpStep(
      page,
      'find_cases returns the open e2e case',
      async () => [await toolCall(ANALYST, 'find_cases', ['view=decide'])],
      ([call]) => {
        const result = toolResult(call)
        expect(result.isError).toBe(false)
        expect(JSON.stringify(result.value)).toContain(E2E_HAPPY)
      },
    )
    await mcpStep(
      page,
      'get_case reads the open case, waiting for a decision',
      async () => [await toolCall(ANALYST, 'get_case', [`case_id=${E2E_HAPPY}`])],
      ([call]) => {
        const found = toolResult(call).value?.case as { status?: string } | undefined
        expect(found?.status).toBe('awaiting_decision')
      },
    )
    await mcpStep(
      page,
      'search_policies finds the same-day deposit rule',
      async () => [
        await toolCall(ANALYST, 'search_policies', ['query=deposit on the same day as the fee']),
      ],
      ([call]) => {
        const result = toolResult(call)
        expect(result.isError).toBe(false)
        expect(JSON.stringify(result.value)).toMatch(/same day/i)
      },
    )
    await mcpStep(
      page,
      'An unknown case id gets an error that names the next step',
      async () => [await toolCall(ANALYST, 'get_case', [`case_id=${UNKNOWN_ID}`])],
      ([call]) => {
        const result = toolResult(call)
        expect(result.isError).toBe(true)
        expect(result.text).toContain('find_cases')
      },
    )
    await mcpStep(
      page,
      'An id that is not a UUID is rejected',
      async () => [await toolCall(ANALYST, 'get_case', ['case_id=not-a-case'])],
      ([call]) => expect(toolResult(call).isError || call.exitCode !== 0).toBe(true),
    )
    await mcpStep(
      page,
      'An unknown policy document is not found',
      async () => [
        await inspect(ANALYST, ['--method', 'resources/read', '--uri', `blossom://policies/${UNKNOWN_ID}`]),
      ],
      ([call]) => expect(call.exitCode !== 0 || !parsedJson(call.stdout)?.contents).toBe(true),
    )
  })

  test('MCP safety: decide_case without a confirmation changes nothing', async ({ page }) => {
    await mcpStep(
      page,
      'decide_case cancels without a confirmation and the case stays open',
      async () => [
        await toolCall(ANALYST, 'decide_case', [`case_id=${E2E_HAPPY}`, 'action=approve']),
        await toolCall(ANALYST, 'get_case', [`case_id=${E2E_HAPPY}`]),
      ],
      ([decided, after]) => {
        expect(toolResult(decided).value?.status).toBe('cancelled')
        const found = toolResult(after).value?.case as { status?: string } | undefined
        expect(found?.status).toBe('awaiting_decision')
      },
    )
  })

  test('MCP resources and prompt', async ({ page }) => {
    await mcpStep(
      page,
      'The rules resource returns the active rule values',
      async () => [await inspect(ANALYST, ['--method', 'resources/read', '--uri', 'blossom://rules/active'])],
      ([call]) => expect(call.stdout).toContain('version'),
    )
    await mcpStep(
      page,
      'The review prompt gives the agent its workflow',
      async () => [
        await inspect(ANALYST, [
          '--method',
          'prompts/get',
          '--prompt-name',
          'review_next_case',
          '--prompt-args',
          'view=decide',
        ]),
      ],
      ([call]) => {
        const messages = parsedJson(call.stdout)?.messages as unknown[] | undefined
        expect(messages?.length ?? 0).toBeGreaterThan(0)
        expect(JSON.stringify(messages)).toContain('find_cases')
      },
    )
  })

  test('MCP agent: ask_agent answers a policy question (paid, under $0.01)', async ({ page }) => {
    test.setTimeout(AGENT_TIMEOUT_MS)
    await mcpStep(
      page,
      'ask_agent answers with the daily fee limit',
      async () => [
        await toolCall(ANALYST, 'ask_agent', [
          `case_id=${E2E_HAPPY}`,
          'question=How many Courtesy Pay fees can we charge in one day?',
        ]),
      ],
      ([call]) => {
        const result = toolResult(call)
        expect(result.isError).toBe(false)
        expect(result.value?.finished).toBe(true)
        expect(String(result.value?.answer)).toMatch(/\b3\b/)
      },
    )
  })
})

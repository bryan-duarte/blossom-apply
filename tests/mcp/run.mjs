// Protocol checks of the analyst MCP server through MCP Inspector (the official MCP test
// client), in its CLI mode. It writes report/index.html and report/results.json.
// The stack must be up: `make mcp-tests` starts it and resets the two e2e cases first.
import { execFile, execFileSync } from 'node:child_process'
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { promisify } from 'node:util'

const HERE = dirname(fileURLToPath(import.meta.url))
const REPOSITORY_ROOT = resolve(HERE, '../..')
const REPORT_DIR = resolve(HERE, 'report')
const INSPECTOR = resolve(HERE, 'node_modules/.bin/mcp-inspector')
const SERVER_URL = process.env.MCP_TEST_URL ?? 'http://localhost:8200/mcp'
const CALL_TIMEOUT_MS = 180_000
const ANALYST = 'S14'
const SUPERVISOR = 'S02'
const OPEN_CASE = 'e2e00000-0000-4000-8000-000000000001'
const UNKNOWN_ID = '00000000-0000-4000-8000-000000000099'
const ANALYST_TOOLS = [
  'ask_agent',
  'decide_case',
  'find_cases',
  'get_case',
  'rerun_investigation',
  'search_policies',
]
const SUPERVISOR_TOOLS = [...ANALYST_TOOLS, 'list_eval_candidates', 'resolve_eval_candidate']

const runFile = promisify(execFile)

function dotenvValue(name) {
  const dotenv = resolve(REPOSITORY_ROOT, '.env')
  if (!existsSync(dotenv)) return undefined
  const line = readFileSync(dotenv, 'utf8')
    .split('\n')
    .find((entry) => entry.startsWith(`${name}=`))
  return line?.slice(name.length + 1).trim()
}

function staffTokens() {
  const raw = process.env.MCP_STAFF_TOKENS ?? dotenvValue('MCP_STAFF_TOKENS')
  if (!raw) throw new Error('Set MCP_STAFF_TOKENS in .env')
  const byStaff = {}
  for (const [token, staffId] of Object.entries(JSON.parse(raw))) byStaff[staffId] = token
  return byStaff
}

const TOKENS = staffTokens()

// One Inspector CLI call. `as` is a staff id, 'wrong' for a token the server does not know,
// or null for no token. A token never reaches the report: `shown` is the redacted command.
async function inspect(as, inspectorArgs) {
  const auth = as === null ? [] : ['--header', `Authorization: Bearer ${TOKENS[as] ?? 'not-a-staff-token'}`]
  const args = ['--cli', SERVER_URL, '--stored-auth-only', ...auth, ...inspectorArgs]
  const shown = ['mcp-inspector', ...args]
    .map((arg) => arg.replace(/Bearer \S+/, 'Bearer ***'))
    .map((arg) => (/\s/.test(arg) ? `"${arg}"` : arg))
    .join(' ')
  const started = performance.now()
  try {
    const { stdout, stderr } = await runFile(INSPECTOR, args, { timeout: CALL_TIMEOUT_MS })
    return { shown, exitCode: 0, stdout, stderr, ms: performance.now() - started }
  } catch (failure) {
    return {
      shown,
      exitCode: failure.code ?? 1,
      stdout: failure.stdout ?? '',
      stderr: failure.stderr ?? String(failure),
      ms: performance.now() - started,
    }
  }
}

function json(text) {
  try {
    return JSON.parse(text)
  } catch {
    return null
  }
}

// The structured result of a tools/call, or the parsed text content when there is none.
function toolResult(call) {
  const body = json(call.stdout)
  if (!body) return { isError: true, value: null, text: '' }
  const value = body.structuredContent ?? json(body.content?.[0]?.text ?? '') ?? body.content
  return { isError: body.isError === true, value, text: body.content?.[0]?.text ?? '' }
}

function sameNames(listed, expected) {
  const names = (listed ?? []).map((tool) => tool.name).sort()
  return { ok: JSON.stringify(names) === JSON.stringify([...expected].sort()), detail: names.join(', ') }
}

// Each check returns { ok, detail } from the calls it made. A check never changes a case:
// decide_case without a confirmation must cancel.
const CHECKS = [
  {
    group: 'Discovery',
    name: 'The analyst sees the six review tools',
    run: async (calls) => {
      const call = await calls(ANALYST, ['--method', 'tools/list'])
      return sameNames(json(call.stdout)?.tools, ANALYST_TOOLS)
    },
  },
  {
    group: 'Discovery',
    name: 'The supervisor also sees the two eval candidate tools',
    run: async (calls) => {
      const call = await calls(SUPERVISOR, ['--method', 'tools/list'])
      return sameNames(json(call.stdout)?.tools, SUPERVISOR_TOOLS)
    },
  },
  {
    group: 'Discovery',
    name: 'Every tool schema passes the Inspector portability check',
    run: async (calls) => {
      const call = await calls(SUPERVISOR, ['--method', 'tools/list', '--strict'])
      return { ok: call.exitCode === 0, detail: `exit ${call.exitCode}` }
    },
  },
  {
    group: 'Discovery',
    name: 'The server lists the rules resource, the policy template and the review prompt',
    run: async (calls) => {
      const resources = json((await calls(ANALYST, ['--method', 'resources/list'])).stdout)?.resources ?? []
      const templates =
        json((await calls(ANALYST, ['--method', 'resources/templates/list'])).stdout)?.resourceTemplates ?? []
      const prompts = json((await calls(ANALYST, ['--method', 'prompts/list'])).stdout)?.prompts ?? []
      const found = [
        resources.some((entry) => entry.uri === 'blossom://rules/active'),
        templates.some((entry) => entry.uriTemplate === 'blossom://policies/{document_id}'),
        prompts.some((entry) => entry.name === 'review_next_case'),
      ]
      return { ok: found.every(Boolean), detail: `resource ${found[0]}, template ${found[1]}, prompt ${found[2]}` }
    },
  },
  {
    group: 'Authentication',
    name: 'A call without a token is refused',
    run: async (calls) => {
      const call = await calls(null, ['--method', 'tools/list'])
      return { ok: call.exitCode !== 0 && !json(call.stdout)?.tools, detail: `exit ${call.exitCode}` }
    },
  },
  {
    group: 'Authentication',
    name: 'A call with an unknown token is refused',
    run: async (calls) => {
      const call = await calls('wrong', ['--method', 'tools/list'])
      return { ok: call.exitCode !== 0 && !json(call.stdout)?.tools, detail: `exit ${call.exitCode}` }
    },
  },
  {
    group: 'Permissions',
    name: 'The analyst cannot call a supervisor tool',
    run: async (calls) => {
      const call = await calls(ANALYST, ['--method', 'tools/call', '--tool-name', 'list_eval_candidates'])
      const result = toolResult(call)
      return { ok: result.isError, detail: (result.text || call.stderr).slice(0, 160) }
    },
  },
  {
    group: 'Permissions',
    name: 'The supervisor can list the eval candidates',
    run: async (calls) => {
      const result = toolResult(await calls(SUPERVISOR, ['--method', 'tools/call', '--tool-name', 'list_eval_candidates']))
      return { ok: !result.isError, detail: result.text.slice(0, 160) }
    },
  },
  {
    group: 'Read tools',
    name: 'find_cases returns the open e2e case',
    run: async (calls) => {
      const result = toolResult(await calls(ANALYST, ['--method', 'tools/call', '--tool-name', 'find_cases', '--tool-arg', 'view=decide']))
      return { ok: !result.isError && JSON.stringify(result.value).includes(OPEN_CASE), detail: result.text.slice(0, 160) }
    },
  },
  {
    group: 'Read tools',
    name: 'get_case reads the open case, waiting for a decision',
    run: async (calls) => {
      const result = toolResult(await calls(ANALYST, ['--method', 'tools/call', '--tool-name', 'get_case', '--tool-arg', `case_id=${OPEN_CASE}`]))
      const status = result.value?.case?.status
      return { ok: !result.isError && status === 'awaiting_decision', detail: `status ${status}` }
    },
  },
  {
    group: 'Read tools',
    name: 'search_policies finds the same-day deposit rule',
    run: async (calls) => {
      const result = toolResult(
        await calls(ANALYST, ['--method', 'tools/call', '--tool-name', 'search_policies', '--tool-arg', 'query=deposit on the same day as the fee']),
      )
      return { ok: !result.isError && /same day/i.test(JSON.stringify(result.value)), detail: result.text.slice(0, 160) }
    },
  },
  {
    group: 'Errors',
    name: 'An unknown case id gets an error that names the next step',
    run: async (calls) => {
      const result = toolResult(await calls(ANALYST, ['--method', 'tools/call', '--tool-name', 'get_case', '--tool-arg', `case_id=${UNKNOWN_ID}`]))
      return { ok: result.isError && result.text.includes('find_cases'), detail: result.text }
    },
  },
  {
    group: 'Errors',
    name: 'An id that is not a UUID is rejected',
    run: async (calls) => {
      const call = await calls(ANALYST, ['--method', 'tools/call', '--tool-name', 'get_case', '--tool-arg', 'case_id=not-a-case'])
      const result = toolResult(call)
      return { ok: result.isError || call.exitCode !== 0, detail: (result.text || call.stderr).slice(0, 160) }
    },
  },
  {
    group: 'Errors',
    name: 'An unknown policy document is not found',
    run: async (calls) => {
      const call = await calls(ANALYST, ['--method', 'resources/read', '--uri', `blossom://policies/${UNKNOWN_ID}`])
      return { ok: call.exitCode !== 0 || !json(call.stdout)?.contents, detail: (call.stderr || call.stdout).slice(0, 160) }
    },
  },
  {
    group: 'Safety',
    name: 'decide_case without a confirmation changes nothing',
    run: async (calls) => {
      const decided = toolResult(
        await calls(ANALYST, ['--method', 'tools/call', '--tool-name', 'decide_case', '--tool-arg', `case_id=${OPEN_CASE}`, 'action=approve']),
      )
      const after = toolResult(await calls(ANALYST, ['--method', 'tools/call', '--tool-name', 'get_case', '--tool-arg', `case_id=${OPEN_CASE}`]))
      const status = after.value?.case?.status
      return {
        ok: decided.value?.status === 'cancelled' && status === 'awaiting_decision',
        detail: `decide_case: ${decided.value?.message}; case status after: ${status}`,
      }
    },
  },
  {
    group: 'Resources and prompts',
    name: 'The rules resource returns the active rule values',
    run: async (calls) => {
      const body = json((await calls(ANALYST, ['--method', 'resources/read', '--uri', 'blossom://rules/active'])).stdout)
      const text = body?.contents?.[0]?.text ?? ''
      return { ok: /version/.test(text), detail: text.slice(0, 160) }
    },
  },
  {
    group: 'Resources and prompts',
    name: 'The review prompt gives the agent its workflow',
    run: async (calls) => {
      const body = json((await calls(ANALYST, ['--method', 'prompts/get', '--prompt-name', 'review_next_case', '--prompt-args', 'view=decide'])).stdout)
      const text = JSON.stringify(body?.messages ?? [])
      return { ok: (body?.messages?.length ?? 0) > 0 && text.includes('find_cases'), detail: text.slice(0, 160) }
    },
  },
  {
    group: 'Agent (paid, under $0.01)',
    name: 'ask_agent answers a policy question with the daily fee limit',
    run: async (calls) => {
      const result = toolResult(
        await calls(ANALYST, [
          '--method',
          'tools/call',
          '--tool-name',
          'ask_agent',
          '--tool-arg',
          `case_id=${OPEN_CASE}`,
          'question=How many Courtesy Pay fees can we charge in one day?',
        ]),
      )
      const answer = result.value?.answer ?? ''
      return { ok: !result.isError && result.value?.finished === true && /\b3\b/.test(answer), detail: answer.slice(0, 240) }
    },
  },
]

async function runCheck(check) {
  const calls = []
  const call = async (as, inspectorArgs) => {
    const made = await inspect(as, inspectorArgs)
    calls.push(made)
    return made
  }
  const started = performance.now()
  try {
    const { ok, detail } = await check.run(call)
    return { ...check, run: undefined, ok, detail, calls, ms: performance.now() - started }
  } catch (failure) {
    return { ...check, run: undefined, ok: false, detail: String(failure), calls, ms: performance.now() - started }
  }
}

function escapeHtml(text) {
  return String(text).replace(/[&<>"]/g, (char) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[char])
}

function htmlReport(results, version, startedAt) {
  const passed = results.filter((result) => result.ok).length
  const rows = results
    .map(
      (result) => `<tr class="${result.ok ? 'pass' : 'fail'}">
  <td>${result.ok ? 'PASS' : 'FAIL'}</td><td>${escapeHtml(result.group)}</td><td>${escapeHtml(result.name)}</td>
  <td>${(result.ms / 1000).toFixed(1)} s</td>
  <td><details><summary>${escapeHtml(result.detail ?? '')}</summary>${result.calls
    .map((call) => `<pre>$ ${escapeHtml(call.shown)}\nexit ${call.exitCode}\n${escapeHtml((call.stdout || call.stderr).slice(0, 1500))}</pre>`)
    .join('')}</details></td></tr>`,
    )
    .join('\n')
  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><title>MCP protocol checks</title>
<style>
body{font:14px/1.5 system-ui,sans-serif;margin:2rem;color:#1f2328}
h1{font-size:1.4rem;margin:0 0 .25rem}p{color:#59636e;margin:0 0 1rem}
table{border-collapse:collapse;width:100%}th,td{border-bottom:1px solid #d1d9e0;padding:.5rem;text-align:left;vertical-align:top}
tr.pass td:first-child{color:#1a7f37;font-weight:600}tr.fail td:first-child{color:#d1242f;font-weight:600}
pre{background:#f6f8fa;padding:.5rem;white-space:pre-wrap;word-break:break-word;font-size:12px}
summary{cursor:pointer}
</style></head><body>
<h1>MCP protocol checks: ${passed} of ${results.length} passed</h1>
<p>Server ${escapeHtml(SERVER_URL)} · MCP Inspector ${escapeHtml(version)} · ${escapeHtml(startedAt)}</p>
<table><thead><tr><th>Result</th><th>Area</th><th>Check</th><th>Time</th><th>Detail and Inspector calls</th></tr></thead>
<tbody>
${rows}
</tbody></table></body></html>`
}

const startedAt = new Date().toISOString()
const version = execFileSync(INSPECTOR, ['--version']).toString().trim()
const results = []
for (const check of CHECKS) {
  const result = await runCheck(check)
  results.push(result)
  console.log(`${result.ok ? 'PASS' : 'FAIL'}  ${result.group} · ${result.name}${result.ok ? '' : `\n      ${result.detail}`}`)
}
mkdirSync(REPORT_DIR, { recursive: true })
writeFileSync(resolve(REPORT_DIR, 'index.html'), htmlReport(results, version, startedAt))
writeFileSync(
  resolve(REPORT_DIR, 'results.json'),
  JSON.stringify(
    { server: SERVER_URL, inspector: version, started_at: startedAt, results: results.map(({ calls, ...result }) => ({ ...result, calls: calls.map(({ shown, exitCode, ms }) => ({ shown, exitCode, ms })) })) },
    null,
    2,
  ),
)
const failed = results.filter((result) => !result.ok).length
console.log(`\n${results.length - failed} of ${results.length} passed · report: ${resolve(REPORT_DIR, 'index.html')}`)
process.exit(failed === 0 ? 0 : 1)

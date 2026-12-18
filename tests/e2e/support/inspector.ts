import { execFile } from 'node:child_process'
import { resolve } from 'node:path'
import { promisify } from 'node:util'
import { dotenvValue, REPOSITORY_ROOT } from './env'

// MCP Inspector (the official MCP test client) in its CLI mode, against the analyst MCP server.
const INSPECTOR = resolve(REPOSITORY_ROOT, 'tests/e2e/node_modules/.bin/mcp-inspector')
export const MCP_URL = process.env.E2E_MCP_URL ?? 'http://localhost:8200/mcp'
const CALL_TIMEOUT_MS = 180_000

export const ANALYST = 'S14'
export const SUPERVISOR = 'S02'
export const UNKNOWN_TOKEN = 'unknown'
export type Caller = typeof ANALYST | typeof SUPERVISOR | typeof UNKNOWN_TOKEN | null

export interface InspectorCall {
  // The command as the report shows it: the bearer token is replaced with ***.
  shown: string
  exitCode: number
  stdout: string
  stderr: string
}

export interface ToolResult {
  isError: boolean
  value: Record<string, unknown> | null
  text: string
}

const runFile = promisify(execFile)

function staffTokens(): Record<string, string> {
  const raw = process.env.MCP_STAFF_TOKENS ?? dotenvValue('MCP_STAFF_TOKENS')
  if (!raw) throw new Error('Set MCP_STAFF_TOKENS in .env')
  const byStaff: Record<string, string> = {}
  for (const [token, staffId] of Object.entries(JSON.parse(raw) as Record<string, string>)) {
    byStaff[staffId] = token
  }
  return byStaff
}

const TOKENS = staffTokens()

function shownCommand(args: string[]): string {
  return ['mcp-inspector', ...args]
    .map((arg) => arg.replace(/Bearer \S+/, 'Bearer ***'))
    .map((arg) => (/\s/.test(arg) ? `"${arg}"` : arg))
    .join(' ')
}

// `--stored-auth-only` keeps the Inspector from starting OAuth when the server refuses a call.
export async function inspect(caller: Caller, inspectorArgs: string[]): Promise<InspectorCall> {
  const token = caller === null ? null : (TOKENS[caller] ?? 'not-a-staff-token')
  const auth = token === null ? [] : ['--header', `Authorization: Bearer ${token}`]
  const args = ['--cli', MCP_URL, '--stored-auth-only', ...auth, ...inspectorArgs]
  const shown = shownCommand(args)
  try {
    const { stdout, stderr } = await runFile(INSPECTOR, args, { timeout: CALL_TIMEOUT_MS })
    return { shown, exitCode: 0, stdout, stderr }
  } catch (failure) {
    const failed = failure as { code?: number; stdout?: string; stderr?: string }
    return {
      shown,
      exitCode: typeof failed.code === 'number' ? failed.code : 1,
      stdout: failed.stdout ?? '',
      stderr: failed.stderr ?? String(failure),
    }
  }
}

export function parsedJson(text: string): Record<string, unknown> | null {
  try {
    return JSON.parse(text) as Record<string, unknown>
  } catch {
    return null
  }
}

// The structured result of a tools/call, or its parsed text content when it has none.
export function toolResult(call: InspectorCall): ToolResult {
  const body = parsedJson(call.stdout)
  if (!body) return { isError: true, value: null, text: call.stderr }
  const content = body.content as { text?: string }[] | undefined
  const text = content?.[0]?.text ?? ''
  const value = (body.structuredContent as Record<string, unknown> | undefined) ?? parsedJson(text)
  return { isError: body.isError === true, value, text }
}

export function toolCall(caller: Caller, tool: string, toolArgs: string[] = []): Promise<InspectorCall> {
  const argFlags = toolArgs.length > 0 ? ['--tool-arg', ...toolArgs] : []
  return inspect(caller, ['--method', 'tools/call', '--tool-name', tool, ...argFlags])
}

export function toolNames(call: InspectorCall): string[] {
  const tools = (parsedJson(call.stdout)?.tools as { name: string }[] | undefined) ?? []
  return tools.map((tool) => tool.name).sort()
}

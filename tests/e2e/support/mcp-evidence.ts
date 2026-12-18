import { test, type Page } from '@playwright/test'
import type { InspectorCall } from './inspector'
import { MCP_URL } from './inspector'

const RESPONSE_SHOWN_CHARS = 2500

function escapeHtml(text: string): string {
  return text.replace(/[&<>"]/g, (char) => `&#${char.charCodeAt(0)};`)
}

function readable(output: string): string {
  try {
    return JSON.stringify(JSON.parse(output), null, 2)
  } catch {
    return output
  }
}

function evidencePage(title: string, calls: InspectorCall[]): string {
  const blocks = calls
    .map((call) => {
      const response = readable(call.stdout.trim() || call.stderr.trim())
      const shown =
        response.length > RESPONSE_SHOWN_CHARS
          ? `${response.slice(0, RESPONSE_SHOWN_CHARS)}\n… (${response.length - RESPONSE_SHOWN_CHARS} more characters)`
          : response
      return `<section>
  <div class="command"><span>$</span> ${escapeHtml(call.shown)}</div>
  <div class="exit ${call.exitCode === 0 ? 'ok' : 'refused'}">exit ${call.exitCode}</div>
  <pre>${escapeHtml(shown)}</pre>
</section>`
    })
    .join('\n')
  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><style>
body{margin:0;padding:32px;font:14px/1.5 system-ui,sans-serif;background:#f6f8fa;color:#1f2328}
header{margin-bottom:20px}h1{font-size:20px;margin:0}p{margin:4px 0 0;color:#59636e}
section{background:#fff;border:1px solid #d1d9e0;border-radius:8px;margin-bottom:16px;overflow:hidden}
.command{background:#1f2328;color:#e6edf3;padding:12px 16px;font:13px/1.5 ui-monospace,monospace;word-break:break-all}
.command span{color:#7ee787}.exit{padding:6px 16px;font:12px ui-monospace,monospace;border-bottom:1px solid #d1d9e0}
.exit.ok{color:#1a7f37}.exit.refused{color:#9a6700}
pre{margin:0;padding:12px 16px;font:12px/1.5 ui-monospace,monospace;white-space:pre-wrap;word-break:break-word}
</style></head><body>
<header><h1>${escapeHtml(title)}</h1><p>MCP Inspector CLI against ${escapeHtml(MCP_URL)}</p></header>
${blocks}
</body></html>`
}

// One MCP step: make the Inspector calls, show them with the server's responses on an evidence
// page, attach its screenshot to the report, then check the result. The screenshot comes
// before the check, so a failed step has its evidence too.
export async function mcpStep(
  page: Page,
  title: string,
  makeCalls: () => Promise<InspectorCall[]>,
  check: (calls: InspectorCall[]) => void,
): Promise<void> {
  await test.step(title, async () => {
    const calls = await makeCalls()
    await page.setContent(evidencePage(title, calls))
    await test.info().attach(title, {
      body: await page.screenshot({ fullPage: true }),
      contentType: 'image/png',
    })
    check(calls)
  })
}

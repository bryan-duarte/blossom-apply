import { expect, type APIRequestContext, type Page } from '@playwright/test'
import { API_URL, demoSignIn } from './env'

type Persona = 'Luis Ramírez' | 'Marta Ruiz'
type CaseView = {
  refund_request: { id: string; version: number; draft_reply: string } | null
  decisions: unknown[]
  status: string
}

const SUPERVISOR = { 'X-Actor-Role': 'supervisor', 'X-Actor-Id': 'S02' }

export async function signIn(page: Page, persona: Persona): Promise<void> {
  const { email, password } = demoSignIn()
  await page.goto('/sign-in')
  await page.getByRole('textbox', { name: 'Email' }).fill(email)
  const passwordField = page.getByRole('textbox', { name: 'Password' })
  await passwordField.fill(password)
  await passwordField.press('Enter')
  // A fresh browser starts as Ana, where the demo flow starts.
  await page.waitForURL(/\/(ana|luis)/)
  await page.getByRole('radio', { name: persona }).click()
  await expect(page.getByRole('radio', { name: persona })).toBeChecked()
}

// The API limits sign-ins per minute, so one run signs in to the API once.
let apiSessionToken: string | undefined

async function apiToken(request: APIRequestContext): Promise<string> {
  if (apiSessionToken) return apiSessionToken
  const response = await request.post(`${API_URL}/session`, { data: demoSignIn() })
  expect(response.ok(), await response.text()).toBeTruthy()
  const session = (await response.json()) as { token: string }
  apiSessionToken = session.token
  return apiSessionToken
}

async function supervisorHeaders(request: APIRequestContext): Promise<Record<string, string>> {
  return { Authorization: `Bearer ${await apiToken(request)}`, ...SUPERVISOR }
}

export async function caseView(request: APIRequestContext, caseId: string): Promise<CaseView> {
  const response = await request.get(`${API_URL}/cases/${caseId}`, {
    headers: await supervisorHeaders(request),
  })
  expect(response.ok(), await response.text()).toBeTruthy()
  return (await response.json()) as CaseView
}

export async function decideAsSupervisor(
  request: APIRequestContext,
  caseId: string,
): Promise<void> {
  const before = await caseView(request, caseId)
  const refundRequest = before.refund_request
  if (!refundRequest) throw new Error(`case ${caseId} has no request`)
  const response = await request.post(`${API_URL}/cases/${caseId}/decision`, {
    headers: { ...(await supervisorHeaders(request)), 'Idempotency-Key': crypto.randomUUID() },
    data: {
      action: 'approve',
      request_id: refundRequest.id,
      expected_version: refundRequest.version,
      final_reply: refundRequest.draft_reply,
    },
  })
  expect(response.ok(), await response.text()).toBeTruthy()
}

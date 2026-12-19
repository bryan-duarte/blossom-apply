import { currentActor, type Actor } from '../actor/store'
import { clearSession, sessionToken, SIGN_IN_PATH } from '../session/store'
import { t } from '../i18n/t'

export const API_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

export class ApiError extends Error {
  readonly status: number
  readonly code: string

  constructor(status: number, code: string, message: string) {
    super(message)
    this.status = status
    this.code = code
  }
}

type RequestOptions = {
  method?: 'GET' | 'POST' | 'PUT'
  body?: unknown
  idempotencyKey?: string
  // The test ribbon reads the staff queue while another persona is open.
  actor?: Actor
}

type ErrorBody = { code?: string; message?: string }

function actorHeaders(actor: Actor = currentActor()): Record<string, string> {
  const headers: Record<string, string> = { 'X-Actor-Role': actor.role, 'X-Actor-Id': actor.id }
  const token = sessionToken()
  if (token) headers.Authorization = `Bearer ${token}`
  return headers
}

async function parse<T>(response: Response): Promise<T> {
  if (response.ok) return (await response.json()) as T
  const error = (await response.json().catch(() => null)) as ErrorBody | null
  // The demo session ended: send the person back to the sign-in page.
  if (error?.code === 'demo_session_required') {
    clearSession()
    window.location.assign(SIGN_IN_PATH)
  }
  throw new ApiError(
    response.status,
    error?.code ?? 'unexpected',
    error?.message ?? t('error.generic'),
  )
}

async function send(path: string, init: RequestInit): Promise<Response> {
  try {
    return await fetch(`${API_URL}${path}`, init)
  } catch {
    throw new ApiError(0, 'network', t('error.network'))
  }
}

export async function api<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const headers = actorHeaders(options.actor)
  if (options.body !== undefined) headers['Content-Type'] = 'application/json'
  if (options.idempotencyKey) headers['Idempotency-Key'] = options.idempotencyKey
  const response = await send(path, {
    method: options.method ?? 'GET',
    headers,
    body: options.body === undefined ? undefined : JSON.stringify(options.body),
  })
  return parse<T>(response)
}

export const getJson = <T>(path: string) => api<T>(path)

export function errorMessage(error: unknown): string {
  return error instanceof ApiError ? error.message : t('error.generic')
}

export async function apiUpload<T>(path: string, file: File): Promise<T> {
  const form = new FormData()
  form.append('file', file)
  const response = await send(path, { method: 'POST', headers: actorHeaders(), body: form })
  return parse<T>(response)
}

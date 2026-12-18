// The demo has one shared sign-in. The API gives a signed token; we keep it until it ends.
const STORAGE_KEY = 'blossom.session'

export const SIGN_IN_PATH = '/sign-in'

type StoredSession = { token: string; expiresAt: number }

function readSession(): StoredSession | null {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    return raw ? (JSON.parse(raw) as StoredSession) : null
  } catch {
    return null
  }
}

export function sessionToken(): string | null {
  const session = readSession()
  if (!session || session.expiresAt * 1000 <= Date.now()) return null
  return session.token
}

export function saveSession(token: string, expiresAt: number): void {
  localStorage.setItem(STORAGE_KEY, JSON.stringify({ token, expiresAt }))
}

export function clearSession(): void {
  localStorage.removeItem(STORAGE_KEY)
}

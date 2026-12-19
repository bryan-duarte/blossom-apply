export type ActorRole = 'member' | 'luis' | 'supervisor'

export type Actor = { role: ActorRole; id: string; name: string }

// Test personas. For staff, the API reads the real role from the staff table.
export const ACTORS: Record<ActorRole, Actor> = {
  member: { role: 'member', id: '301', name: 'Ana Torres' },
  luis: { role: 'luis', id: 'S14', name: 'Luis Ramírez' },
  supervisor: { role: 'supervisor', id: 'S02', name: 'Marta Ruiz' },
}

const STORAGE_KEY = 'blossom.actor'
// Opens a tab as one persona, as in /?as=luis, so two tabs can show two people at once.
export const ACTOR_PARAM = 'as'

function isActorRole(value: string | null): value is ActorRole {
  return value === 'member' || value === 'luis' || value === 'supervisor'
}

// Each tab keeps its own persona. A new tab starts with the last persona chosen anywhere.
const fromAddress = new URLSearchParams(window.location.search).get(ACTOR_PARAM)
if (isActorRole(fromAddress)) sessionStorage.setItem(STORAGE_KEY, fromAddress)

export function currentActor(): Actor {
  const stored = sessionStorage.getItem(STORAGE_KEY) ?? localStorage.getItem(STORAGE_KEY)
  // The demo starts where the flow starts: Ana disputes a fee.
  return ACTORS[isActorRole(stored) ? stored : 'member']
}

export function saveActor(role: ActorRole): void {
  sessionStorage.setItem(STORAGE_KEY, role)
  localStorage.setItem(STORAGE_KEY, role)
}

export function tabUrlFor(role: ActorRole, path = '/'): string {
  return `${path}?${ACTOR_PARAM}=${role}`
}

export type ActorArea = 'member' | 'staff'

export const HOME_PATHS = { member: '/ana', staff: '/luis' } as const

export function areaOf(role: ActorRole): ActorArea {
  return role === 'member' ? 'member' : 'staff'
}

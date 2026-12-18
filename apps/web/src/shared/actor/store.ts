export type ActorRole = 'member' | 'luis' | 'supervisor'

export type Actor = { role: ActorRole; id: string; name: string }

// Test personas. For staff, the API reads the real role from the staff table.
export const ACTORS: Record<ActorRole, Actor> = {
  member: { role: 'member', id: '301', name: 'Ana Torres' },
  luis: { role: 'luis', id: 'S14', name: 'Luis Ramírez' },
  supervisor: { role: 'supervisor', id: 'S02', name: 'Marta Ruiz' },
}

const STORAGE_KEY = 'blossom.actor'

function isActorRole(value: string | null): value is ActorRole {
  return value === 'member' || value === 'luis' || value === 'supervisor'
}

export function currentActor(): Actor {
  const stored = localStorage.getItem(STORAGE_KEY)
  return ACTORS[isActorRole(stored) ? stored : 'luis']
}

export function saveActor(role: ActorRole): void {
  localStorage.setItem(STORAGE_KEY, role)
}

export function actorQuery(): string {
  const actor = currentActor()
  return new URLSearchParams({ role: actor.role, id: actor.id }).toString()
}

export type ActorArea = 'member' | 'staff'

export const HOME_PATHS = { member: '/ana', staff: '/luis' } as const

export function areaOf(role: ActorRole): ActorArea {
  return role === 'member' ? 'member' : 'staff'
}

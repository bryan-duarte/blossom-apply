export type ActorRole = 'member' | 'luis' | 'supervisor'

export type Actor = { role: ActorRole; id: string }

export const ACTORS: Record<ActorRole, Actor> = {
  member: { role: 'member', id: '301' },
  luis: { role: 'luis', id: 'S14' },
  supervisor: { role: 'supervisor', id: 'S02' },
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

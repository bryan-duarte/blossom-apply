import { createContext, useContext } from 'react'
import type { Actor, ActorRole } from './store'

export type ActorState = { actor: Actor; switchTo: (role: ActorRole) => void }

export const ActorContext = createContext<ActorState | null>(null)

export function useActor(): ActorState {
  const state = useContext(ActorContext)
  if (!state) throw new Error('useActor must be used inside ActorProvider')
  return state
}

import { createContext, useContext } from 'react'
import type { ActorRole } from '../actor/store'

// The next step of the demo flow, shown in the test ribbon after an action: who acts next
// and where. The product screens set it; only the ribbon shows it.
export type Nudge = { text: string; role: ActorRole; path: string }

export type NudgeState = { nudge: Nudge | null; setNudge: (nudge: Nudge | null) => void }

export const NudgeContext = createContext<NudgeState | null>(null)

export function useNudge(): NudgeState {
  const state = useContext(NudgeContext)
  if (!state) throw new Error('useNudge must be used inside NudgeProvider')
  return state
}

import { createContext, useContext } from 'react'

// The member's open message draft. The test ribbon fills it with sample messages.
export type DraftState = {
  isOpen: boolean
  text: string
  setOpen: (open: boolean) => void
  setText: (text: string) => void
}

export const DraftContext = createContext<DraftState | null>(null)

export function useDraft(): DraftState {
  const state = useContext(DraftContext)
  if (!state) throw new Error('useDraft must be used inside DraftProvider')
  return state
}

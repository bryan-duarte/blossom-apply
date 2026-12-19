import { createContext, useContext } from 'react'

// The member's open message draft. The test ribbon fills it with sample messages, and a
// sample can pick the fee it is about (feeDate, as 2026-10-06).
export type DraftState = {
  isOpen: boolean
  text: string
  feeDate: string | null
  setOpen: (open: boolean) => void
  setText: (text: string) => void
  setFeeDate: (date: string | null) => void
}

export const DraftContext = createContext<DraftState | null>(null)

export function useDraft(): DraftState {
  const state = useContext(DraftContext)
  if (!state) throw new Error('useDraft must be used inside DraftProvider')
  return state
}

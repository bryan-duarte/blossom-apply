import { createContext, useContext } from 'react'
import type { AccountTransaction } from '../shared/api/types'

// Opens the message composer: about one fee, or a general message when the fee is null.
export type Ask = (fee: AccountTransaction | null) => void

export const AskContext = createContext<Ask | null>(null)

export function useAsk(): Ask {
  const ask = useContext(AskContext)
  if (!ask) throw new Error('useAsk must be used inside MemberShell')
  return ask
}

import { useState, type ReactNode } from 'react'
import { NudgeContext, type Nudge } from './nudge-context'

export function NudgeProvider({ children }: { children: ReactNode }) {
  const [nudge, setNudge] = useState<Nudge | null>(null)
  return <NudgeContext value={{ nudge, setNudge }}>{children}</NudgeContext>
}

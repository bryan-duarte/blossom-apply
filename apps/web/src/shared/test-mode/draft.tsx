import { useState, type ReactNode } from 'react'
import { DraftContext } from './draft-context'

export function DraftProvider({ children }: { children: ReactNode }) {
  const [isOpen, setOpen] = useState(false)
  const [text, setText] = useState('')
  return <DraftContext value={{ isOpen, text, setOpen, setText }}>{children}</DraftContext>
}

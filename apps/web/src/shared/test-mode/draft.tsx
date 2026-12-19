import { useState, type ReactNode } from 'react'
import { DraftContext } from './draft-context'

export function DraftProvider({ children }: { children: ReactNode }) {
  const [isOpen, setOpen] = useState(false)
  const [text, setText] = useState('')
  const [feeDate, setFeeDate] = useState<string | null>(null)
  return (
    <DraftContext value={{ isOpen, text, feeDate, setOpen, setText, setFeeDate }}>
      {children}
    </DraftContext>
  )
}

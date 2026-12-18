import type { ReactNode } from 'react'

export type BadgeTone = 'neutral' | 'success' | 'error' | 'working' | 'outline'

const TONES: Record<BadgeTone, string> = {
  neutral: 'bg-clay text-navy',
  success: 'bg-success/10 text-success',
  error: 'bg-error/10 text-error',
  working: 'bg-clay text-navy',
  outline: 'border border-sand bg-white text-navy',
}

export function Badge({ tone = 'neutral', children }: { tone?: BadgeTone; children: ReactNode }) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-xl px-2.5 py-0.5 text-[13px] font-medium whitespace-nowrap ${TONES[tone]}`}
    >
      {tone === 'working' && (
        <span aria-hidden className="size-1.5 animate-pulse rounded-full bg-navy" />
      )}
      {children}
    </span>
  )
}

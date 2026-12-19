import type { ReactNode } from 'react'
import { Icon, type IconName } from './Icon'

export type BadgeTone = 'neutral' | 'success' | 'error' | 'working' | 'outline' | 'accent'

const TONES: Record<BadgeTone, string> = {
  neutral: 'bg-clay text-navy',
  success: 'bg-success/10 text-success',
  error: 'bg-error/10 text-error',
  working: 'border border-navy bg-white font-semibold text-navy',
  outline: 'border border-sand bg-white text-navy',
  accent: 'bg-terracotta/10 font-semibold text-terracotta-deep',
}

type Props = { tone?: BadgeTone; icon?: IconName; children: ReactNode }

export function Badge({ tone = 'neutral', icon, children }: Props) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-xl px-2.5 py-0.5 text-[13px] font-medium whitespace-nowrap ${TONES[tone]}`}
    >
      {tone === 'working' && (
        <span aria-hidden className="size-2 animate-pulse rounded-full bg-navy" />
      )}
      {icon && tone !== 'working' && <Icon name={icon} size={13} strokeWidth={2.2} />}
      {children}
    </span>
  )
}

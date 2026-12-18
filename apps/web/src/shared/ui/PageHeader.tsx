import type { ReactNode } from 'react'
import { IconTile } from './Card'
import type { IconName } from './Icon'

type Props = { icon: IconName; title: string; lead?: string; actions?: ReactNode }

export function PageHeader({ icon, title, lead, actions }: Props) {
  return (
    <header className="flex flex-wrap items-start justify-between gap-4">
      <div className="flex min-w-0 items-start gap-4">
        <IconTile name={icon} size="lg" tone="navy" />
        <div className="grid min-w-0 gap-1">
          <h1 className="text-[28px] leading-tight font-semibold tracking-[-0.03em] sm:text-[32px]">
            {title}
          </h1>
          {lead && <p className="max-w-[68ch] text-[15px] leading-relaxed text-steel">{lead}</p>}
        </div>
      </div>
      {actions}
    </header>
  )
}

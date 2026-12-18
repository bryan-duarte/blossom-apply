import type { ReactNode } from 'react'

type Props = { title: string; lead?: string; badge?: ReactNode; actions?: ReactNode }

export function PageHeader({ title, lead, badge, actions }: Props) {
  return (
    <header className="flex flex-wrap items-start justify-between gap-4">
      <div className="grid min-w-0 gap-1.5">
        <div className="flex flex-wrap items-center gap-3">
          <h1 className="text-[28px] leading-tight font-semibold tracking-[-0.03em] sm:text-[32px]">
            {title}
          </h1>
          {badge}
        </div>
        {lead && <p className="max-w-[68ch] text-[15px] leading-relaxed text-steel">{lead}</p>}
      </div>
      {actions}
    </header>
  )
}

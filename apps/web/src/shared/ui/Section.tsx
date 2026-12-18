import { useId, type ReactNode } from 'react'

type Props = { title: string; description?: ReactNode; aside?: ReactNode; children: ReactNode }

// One part of the case: a heading and its content, split from the next part by space, not a box.
export function Section({ title, description, aside, children }: Props) {
  const titleId = useId()
  return (
    <section aria-labelledby={titleId} className="grid gap-4">
      <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
        <div className="min-w-0">
          <h2 id={titleId} className="text-[17px] leading-snug font-semibold tracking-[-0.02em]">
            {title}
          </h2>
          {description && <p className="mt-0.5 text-sm text-steel">{description}</p>}
        </div>
        {aside && <div className="flex flex-none items-center gap-2">{aside}</div>}
      </div>
      {children}
    </section>
  )
}

import type { ReactNode } from 'react'

type Props = { title: string; aside?: ReactNode; children: ReactNode }

export function Card({ title, aside, children }: Props) {
  return (
    <section className="rounded-[28px] border border-sand bg-white p-6 sm:p-7">
      <div className="mb-4 flex flex-wrap items-baseline justify-between gap-3">
        <h2 className="text-[19px] font-semibold tracking-[-0.02em]">{title}</h2>
        {aside}
      </div>
      {children}
    </section>
  )
}

import type { ReactNode } from 'react'

type Props = { children: ReactNode; rail: ReactNode; railLabel: string }

// The console page: one work area and one rail on its right, split by a hairline, no boxes.
// Below 1200px the rail goes under the work area.
export function WorkRail({ children, rail, railLabel }: Props) {
  return (
    <div className="min-[1200px]:grid min-[1200px]:h-full min-[1200px]:grid-cols-[minmax(0,1fr)_380px]">
      <div className="min-w-0 min-[1200px]:overflow-auto">
        <div className="grid max-w-[880px] gap-8 px-5 py-6 sm:px-8 sm:py-8">{children}</div>
      </div>
      <aside
        aria-label={railLabel}
        className="min-w-0 border-sand max-[1199px]:border-t min-[1200px]:overflow-auto min-[1200px]:border-l"
      >
        <div className="grid content-start gap-8 px-5 py-6 sm:px-6 sm:py-8">{rail}</div>
      </aside>
    </div>
  )
}

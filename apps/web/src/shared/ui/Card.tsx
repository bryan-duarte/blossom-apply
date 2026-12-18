import { useId, type ReactNode } from 'react'
import { Icon, type IconName } from './Icon'

type Props = {
  title: string
  icon?: IconName
  description?: ReactNode
  aside?: ReactNode
  children: ReactNode
}

export function Card({ title, icon, description, aside, children }: Props) {
  const titleId = useId()
  return (
    <section
      aria-labelledby={titleId}
      className="rounded-3xl border border-sand bg-white p-5 sm:p-6"
    >
      <div className="mb-4 flex items-start justify-between gap-4">
        <div className="flex min-w-0 flex-1 items-start gap-3">
          {icon && <IconTile name={icon} />}
          <div className="min-w-0">
            <h2 id={titleId} className="text-[17px] leading-snug font-semibold tracking-[-0.02em]">
              {title}
            </h2>
            {description && <p className="mt-0.5 text-sm text-steel">{description}</p>}
          </div>
        </div>
        {aside && <div className="flex flex-none items-center gap-2 pt-0.5">{aside}</div>}
      </div>
      {children}
    </section>
  )
}

type TileProps = { name: IconName; size?: 'sm' | 'lg'; tone?: 'clay' | 'navy' }

// The Feature Icon Tile from DESIGN.md: a Navy stroked icon on a soft rounded square.
export function IconTile({ name, size = 'sm', tone = 'clay' }: TileProps) {
  const box = size === 'lg' ? 'size-11 rounded-2xl' : 'size-8 rounded-xl'
  const color = tone === 'navy' ? 'bg-navy text-white' : 'bg-clay text-navy'
  return (
    <span aria-hidden className={`grid flex-none place-items-center ${box} ${color}`}>
      <Icon name={name} size={size === 'lg' ? 21 : 17} />
    </span>
  )
}

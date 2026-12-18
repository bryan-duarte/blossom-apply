import { Icon, type IconName } from './Icon'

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

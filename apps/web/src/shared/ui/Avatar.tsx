const SIZES = { sm: 'size-8 text-xs', md: 'size-9 text-[13px]' } as const

export function Avatar({ name, size = 'md' }: { name: string; size?: keyof typeof SIZES }) {
  return (
    <span
      aria-hidden
      className={`grid flex-none place-items-center rounded-full bg-navy font-semibold text-white ${SIZES[size]}`}
    >
      {initials(name)}
    </span>
  )
}

function initials(name: string): string {
  return name
    .split(' ')
    .map((part) => part[0])
    .join('')
    .slice(0, 2)
}

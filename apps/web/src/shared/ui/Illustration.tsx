// The 3D illustration set. Files come from scripts/illustrations.sh in four widths.
const WIDTHS = [160, 320, 640, 1200] as const

// Width / height of each render, so the browser keeps the space before the file loads.
const RATIOS = {
  'dispute-still-life': 1,
  'fee-receipt': 1140 / 860,
  'pipeline-gates': 3 / 2,
  'second-approval': 1,
  'empty-tray': 1,
  'refund-sent': 1,
  'guardrail-shield': 1,
  'assistant-orb': 1,
  'policy-search': 1,
  'rules-balance': 1,
  'access-lock': 1,
  'audit-trail': 1,
} as const

export type IllustrationName = keyof typeof RATIOS

// Display widths in CSS pixels. The browser picks the smallest file that is sharp at that width.
const SIZES = { xs: 56, sm: 96, md: 160, lg: 280, xl: 560 } as const

type Props = {
  name: IllustrationName
  size: keyof typeof SIZES
  // Only for an illustration in the first screen. Every other one loads when it scrolls near.
  priority?: boolean
  className?: string
}

export function Illustration({ name, size, priority = false, className = '' }: Props) {
  const width = SIZES[size]
  const height = Math.round(width / RATIOS[name])
  return (
    <img
      src={`/illustrations/${name}-320.webp`}
      srcSet={WIDTHS.map((w) => `/illustrations/${name}-${w}.webp ${w}w`).join(', ')}
      sizes={`${width}px`}
      width={width}
      height={height}
      alt=""
      loading={priority ? 'eager' : 'lazy'}
      decoding="async"
      draggable={false}
      className={`flex-none select-none ${className}`}
    />
  )
}

const NAVY = '#001d3d'
const WHITE = '#ffffff'
const TERRACOTTA = '#dc634b'

// Check bud: an approval check on a tile, with a terracotta bud at the end of the stroke.
// On a Navy surface the tile turns White and the check turns Navy.
export function Logo({
  withName = true,
  onNavy = false,
}: {
  withName?: boolean
  onNavy?: boolean
}) {
  const tile = onNavy ? WHITE : NAVY
  const check = onNavy ? NAVY : WHITE
  return (
    <span className="inline-flex items-center gap-2 text-xl font-semibold tracking-[-0.04em]">
      <svg width="28" height="28" viewBox="0 0 48 48" aria-hidden>
        <rect x="2" y="2" width="44" height="44" rx="14" fill={tile} />
        <path
          d="M13 25l7.5 7.5L31 20"
          fill="none"
          stroke={check}
          strokeWidth="5"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <circle cx="35.5" cy="14.5" r="4" fill={TERRACOTTA} />
      </svg>
      {withName ? <span>blossom</span> : <span className="sr-only">Blossom</span>}
    </span>
  )
}

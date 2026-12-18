const NAVY = '#001d3d'
const TERRACOTTA = '#dc634b'

// Placeholder mark: two leaves that make a check, with a terracotta seed.
export function Logo({ withName = true }: { withName?: boolean }) {
  return (
    <span className="inline-flex items-center gap-2 text-xl font-semibold tracking-[-0.04em]">
      <svg width="28" height="28" viewBox="0 0 32 32" aria-hidden>
        <path d="M13 27C6 24 3 18 5 11c6 1 10 6 8 16z" fill={NAVY} />
        <path d="M13 27c1-9 7-17 16-20 1 10-5 18-16 20z" fill={NAVY} />
        <circle cx="21" cy="5" r="3" fill={TERRACOTTA} />
      </svg>
      {withName ? <span>blossom</span> : <span className="sr-only">Blossom</span>}
    </span>
  )
}

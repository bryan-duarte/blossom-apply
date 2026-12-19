import { useEffect, useState } from 'react'

const TICK_MS = 1000

// The current time, once a second while `active`, for clocks such as "Started 40 s ago".
export function useNow(active: boolean): number {
  const [now, setNow] = useState(() => Date.now())
  useEffect(() => {
    if (!active) return
    const timer = window.setInterval(() => setNow(Date.now()), TICK_MS)
    return () => window.clearInterval(timer)
  }, [active])
  return now
}

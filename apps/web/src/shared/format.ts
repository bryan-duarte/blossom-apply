const DOLLARS = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' })
const DAY = new Intl.DateTimeFormat('en-US', { month: 'short', day: 'numeric', timeZone: 'UTC' })

export function money(amount: string): string {
  return DOLLARS.format(Number(amount))
}

// Date-only strings from the API, such as 2026-10-06, parse as UTC.
export function shortDay(isoDate: string): string {
  return DAY.format(new Date(isoDate))
}

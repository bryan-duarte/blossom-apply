import { t } from './i18n/t'

const DOLLARS = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' })
const DAY = new Intl.DateTimeFormat('en-US', { month: 'short', day: 'numeric', timeZone: 'UTC' })

export function money(amount: string): string {
  return DOLLARS.format(Number(amount))
}

// Date-only strings from the API, such as 2026-10-06, parse as UTC.
export function shortDay(isoDate: string): string {
  return DAY.format(new Date(isoDate))
}

const ONE_CENT = 0.01
const MILLISECONDS_PER_SECOND = 1000
const SECONDS_WITH_ONE_DECIMAL = 10
const SMALL_DOLLARS = new Intl.NumberFormat('en-US', {
  style: 'currency',
  currency: 'USD',
  maximumSignificantDigits: 2,
})

// A missing price is not a free call, so it never shows as $0.00.
export function aiCost(amount: string | null): string {
  if (amount === null) return t('ai.costUnknown')
  const dollars = Number(amount)
  const isUnderOneCent = dollars > 0 && dollars < ONE_CENT
  return isUnderOneCent ? SMALL_DOLLARS.format(dollars) : DOLLARS.format(dollars)
}

export function duration(milliseconds: number): string {
  const seconds = milliseconds / MILLISECONDS_PER_SECOND
  const shown = seconds < SECONDS_WITH_ONE_DECIMAL ? seconds.toFixed(1) : Math.round(seconds)
  return `${shown} s`
}

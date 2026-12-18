import type { AiStep, ModelComparison, StepCost, VariantSummary } from '../shared/api/types'

const PERCENT = 100

export type StepRow = {
  step: AiStep
  mixedModels: string
  mixedCost: number
  strongModels: string
  strongCost: number
}

export function variantOf(
  comparison: ModelComparison,
  variant: VariantSummary['variant'],
): VariantSummary | undefined {
  return comparison.variants.find((summary) => summary.variant === variant)
}

// The share that the model mix saves against Sonnet only. Null when Sonnet only costs nothing.
export function savingShare(mixed: number, strong: number): number | null {
  if (strong <= 0) return null
  return (strong - mixed) / strong
}

export function percent(share: number): string {
  return `${Math.round(share * PERCENT)}%`
}

export function passRatePoints(mixed: number, strong: number): number {
  return Math.round((mixed - strong) * PERCENT)
}

function totalsByStep(steps: StepCost[]): Map<AiStep, { models: Set<string>; cost: number }> {
  const totals = new Map<AiStep, { models: Set<string>; cost: number }>()
  for (const line of steps) {
    const total = totals.get(line.step) ?? { models: new Set<string>(), cost: 0 }
    total.models.add(line.model)
    total.cost += Number(line.cost_usd ?? 0)
    totals.set(line.step, total)
  }
  return totals
}

export function stepRows(mixed: VariantSummary, strong: VariantSummary): StepRow[] {
  const mixedTotals = totalsByStep(mixed.steps)
  const strongTotals = totalsByStep(strong.steps)
  const steps = new Set<AiStep>([...mixedTotals.keys(), ...strongTotals.keys()])
  return [...steps].map((step) => ({
    step,
    mixedModels: [...(mixedTotals.get(step)?.models ?? [])].join(', '),
    mixedCost: mixedTotals.get(step)?.cost ?? 0,
    strongModels: [...(strongTotals.get(step)?.models ?? [])].join(', '),
    strongCost: strongTotals.get(step)?.cost ?? 0,
  }))
}

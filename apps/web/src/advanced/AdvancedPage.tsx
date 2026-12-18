import { useQuery } from '@tanstack/react-query'
import type { ModelComparison } from '../shared/api/types'
import { aiCost, duration } from '../shared/format'
import { t } from '../shared/i18n/t'
import { Badge } from '../shared/ui/Badge'
import { ErrorNotice } from '../shared/ui/ErrorNotice'
import { Illustration } from '../shared/ui/Illustration'
import { PageHeader } from '../shared/ui/PageHeader'
import { Section } from '../shared/ui/Section'
import { WorkRail } from '../console/WorkRail'
import { modelComparisonsQuery } from './api'
import { passRatePoints, percent, savingShare, stepRows, variantOf } from './comparison'

const RUN_DAY = new Intl.DateTimeFormat('en-US', {
  month: 'short',
  day: 'numeric',
  year: 'numeric',
})

function runLabel(comparison: ModelComparison): string {
  return t('advanced.runOf')
    .replace('{date}', RUN_DAY.format(new Date(comparison.created_at)))
    .replace('{cases}', String(comparison.case_count))
}

function saving(mixed: number, strong: number): string {
  const share = savingShare(mixed, strong)
  if (share === null || Math.abs(mixed - strong) < Number.EPSILON) return t('advanced.same')
  return percent(share)
}

const headCell = 'px-2 py-2 text-left text-[13px] font-medium text-steel'
const rowHead = 'py-3 pr-4 text-left font-normal'
const cell = 'px-2 py-3 tabular-nums'

export function AdvancedPage() {
  const comparisons = useQuery(modelComparisonsQuery)
  const [latest, ...earlier] = comparisons.data ?? []
  return (
    <WorkRail
      railLabel={t('advanced.historyTitle')}
      rail={
        <Section title={t('advanced.historyTitle')}>
          {earlier.length > 0 ? (
            <EarlierRuns comparisons={earlier} />
          ) : (
            <p className="text-sm text-steel">{t('advanced.noEarlier')}</p>
          )}
        </Section>
      }
    >
      <PageHeader title={t('advanced.title')} lead={t('advanced.lead')} />
      {comparisons.isPending && (
        <div aria-hidden className="grid gap-4">
          <div className="h-56 animate-pulse rounded-3xl bg-clay/60" />
          <div className="h-72 animate-pulse rounded-3xl bg-clay/60" />
        </div>
      )}
      {comparisons.isError && <ErrorNotice error={comparisons.error} />}
      {comparisons.data && !latest && (
        <div className="grid justify-items-center gap-4 px-6 py-10 text-center">
          <Illustration name="empty-tray" size="lg" />
          <p className="max-w-sm text-sm text-steel">{t('advanced.empty')}</p>
        </div>
      )}
      {latest && <LatestRun comparison={latest} />}
    </WorkRail>
  )
}

function LatestRun({ comparison }: { comparison: ModelComparison }) {
  const mixed = variantOf(comparison, 'mixed')
  const strong = variantOf(comparison, 'sonnet_only')
  if (!mixed || !strong) return null
  const mixedCost = Number(mixed.total_cost_usd)
  const strongCost = Number(strong.total_cost_usd)
  const steps = stepRows(mixed, strong)
  return (
    <>
      <Section
        title={t('advanced.latestTitle')}
        aside={<Badge tone="outline">{runLabel(comparison)}</Badge>}
      >
        <div className="overflow-x-auto">
          <table className="w-full min-w-[520px] text-sm">
            <caption className="sr-only">{t('advanced.latestTitle')}</caption>
            <thead>
              <tr className="border-b border-sand">
                <td />
                <th scope="col" className={headCell}>
                  {t('advanced.mixed')}
                </th>
                <th scope="col" className={headCell}>
                  {t('advanced.sonnetOnly')}{' '}
                  <Badge tone="neutral">{t('advanced.hypothesis')}</Badge>
                </th>
                <th scope="col" className={headCell}>
                  {t('advanced.difference')}
                </th>
              </tr>
            </thead>
            <tbody>
              <tr className="border-b border-sand">
                <th scope="row" className={rowHead}>
                  {t('advanced.passRate')}
                </th>
                <td className={`${cell} font-semibold`}>{percent(mixed.pass_rate)}</td>
                <td className={cell}>{percent(strong.pass_rate)}</td>
                <td className={cell}>
                  {t('advanced.points').replace(
                    '{points}',
                    String(passRatePoints(mixed.pass_rate, strong.pass_rate)),
                  )}
                </td>
              </tr>
              <tr className="border-b border-sand">
                <th scope="row" className={rowHead}>
                  {t('advanced.cost')}
                </th>
                <td className={`${cell} font-semibold`}>{aiCost(mixed.total_cost_usd)}</td>
                <td className={cell}>{aiCost(strong.total_cost_usd)}</td>
                <td className={cell}>{saving(mixedCost, strongCost)}</td>
              </tr>
              <tr>
                <th scope="row" className={rowHead}>
                  {t('advanced.timeP50')}
                </th>
                <td className={`${cell} font-semibold`}>{duration(mixed.latency_ms_p50)}</td>
                <td className={cell}>{duration(strong.latency_ms_p50)}</td>
                <td className={cell}>{saving(mixed.latency_ms_p50, strong.latency_ms_p50)}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </Section>
      <Section title={t('advanced.stepsTitle')} description={t('advanced.stepsLead')}>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[620px] text-sm">
            <caption className="sr-only">{t('advanced.stepsTitle')}</caption>
            <thead>
              <tr className="border-b border-sand">
                <th scope="col" className={`${headCell} pl-0`}>
                  {t('advanced.step')}
                </th>
                <th scope="col" className={headCell}>
                  {t('advanced.mixed')}
                </th>
                <th scope="col" className={headCell}>
                  {t('advanced.sonnetOnly')}
                </th>
                <th scope="col" className={headCell}>
                  {t('advanced.difference')}
                </th>
              </tr>
            </thead>
            <tbody>
              {steps.length === 0 && (
                <tr>
                  <td colSpan={4} className="py-3 text-steel">
                    {t('advanced.noSteps')}
                  </td>
                </tr>
              )}
              {steps.map((row) => (
                <tr key={row.step} className="border-b border-sand last:border-b-0">
                  <th scope="row" className={rowHead}>
                    {t(`ai.step.${row.step}`)}
                  </th>
                  <td className={cell}>
                    <span className="block">{row.mixedModels || '-'}</span>
                    <span className="text-steel">{aiCost(String(row.mixedCost))}</span>
                  </td>
                  <td className={cell}>
                    <span className="block">{row.strongModels || '-'}</span>
                    <span className="text-steel">{aiCost(String(row.strongCost))}</span>
                  </td>
                  <td className={cell}>{saving(row.mixedCost, row.strongCost)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Section>
    </>
  )
}

function EarlierRuns({ comparisons }: { comparisons: ModelComparison[] }) {
  return (
    <ul className="grid border-y border-sand text-sm">
      {comparisons.map((comparison) => {
        const mixed = variantOf(comparison, 'mixed')
        const strong = variantOf(comparison, 'sonnet_only')
        return (
          <li key={comparison.id} className="grid gap-1 border-b border-sand py-3 last:border-b-0">
            <span>{runLabel(comparison)}</span>
            {mixed && strong && (
              <span className="text-steel tabular-nums">
                {t('advanced.mixed')} {percent(mixed.pass_rate)} · {aiCost(mixed.total_cost_usd)}
                {'  ·  '}
                {t('advanced.sonnetOnly')} {percent(strong.pass_rate)} ·{' '}
                {aiCost(strong.total_cost_usd)}
              </span>
            )}
          </li>
        )
      })}
    </ul>
  )
}

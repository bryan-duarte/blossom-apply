import { useQuery } from '@tanstack/react-query'
import { useEffect, useRef } from 'react'
import { useActor } from '../actor/context'
import { ACTORS } from '../actor/store'
import { healthQuery } from '../api/health'
import { t } from '../i18n/t'
import { useDraft } from './draft-context'
import { ALERT_KINDS, SAMPLES } from './samples'

const PERSONAS = Object.values(ACTORS)

// Test controls for people who try the demo. They are not part of the product.
export function TestRibbon() {
  const { actor, switchTo } = useActor()
  const draft = useDraft()
  const health = useQuery(healthQuery)
  const showSamples = actor.role === 'member' && draft.isOpen
  const ribbon = useRef<HTMLDivElement>(null)

  // Overlays in the product start below the ribbon, so the ribbon stays usable.
  useEffect(() => {
    const element = ribbon.current
    if (!element) return
    const observer = new ResizeObserver(() =>
      document.documentElement.style.setProperty('--ribbon-height', `${element.offsetHeight}px`),
    )
    observer.observe(element)
    return () => observer.disconnect()
  }, [])

  return (
    <div ref={ribbon} className="test-ribbon sticky top-0 z-40 font-[system-ui] text-sm text-white">
      <div className="flex flex-wrap items-center gap-x-5 gap-y-2 px-4 py-2.5 sm:px-5">
        <span className="flex items-center gap-2">
          <span className="rounded-md bg-white px-2 py-0.5 font-bold text-test">
            {t('test.tag')}
          </span>
          <span className="text-test-muted">{t('test.note')}</span>
        </span>
        <div role="radiogroup" aria-label={t('test.actAs')} className="flex flex-wrap gap-2">
          {PERSONAS.map((persona) => {
            const selected = persona.role === actor.role
            return (
              <button
                key={persona.role}
                type="button"
                role="radio"
                aria-checked={selected}
                onClick={() => switchTo(persona.role)}
                className={`min-h-9 rounded-full border px-4 font-semibold transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white ${
                  selected
                    ? 'border-white bg-white text-test'
                    : 'border-test-line bg-test hover:border-test-muted'
                }`}
              >
                {persona.name}
              </button>
            )
          })}
        </div>
        <span className="ml-auto flex items-center gap-2 text-test-muted" role="status">
          <span
            aria-hidden
            className={`size-2 rounded-full ${health.isSuccess ? 'bg-success' : 'bg-error'}`}
          />
          {health.isSuccess ? t('status.apiUp') : t('status.apiDown')}
        </span>
      </div>
      {showSamples && (
        <div className="px-4 pb-3 sm:px-5">
          <p className="mb-2 text-test-muted">{t('test.samples')}</p>
          <ul className="flex gap-2 overflow-x-auto pb-1">
            {SAMPLES.map((sample) => (
              <li key={sample.title} className="flex-none">
                <button
                  type="button"
                  onClick={() => draft.setText(sample.text)}
                  className="grid w-60 gap-0.5 rounded-xl border border-test-line bg-test px-3 py-2.5 text-left transition-colors hover:border-test-muted focus-visible:outline-2 focus-visible:outline-white"
                >
                  <span className="font-semibold">{sample.title}</span>
                  <span
                    className={ALERT_KINDS.has(sample.kind) ? 'text-terracotta' : 'text-test-muted'}
                  >
                    {sample.kind}
                  </span>
                  <span className="line-clamp-2 text-white/85">{sample.text}</span>
                  <span className="text-test-muted">{sample.expect}</span>
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  )
}

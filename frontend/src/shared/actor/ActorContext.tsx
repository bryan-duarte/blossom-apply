import { useQueryClient } from '@tanstack/react-query'
import { useRouter } from '@tanstack/react-router'
import { useState, type ReactNode } from 'react'
import { t } from '../i18n/t'
import { ActorContext, useActor } from './context'
import { ACTORS, currentActor, saveActor, type ActorRole } from './store'

export function ActorProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient()
  const router = useRouter()
  const [actor, setActor] = useState(currentActor)

  const switchTo = (role: ActorRole) => {
    saveActor(role)
    setActor(ACTORS[role])
    queryClient.clear()
    void router.invalidate()
  }

  return <ActorContext value={{ actor, switchTo }}>{children}</ActorContext>
}

const ROLE_LABELS: Record<ActorRole, string> = {
  member: t('actor.member'),
  luis: t('actor.luis'),
  supervisor: t('actor.supervisor'),
}

export function ActorSwitch() {
  const { actor, switchTo } = useActor()
  return (
    <div
      role="radiogroup"
      aria-label={t('actor.label')}
      className="flex rounded-md bg-navy/5 p-0.5"
    >
      {(Object.keys(ACTORS) as ActorRole[]).map((role) => {
        const selected = actor.role === role
        return (
          <button
            key={role}
            type="button"
            role="radio"
            aria-checked={selected}
            onClick={() => switchTo(role)}
            className={`rounded px-3 py-1 text-sm transition-colors focus-visible:outline-2 focus-visible:outline-navy ${
              selected ? 'bg-white text-navy shadow-sm' : 'text-navy/60 hover:text-navy'
            }`}
          >
            {ROLE_LABELS[role]}
          </button>
        )
      })}
    </div>
  )
}

import type { QueryClient } from '@tanstack/react-query'
import { useQuery } from '@tanstack/react-query'
import { createRootRouteWithContext, Link, Outlet } from '@tanstack/react-router'
import { ActorProvider, ActorSwitch } from '../shared/actor/ActorContext'
import { useActor } from '../shared/actor/context'
import type { ActorRole } from '../shared/actor/store'
import { healthQuery } from '../shared/api/health'
import { t } from '../shared/i18n/t'

export const Route = createRootRouteWithContext<{ queryClient: QueryClient }>()({
  component: RootLayout,
})

const navLinkClass = 'rounded-md px-3 py-1.5 text-sm text-navy/70 hover:text-navy'
const activeNavLinkClass = 'bg-white text-navy shadow-sm'

const LINKS: { to: '/ana' | '/luis' | '/rules'; label: string; roles: ActorRole[] }[] = [
  { to: '/ana', label: t('nav.member'), roles: ['member'] },
  { to: '/luis', label: t('nav.review'), roles: ['luis', 'supervisor'] },
  { to: '/rules', label: t('nav.rules'), roles: ['luis', 'supervisor'] },
]

function RootLayout() {
  return (
    <ActorProvider>
      <Shell />
    </ActorProvider>
  )
}

function Shell() {
  const health = useQuery(healthQuery)
  const { actor } = useActor()
  return (
    <div className="min-h-screen">
      <header className="flex flex-wrap items-center justify-between gap-3 border-b border-navy/10 px-6 py-3">
        <div className="flex items-center gap-6">
          <span className="font-semibold tracking-tight">Blossom</span>
          <nav className="flex gap-1">
            {LINKS.filter((link) => link.roles.includes(actor.role)).map((link) => (
              <Link
                key={link.to}
                to={link.to}
                className={navLinkClass}
                activeProps={{ className: activeNavLinkClass }}
              >
                {link.label}
              </Link>
            ))}
          </nav>
        </div>
        <div className="flex items-center gap-4">
          <ActorSwitch />
          <span className={`text-xs ${health.isSuccess ? 'text-success' : 'text-error'}`}>
            {health.isSuccess ? t('status.apiUp') : t('status.apiDown')}
          </span>
        </div>
      </header>
      <main className="mx-auto max-w-5xl px-6 py-8">
        <Outlet />
      </main>
    </div>
  )
}

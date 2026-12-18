import type { QueryClient } from '@tanstack/react-query'
import { useQuery } from '@tanstack/react-query'
import { createRootRouteWithContext, Link, Outlet } from '@tanstack/react-router'
import { healthQuery } from '../shared/api/health'
import { t } from '../shared/i18n/t'

export const Route = createRootRouteWithContext<{ queryClient: QueryClient }>()({
  component: RootLayout,
})

const navLinkClass = 'rounded-md px-3 py-1.5 text-sm text-navy/70 hover:text-navy'
const activeNavLinkClass = 'bg-white text-navy shadow-sm'

function RootLayout() {
  const health = useQuery(healthQuery)
  return (
    <div className="min-h-screen">
      <header className="flex items-center justify-between border-b border-navy/10 px-6 py-3">
        <span className="font-semibold tracking-tight">Blossom</span>
        <nav className="flex gap-1">
          <Link to="/ana" className={navLinkClass} activeProps={{ className: activeNavLinkClass }}>
            {t('nav.member')}
          </Link>
          <Link to="/luis" className={navLinkClass} activeProps={{ className: activeNavLinkClass }}>
            {t('nav.review')}
          </Link>
          <Link
            to="/rules"
            className={navLinkClass}
            activeProps={{ className: activeNavLinkClass }}
          >
            {t('nav.rules')}
          </Link>
        </nav>
        <span className={`text-xs ${health.isSuccess ? 'text-success' : 'text-error'}`}>
          {health.isSuccess ? t('status.apiUp') : t('status.apiDown')}
        </span>
      </header>
      <main className="mx-auto max-w-5xl px-6 py-8">
        <Outlet />
      </main>
    </div>
  )
}

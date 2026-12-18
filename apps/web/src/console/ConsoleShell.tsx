import { useQuery } from '@tanstack/react-query'
import { Link, Outlet, useSearch } from '@tanstack/react-router'
import type { ReactNode } from 'react'
import { queueQuery } from '../case-review/api'
import { inView, VIEWS, type QueueView } from '../case-review/search'
import { ApiError } from '../shared/api/http'
import type { StaffMember } from '../shared/api/types'
import { t } from '../shared/i18n/t'
import { isAdmin, meQuery } from '../shared/staff/api'
import { ErrorNotice } from '../shared/ui/ErrorNotice'
import { Icon, type IconName } from '../shared/ui/Icon'
import { Logo } from '../shared/ui/Logo'

const VIEW_ICONS: Record<QueueView, IconName> = {
  open: 'inbox',
  decide: 'check',
  supervisor: 'up',
  person: 'user',
  working: 'spark',
  done: 'archive',
}

const navItem =
  'press flex min-h-10 items-center gap-3 rounded-xl px-3 text-[15px] hover:bg-navy/5 focus-visible:outline-2 focus-visible:outline-navy'
const navActive = 'bg-clay font-semibold hover:bg-clay'

export function ConsoleShell() {
  const me = useQuery(meQuery)
  if (me.isPending) {
    return <div aria-hidden className="m-3 h-40 animate-pulse rounded-3xl bg-white/60" />
  }
  if (me.isError) {
    const noAccess = me.error instanceof ApiError && me.error.code === 'no_access'
    return noAccess ? (
      <NoAccess />
    ) : (
      <div className="p-6">
        <ErrorNotice error={me.error} />
      </div>
    )
  }
  return (
    <div className="h-full lg:grid lg:grid-cols-[256px_minmax(0,1fr)]">
      <Sidebar me={me.data} />
      <main className="min-h-0 lg:h-full lg:overflow-auto">
        <Outlet />
      </main>
    </div>
  )
}

function Sidebar({ me }: { me: StaffMember }) {
  const queue = useQuery(queueQuery)
  const search = useSearch({ strict: false }) as { view?: QueueView }
  const current = search.view ?? 'open'
  return (
    <nav
      aria-label="Console"
      className="flex gap-1 overflow-x-auto border-b border-sand bg-white p-3 lg:m-3 lg:flex-col lg:overflow-y-auto lg:rounded-3xl lg:border"
    >
      <div className="flex-none px-2 py-1 lg:pb-4">
        <Logo />
      </div>
      <Group label={t('console.cases')}>
        {VIEWS.map(({ view, label }) => {
          const count = queue.data?.filter((summary) => inView(summary, view)).length ?? 0
          return (
            <Link
              key={view}
              to="/luis"
              search={{ view }}
              className={navItem}
              activeOptions={{ includeSearch: false }}
              activeProps={{ className: current === view ? navActive : '' }}
            >
              <Icon name={VIEW_ICONS[view]} />
              <span className="truncate">{label}</span>
              {count > 0 && <span className="ml-auto text-[13px] text-steel">{count}</span>}
            </Link>
          )
        })}
      </Group>
      {isAdmin(me) && (
        <Group label={t('console.admin')}>
          <Link to="/roles" className={navItem} activeProps={{ className: navActive }}>
            <Icon name="shield" />
            <span className="truncate">{t('nav.roles')}</span>
          </Link>
          <Link to="/rules" className={navItem} activeProps={{ className: navActive }}>
            <Icon name="sliders" />
            <span className="truncate">{t('nav.rules')}</span>
          </Link>
        </Group>
      )}
      <div className="mt-auto hidden items-center gap-3 border-t border-sand px-2 pt-4 lg:flex">
        <span className="grid size-9 flex-none place-items-center rounded-full bg-navy text-[13px] font-semibold text-white">
          {initials(me.name)}
        </span>
        <span className="min-w-0">
          <span className="block truncate text-sm font-semibold">{me.name}</span>
          <span className="block text-[13px] text-steel">{t(`role.${me.role}`)}</span>
        </span>
      </div>
    </nav>
  )
}

function Group({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="flex flex-none gap-1 lg:flex-col">
      <p className="hidden px-3 pt-3 pb-1 text-[13px] font-medium text-steel lg:block">{label}</p>
      {children}
    </div>
  )
}

function NoAccess() {
  return (
    <div className="grid h-full place-items-center p-8 text-center">
      <div className="max-w-md space-y-3">
        <Logo />
        <h1 className="text-[32px] leading-tight font-semibold tracking-[-0.03em]">
          {t('console.noAccessTitle')}
        </h1>
        <p className="text-steel">{t('console.noAccessBody')}</p>
      </div>
    </div>
  )
}

function initials(name: string): string {
  return name
    .split(' ')
    .map((part) => part[0])
    .join('')
    .slice(0, 2)
}

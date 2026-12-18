import { useQuery } from '@tanstack/react-query'
import { Link, Outlet, useSearch } from '@tanstack/react-router'
import type { ReactNode } from 'react'
import { queueQuery } from '../case-review/api'
import { countInView, VIEWS, type QueueView } from '../case-review/search'
import { ApiError } from '../shared/api/http'
import type { StaffMember } from '../shared/api/types'
import { t } from '../shared/i18n/t'
import { isAdmin, meQuery } from '../shared/staff/api'
import { Avatar } from '../shared/ui/Avatar'
import { ErrorNotice } from '../shared/ui/ErrorNotice'
import { Icon, type IconName } from '../shared/ui/Icon'
import { Logo } from '../shared/ui/Logo'
import { SignOutButton } from '../shared/ui/SignOutButton'

const VIEW_ICONS: Record<QueueView, IconName> = {
  open: 'inbox',
  decide: 'check',
  supervisor: 'up',
  person: 'user',
  working: 'spark',
  done: 'archive',
}

const navItem =
  'press flex min-h-10 flex-none items-center gap-3 rounded-xl px-3 text-[15px] text-navy/80 hover:bg-navy/5 hover:text-navy focus-visible:outline-2 focus-visible:outline-navy'
const navActive = 'bg-clay font-semibold text-navy hover:bg-clay'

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
    <div className="h-full lg:grid lg:grid-cols-[272px_minmax(0,1fr)]">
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
      <div className="flex flex-none flex-col justify-center px-2 py-1 lg:pb-5">
        <Logo />
        <span className="hidden pl-9 text-xs font-medium text-steel lg:block">
          {t('console.product')}
        </span>
      </div>
      <Group label={t('console.cases')}>
        {VIEWS.map(({ view, label }) => {
          const count = queue.data ? countInView(queue.data.counts, view) : 0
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
              {count > 0 && <Count value={count} strong={view === 'decide'} />}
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
          <Link to="/documents" className={navItem} activeProps={{ className: navActive }}>
            <Icon name="book" />
            <span className="truncate">{t('nav.documents')}</span>
          </Link>
          <Link to="/advanced" className={navItem} activeProps={{ className: navActive }}>
            <Icon name="spark" />
            <span className="truncate">{t('nav.advanced')}</span>
          </Link>
        </Group>
      )}
      <div className="mt-auto hidden items-center gap-3 rounded-2xl bg-clay/60 p-3 lg:flex">
        <Avatar name={me.name} />
        <span className="min-w-0 flex-1">
          <span className="block truncate text-sm font-semibold">{me.name}</span>
          <span className="flex items-center gap-1 text-[13px] text-steel">
            <Icon name={isAdmin(me) ? 'shieldCheck' : 'userCheck'} size={13} />
            {t(`role.${me.role}`)}
          </span>
        </span>
        <SignOutButton className="ml-auto" />
      </div>
      <SignOutButton className="sticky right-0 ml-auto self-center bg-white lg:hidden" />
    </nav>
  )
}

function Group({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="flex flex-none gap-1 lg:flex-col">
      <p className="hidden px-3 pt-4 pb-1.5 text-xs font-semibold text-steel lg:block">{label}</p>
      {children}
    </div>
  )
}

function Count({ value, strong }: { value: number; strong: boolean }) {
  return (
    <span
      className={`ml-auto min-w-6 rounded-full px-1.5 text-center text-xs leading-5 font-semibold tabular-nums ${
        strong ? 'bg-navy text-white' : 'bg-clay text-steel'
      }`}
    >
      {value}
    </span>
  )
}

function NoAccess() {
  return (
    <div className="grid h-full place-items-center p-8 text-center">
      <div className="grid max-w-md justify-items-center gap-3">
        <span className="grid size-14 place-items-center rounded-2xl bg-white text-navy">
          <Icon name="lock" size={24} />
        </span>
        <h1 className="text-[32px] leading-tight font-semibold tracking-[-0.03em]">
          {t('console.noAccessTitle')}
        </h1>
        <p className="text-steel">{t('console.noAccessBody')}</p>
      </div>
    </div>
  )
}

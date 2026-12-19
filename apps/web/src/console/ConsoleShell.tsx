import { useQuery } from '@tanstack/react-query'
import { Link, Outlet } from '@tanstack/react-router'
import { queueQuery } from '../case-review/api'
import { countInView } from '../case-review/search'
import { ApiError } from '../shared/api/http'
import type { StaffMember } from '../shared/api/types'
import { t } from '../shared/i18n/t'
import { isAdmin, meQuery } from '../shared/staff/api'
import { Avatar } from '../shared/ui/Avatar'
import { ErrorNotice } from '../shared/ui/ErrorNotice'
import { Icon, type IconName } from '../shared/ui/Icon'
import { Logo } from '../shared/ui/Logo'
import { SignOutButton } from '../shared/ui/SignOutButton'

// The rail: one icon per area with its name under it, so nobody has to guess.
const railItem =
  'press relative flex min-h-11 flex-none items-center gap-2 rounded-2xl px-3 text-navy/70 hover:bg-white hover:text-navy focus-visible:outline-2 focus-visible:outline-navy lg:w-16 lg:flex-col lg:justify-center lg:gap-1 lg:px-1 lg:py-2'
const railActive = 'bg-white text-navy'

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
    <div className="h-full lg:grid lg:grid-cols-[72px_minmax(0,1fr)]">
      <Rail me={me.data} />
      <main className="min-h-0 bg-white lg:my-2 lg:h-[calc(100%-1rem)] lg:overflow-auto lg:rounded-l-3xl">
        <Outlet />
      </main>
    </div>
  )
}

function Rail({ me }: { me: StaffMember }) {
  const queue = useQuery(queueQuery)
  // Cases whose turn is this person's, the same rule as the list: an admin's are the second
  // approvals, a reviewer's the cases ready for a decision.
  const counts = queue.data?.counts
  const ready = counts ? countInView(counts, isAdmin(me) ? 'supervisor' : 'decide') : 0
  return (
    <nav
      aria-label="Console"
      className="flex items-center gap-1 overflow-x-auto border-b border-sand px-3 py-2 lg:flex-col lg:overflow-visible lg:border-b-0 lg:px-0 lg:py-4"
    >
      <span className="flex-none px-1 lg:pb-5">
        <Logo withName={false} />
      </span>
      <RailLink
        to="/luis"
        icon="inbox"
        label={t('console.cases')}
        short={t('console.cases')}
        count={ready}
      />
      {isAdmin(me) && (
        <>
          <span
            aria-hidden
            className="mx-1 h-6 w-px flex-none bg-sand lg:mx-0 lg:my-2 lg:h-px lg:w-6"
          />
          <RailLink to="/roles" icon="shield" label={t('nav.roles')} short={t('nav.rolesShort')} />
          <RailLink to="/rules" icon="sliders" label={t('nav.rules')} short={t('nav.rulesShort')} />
          <RailLink
            to="/documents"
            icon="book"
            label={t('nav.documents')}
            short={t('nav.documentsShort')}
          />
          <RailLink
            to="/advanced"
            icon="spark"
            label={t('nav.advanced')}
            short={t('nav.advancedShort')}
          />
        </>
      )}
      <div className="ml-auto flex flex-none items-center gap-1 lg:mt-auto lg:ml-0 lg:flex-col">
        <span
          title={`${me.name} · ${t(`role.${me.role}`)}`}
          className="grid size-11 place-items-center"
        >
          <Avatar name={me.name} size="sm" />
          <span className="sr-only">
            {me.name}, {t(`role.${me.role}`)}
          </span>
        </span>
        <SignOutButton />
      </div>
    </nav>
  )
}

type RailLinkProps = {
  to: '/luis' | '/roles' | '/rules' | '/documents' | '/advanced'
  icon: IconName
  label: string
  short: string
  count?: number
}

function RailLink({ to, icon, label, short, count = 0 }: RailLinkProps) {
  return (
    <Link to={to} title={label} className={railItem} activeProps={{ className: railActive }}>
      <Icon name={icon} size={20} />
      <span
        aria-hidden
        className="text-[13px] font-medium whitespace-nowrap lg:text-[11px] lg:leading-tight"
      >
        {short}
      </span>
      <span className="sr-only">{label}</span>
      {count > 0 && (
        <span className="absolute top-1 right-1 min-w-4 rounded-full bg-navy px-1 text-center text-[10px] leading-4 font-semibold text-white tabular-nums">
          {count}
        </span>
      )}
    </Link>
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

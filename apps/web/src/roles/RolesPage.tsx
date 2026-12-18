import { useQuery } from '@tanstack/react-query'
import type { StaffMember, StaffRole } from '../shared/api/types'
import { t } from '../shared/i18n/t'
import { meQuery, staffQuery, useChangeRole } from '../shared/staff/api'
import { Avatar } from '../shared/ui/Avatar'
import { Badge } from '../shared/ui/Badge'
import { Card } from '../shared/ui/Card'
import { ErrorNotice } from '../shared/ui/ErrorNotice'
import { Icon, type IconName } from '../shared/ui/Icon'
import { Illustration } from '../shared/ui/Illustration'
import { PageHeader } from '../shared/ui/PageHeader'

const ROLES: StaffRole[] = ['luis', 'supervisor', 'no_access']

const ROLE_ICONS: Record<StaffRole, IconName> = {
  luis: 'userCheck',
  supervisor: 'shieldCheck',
  no_access: 'lock',
}

// What each role can do. The API enforces the same rules; this table only explains them.
const CAPABILITIES: { label: string; roles: StaffRole[] }[] = [
  { label: t('roles.cap.read'), roles: ['luis', 'supervisor'] },
  { label: t('roles.cap.approve'), roles: ['luis', 'supervisor'] },
  { label: t('roles.cap.reject'), roles: ['luis', 'supervisor'] },
  { label: t('roles.cap.approveOver'), roles: ['supervisor'] },
  { label: t('roles.cap.rules'), roles: ['supervisor'] },
  { label: t('roles.cap.roles'), roles: ['supervisor'] },
]

const CHANGED = new Intl.DateTimeFormat('en-US', {
  month: 'short',
  day: 'numeric',
  year: 'numeric',
})

export function RolesPage() {
  const me = useQuery(meQuery)
  const staff = useQuery(staffQuery)
  const change = useChangeRole()
  const saved = change.data
  return (
    <div className="grid max-w-[1200px] gap-6 p-4 sm:p-6 lg:p-8">
      <PageHeader
        icon="users"
        title={t('roles.title')}
        lead={t('roles.lead')}
        actions={<Illustration name="access-lock" size="xs" className="hidden sm:block" />}
      />
      <div className="grid items-start gap-6 *:min-w-0 xl:grid-cols-[minmax(0,1.1fr)_minmax(0,1fr)]">
        <Card title={t('roles.matrixTitle')} icon="shieldCheck">
          <div className="overflow-x-auto">
            <table className="w-full min-w-[460px] text-sm">
              <caption className="sr-only">{t('roles.matrixTitle')}</caption>
              <thead>
                <tr className="border-b border-sand text-left align-bottom">
                  <th scope="col" className="py-2 pr-4 text-[13px] font-medium text-steel">
                    {t('roles.can')}
                  </th>
                  {ROLES.map((role) => {
                    const people = staff.data?.filter((member) => member.role === role).length
                    return (
                      <th key={role} scope="col" className="w-24 px-2 py-2 text-center">
                        <span className="grid justify-items-center gap-1">
                          <Icon name={ROLE_ICONS[role]} size={17} />
                          <span className="font-semibold">{t(`role.${role}`)}</span>
                          {people !== undefined && (
                            <span className="text-xs font-normal text-steel tabular-nums">
                              {t(people === 1 ? 'roles.personOne' : 'roles.people').replace(
                                '{count}',
                                String(people),
                              )}
                            </span>
                          )}
                        </span>
                      </th>
                    )
                  })}
                </tr>
              </thead>
              <tbody>
                {CAPABILITIES.map((capability) => (
                  <tr key={capability.label} className="border-b border-sand last:border-b-0">
                    <th scope="row" className="py-3 pr-4 text-left font-normal">
                      {capability.label}
                    </th>
                    {ROLES.map((role) => {
                      const allowed = capability.roles.includes(role)
                      return (
                        <td key={role} className="px-2 py-3 text-center">
                          <span
                            className={`inline-grid size-7 place-items-center rounded-full ${
                              allowed ? 'bg-success/10 text-success' : 'text-fog'
                            }`}
                          >
                            <Icon name={allowed ? 'check' : 'x'} size={15} strokeWidth={2.4} />
                          </span>
                          <span className="sr-only">
                            {allowed ? t('roles.yes') : t('roles.no')}
                          </span>
                        </td>
                      )
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>

        <Card
          title={t('roles.team')}
          icon="users"
          description={t('roles.teamNote')}
          aside={
            staff.data && (
              <Badge>{t('roles.people').replace('{count}', String(staff.data.length))}</Badge>
            )
          }
        >
          {saved && (
            <p
              role="status"
              className="mb-3 flex items-center gap-2 rounded-xl bg-success/10 px-4 py-3 text-sm font-medium text-success"
            >
              <Icon name="check" size={16} strokeWidth={2.2} />
              {t('roles.saved')
                .replace('{name}', saved.name)
                .replace('{role}', t(`role.${saved.role}`))}
            </p>
          )}
          {change.error && <ErrorNotice error={change.error} />}
          {staff.isPending && (
            <div aria-hidden className="space-y-3">
              {[0, 1, 2].map((row) => (
                <div key={row} className="h-12 animate-pulse rounded-2xl bg-clay" />
              ))}
            </div>
          )}
          {staff.isError && <ErrorNotice error={staff.error} />}
          {staff.data && (
            <ul className="divide-y divide-sand">
              {staff.data.map((member) => (
                <StaffRow
                  key={member.id}
                  member={member}
                  isMe={member.id === me.data?.id}
                  pending={change.isPending && change.variables?.staffId === member.id}
                  onChange={(role) => change.mutate({ staffId: member.id, role })}
                />
              ))}
            </ul>
          )}
        </Card>
      </div>
    </div>
  )
}

type RowProps = {
  member: StaffMember
  isMe: boolean
  pending: boolean
  onChange: (role: StaffRole) => void
}

function StaffRow({ member, isMe, pending, onChange }: RowProps) {
  const selectId = `role-${member.id}`
  return (
    <li className="flex flex-wrap items-center gap-x-3 gap-y-2 py-3 first:pt-0 last:pb-0">
      <Avatar name={member.name} size="sm" />
      <span className="grid min-w-0 flex-1">
        <span className="flex items-center gap-2 font-semibold">
          <span className="truncate">{member.name}</span>
          {isMe && <Badge>{t('roles.you')}</Badge>}
        </span>
        <span className="text-[13px] text-steel">
          {t('roles.changedOn').replace('{date}', CHANGED.format(new Date(member.updated_at)))}
        </span>
      </span>
      {isMe ? (
        <span className="flex items-center gap-1.5 text-sm text-steel">
          <Icon name="lock" size={14} />
          {t(`role.${member.role}`)}
          <span className="sr-only">. {t('roles.ownLocked')}</span>
        </span>
      ) : (
        <span className="relative">
          <label htmlFor={selectId} className="sr-only">
            {t('roles.roleFor').replace('{name}', member.name)}
          </label>
          <select
            id={selectId}
            value={member.role}
            disabled={pending}
            aria-busy={pending || undefined}
            onChange={(event) => onChange(event.target.value as StaffRole)}
            className="min-h-10 appearance-none rounded-full border border-sand bg-white pr-9 pl-4 text-sm font-medium hover:border-steel focus:border-navy focus:outline-none focus-visible:ring-1 focus-visible:ring-navy disabled:opacity-50"
          >
            {ROLES.map((role) => (
              <option key={role} value={role}>
                {t(`role.${role}`)}
              </option>
            ))}
          </select>
          <Icon
            name="chevronDown"
            size={15}
            className="pointer-events-none absolute top-1/2 right-3.5 -translate-y-1/2 text-steel"
          />
        </span>
      )}
    </li>
  )
}

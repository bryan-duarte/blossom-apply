import { useQuery } from '@tanstack/react-query'
import type { StaffMember, StaffRole } from '../shared/api/types'
import { t } from '../shared/i18n/t'
import { meQuery, staffQuery, useChangeRole } from '../shared/staff/api'
import { Avatar } from '../shared/ui/Avatar'
import { Badge } from '../shared/ui/Badge'
import { Card, IconTile } from '../shared/ui/Card'
import { ErrorNotice } from '../shared/ui/ErrorNotice'
import { Icon, type IconName } from '../shared/ui/Icon'
import { PageHeader } from '../shared/ui/PageHeader'

const ROLES: StaffRole[] = ['luis', 'supervisor', 'no_access']

const ROLE_ICONS: Record<StaffRole, IconName> = {
  luis: 'userCheck',
  supervisor: 'shieldCheck',
  no_access: 'lock',
}

const lines = (text: string) => text.split('|').filter(Boolean)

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
      <PageHeader icon="users" title={t('roles.title')} lead={t('roles.lead')} />
      <ul className="grid gap-3 sm:grid-cols-[repeat(auto-fit,minmax(240px,1fr))]">
        {ROLES.map((role) => {
          const people = staff.data?.filter((member) => member.role === role).length
          return (
            <li
              key={role}
              className="grid content-start gap-3 rounded-3xl border border-sand bg-white p-5 sm:p-6"
            >
              <div className="flex items-start justify-between gap-3">
                <IconTile name={ROLE_ICONS[role]} />
                {people !== undefined && (
                  <span className="text-[13px] text-steel tabular-nums">
                    {t(people === 1 ? 'roles.personOne' : 'roles.people').replace(
                      '{count}',
                      String(people),
                    )}
                  </span>
                )}
              </div>
              <div className="grid gap-1">
                <h2 className="text-lg font-semibold tracking-[-0.02em]">{t(`role.${role}`)}</h2>
                <p className="text-sm text-steel">{t(`roles.${role}.about`)}</p>
              </div>
              <ul className="grid gap-1.5 border-t border-sand pt-3 text-sm">
                {lines(t(`roles.${role}.can`)).map((line) => (
                  <li key={line} className="flex gap-2">
                    <Icon
                      name="check"
                      size={16}
                      strokeWidth={2.4}
                      className="mt-0.5 text-success"
                    />
                    {line}
                  </li>
                ))}
                {lines(t(`roles.${role}.cannot`)).map((line) => (
                  <li key={line} className="flex gap-2 text-steel">
                    <Icon name="x" size={16} className="mt-0.5" />
                    {t('roles.cannotPrefix')} {line.charAt(0).toLowerCase() + line.slice(1)}
                  </li>
                ))}
              </ul>
            </li>
          )
        })}
      </ul>
      <Card title={t('roles.team')} icon="users" description={t('roles.teamNote')}>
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
        {staff.isPending && <div aria-hidden className="h-40 animate-pulse rounded-2xl bg-clay" />}
        {staff.isError && <ErrorNotice error={staff.error} />}
        {staff.data && (
          <div className="overflow-x-auto">
            <table className="w-full text-[15px]">
              <thead className="text-left text-[13px] text-steel">
                <tr className="border-b border-sand">
                  <th className="py-2 pr-4 font-medium">{t('roles.name')}</th>
                  <th className="py-2 pr-4 font-medium">{t('roles.role')}</th>
                  <th className="py-2 font-medium">{t('roles.changed')}</th>
                </tr>
              </thead>
              <tbody>
                {staff.data.map((member) => (
                  <StaffRow
                    key={member.id}
                    member={member}
                    isMe={member.id === me.data?.id}
                    pending={change.isPending && change.variables?.staffId === member.id}
                    onChange={(role) => change.mutate({ staffId: member.id, role })}
                  />
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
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
    <tr className="border-b border-sand last:border-b-0">
      <td className="py-3 pr-4">
        <span className="flex items-center gap-3">
          <Avatar name={member.name} size="sm" />
          <span className="font-semibold">{member.name}</span>
          {isMe && <Badge>{t('roles.you')}</Badge>}
        </span>
      </td>
      <td className="py-3 pr-4">
        {isMe ? (
          <span className="flex items-center gap-2 text-sm text-steel">
            <Icon name="lock" size={14} />
            {t(`role.${member.role}`)}. {t('roles.ownLocked')}
          </span>
        ) : (
          <>
            <label htmlFor={selectId} className="sr-only">
              {t('roles.roleFor').replace('{name}', member.name)}
            </label>
            <select
              id={selectId}
              value={member.role}
              disabled={pending}
              aria-busy={pending || undefined}
              onChange={(event) => onChange(event.target.value as StaffRole)}
              className="min-h-10 rounded-xl border border-fog bg-white px-3 text-[15px] hover:border-steel focus:border-navy focus:outline-none focus-visible:ring-1 focus-visible:ring-navy disabled:opacity-50"
            >
              {ROLES.map((role) => (
                <option key={role} value={role}>
                  {t(`role.${role}`)}
                </option>
              ))}
            </select>
          </>
        )}
      </td>
      <td className="py-3 whitespace-nowrap text-steel">
        {CHANGED.format(new Date(member.updated_at))}
      </td>
    </tr>
  )
}

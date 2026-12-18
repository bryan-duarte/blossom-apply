import { useQuery } from '@tanstack/react-query'
import type { StaffMember, StaffRole } from '../shared/api/types'
import { t } from '../shared/i18n/t'
import { meQuery, staffQuery, useChangeRole } from '../shared/staff/api'
import { Card } from '../shared/ui/Card'
import { ErrorNotice } from '../shared/ui/ErrorNotice'
import { Icon } from '../shared/ui/Icon'

const ROLES: StaffRole[] = ['luis', 'supervisor', 'no_access']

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
    <div className="grid gap-5 p-4 sm:p-6 lg:p-8">
      <header className="grid gap-2">
        <p className="text-sm font-semibold text-terracotta">{t('console.admin')}</p>
        <h1 className="text-[32px] leading-tight font-semibold tracking-[-0.04em] sm:text-[40px]">
          {t('roles.title')}
        </h1>
        <p className="max-w-[68ch] text-steel">{t('roles.lead')}</p>
      </header>
      <ul className="grid gap-3 sm:grid-cols-[repeat(auto-fit,minmax(240px,1fr))]">
        {ROLES.map((role) => (
          <li
            key={role}
            className="grid content-start gap-3 rounded-[28px] border border-sand bg-white p-6"
          >
            <h2 className="text-lg font-semibold">{t(`role.${role}`)}</h2>
            <p className="text-sm text-steel">{t(`roles.${role}.about`)}</p>
            <ul className="grid gap-1.5 text-sm">
              {lines(t(`roles.${role}.can`)).map((line) => (
                <li key={line} className="flex gap-2">
                  <Icon name="check" size={16} strokeWidth={2.4} className="mt-0.5 text-success" />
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
        ))}
      </ul>
      <Card
        title={t('roles.team')}
        aside={<span className="text-sm text-steel">{t('roles.teamNote')}</span>}
      >
        {saved && (
          <p role="status" className="mb-3 rounded-xl bg-success/10 px-4 py-3 text-sm text-success">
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
      <td className="py-3 pr-4 font-semibold">
        {member.name}
        {isMe && <span className="ml-2 text-[13px] font-normal text-steel">{t('roles.you')}</span>}
      </td>
      <td className="py-3 pr-4">
        {isMe ? (
          <span className="text-sm text-steel">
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
              className="min-h-10 rounded-xl border border-fog bg-white px-3 text-[15px] focus:border-navy focus:outline-none focus-visible:ring-1 focus-visible:ring-navy disabled:opacity-50"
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

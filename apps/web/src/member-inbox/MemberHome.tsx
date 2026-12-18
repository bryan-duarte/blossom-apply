import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { ACTORS } from '../shared/actor/store'
import type { AccountTransaction } from '../shared/api/types'
import { money } from '../shared/format'
import { t } from '../shared/i18n/t'
import { useDraft } from '../shared/test-mode/draft-context'
import { Button } from '../shared/ui/Button'
import { ErrorNotice } from '../shared/ui/ErrorNotice'
import { Logo } from '../shared/ui/Logo'
import { Activity } from './Activity'
import { accountQuery } from './api'
import { Composer } from './Composer'
import { Requests } from './Requests'

const [FIRST_NAME] = ACTORS.member.name.split(' ')

export function MemberHome() {
  const account = useQuery(accountQuery)
  const draft = useDraft()
  const [fee, setFee] = useState<AccountTransaction | null>(null)
  const [notice, setNotice] = useState<string | null>(null)

  const open = (transaction: AccountTransaction | null) => {
    setFee(transaction)
    setNotice(null)
    draft.setText('')
    draft.setOpen(true)
  }
  const close = () => draft.setOpen(false)

  return (
    <div className="mx-auto max-w-[1040px] px-4 pb-16 sm:px-6">
      <header className="flex flex-wrap items-center justify-between gap-3 py-5">
        <Logo />
        <div className="flex items-center gap-3">
          <Button size="sm" onClick={() => open(null)}>
            {t('member.writeToUs')}
          </Button>
          <span
            aria-hidden
            className="grid size-9 place-items-center rounded-full bg-navy text-[13px] font-semibold text-white"
          >
            AT
          </span>
        </div>
      </header>

      <section className="grid gap-2 pt-6 pb-8">
        <h1 className="text-[40px] leading-[1.05] font-semibold tracking-[-0.05em] sm:text-[56px]">
          {t('member.hello')}{' '}
          <em className="font-serif font-medium tracking-[-0.04em]">{FIRST_NAME}</em>
        </h1>
        {account.data && (
          <div className="grid gap-0.5 pt-4">
            <span className="text-sm text-steel">
              {t('member.accountName')
                .replace('{name}', account.data.name)
                .replace('{last4}', account.data.last4)}
            </span>
            <span className="text-[44px] leading-tight font-bold tracking-[-0.06em] tabular-nums sm:text-[52px]">
              {money(account.data.available)}
            </span>
            <span className="text-sm text-steel">{t('member.available')}</span>
          </div>
        )}
      </section>

      {notice && (
        <p role="status" className="mb-4 rounded-2xl bg-navy px-5 py-3.5 text-sm text-white">
          {notice}
        </p>
      )}

      <div className="grid items-start gap-6 lg:grid-cols-[minmax(0,1fr)_340px]">
        <section
          aria-labelledby="activity-title"
          className="rounded-[28px] border border-sand bg-white px-5 pt-5 pb-3 sm:px-7"
        >
          <div className="flex items-baseline justify-between gap-3">
            <h2 id="activity-title" className="text-xl font-semibold tracking-[-0.02em]">
              {t('member.activity')}
            </h2>
            <span className="text-sm text-steel">{t('member.newestFirst')}</span>
          </div>
          {account.isPending && (
            <div aria-hidden className="mt-4 space-y-3 pb-4">
              {[0, 1, 2, 3].map((row) => (
                <div key={row} className="h-12 animate-pulse rounded-xl bg-clay" />
              ))}
            </div>
          )}
          {account.isError && (
            <div className="py-4">
              <ErrorNotice error={account.error} />
            </div>
          )}
          {account.data && <Activity transactions={account.data.transactions} onAskRefund={open} />}
        </section>
        <Requests />
      </div>

      {draft.isOpen && (
        <Composer
          fee={fee}
          onClose={close}
          onSent={() => {
            close()
            setNotice(t('member.sent'))
          }}
        />
      )}
    </div>
  )
}

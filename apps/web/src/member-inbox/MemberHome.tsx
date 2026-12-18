import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { ACTORS } from '../shared/actor/store'
import type { AccountTransaction, MemberAccount } from '../shared/api/types'
import { money } from '../shared/format'
import { t } from '../shared/i18n/t'
import { useDraft } from '../shared/test-mode/draft-context'
import { Avatar } from '../shared/ui/Avatar'
import { Button } from '../shared/ui/Button'
import { ErrorNotice } from '../shared/ui/ErrorNotice'
import { Icon } from '../shared/ui/Icon'
import { Logo } from '../shared/ui/Logo'
import { Activity } from './Activity'
import { accountQuery, conversationsQuery } from './api'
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
    <div className="mx-auto max-w-[1080px] px-4 pb-16 sm:px-6">
      <header className="flex flex-wrap items-center justify-between gap-3 border-b border-sand py-4">
        <Logo />
        <div className="flex items-center gap-3">
          <Button size="sm" onClick={() => open(null)}>
            <Icon name="message" size={16} />
            {t('member.writeToUs')}
          </Button>
          <span className="flex items-center gap-2.5">
            <Avatar name={ACTORS.member.name} />
            <span className="hidden text-sm font-medium sm:block">{ACTORS.member.name}</span>
          </span>
        </div>
      </header>

      <section className="grid gap-6 pt-10 pb-8">
        <h1 className="text-[40px] leading-[1.05] font-semibold tracking-[-0.05em] sm:text-[52px]">
          {t('member.hello')}{' '}
          <em className="font-serif font-medium tracking-[-0.04em]">{FIRST_NAME}</em>
        </h1>
        {account.isPending && (
          <div aria-hidden className="h-[164px] animate-pulse rounded-3xl bg-white/70" />
        )}
        {account.data && <AccountPanel account={account.data} />}
      </section>

      {notice && (
        <p
          role="status"
          className="slide-up mb-6 flex items-center gap-3 rounded-2xl bg-success/10 px-5 py-3.5 text-sm font-medium text-success"
        >
          <Icon name="check" size={18} strokeWidth={2.2} />
          <span className="flex-1">{notice}</span>
          <button
            type="button"
            aria-label={t('common.dismiss')}
            onClick={() => setNotice(null)}
            className="press grid size-8 place-items-center rounded-full hover:bg-success/10 focus-visible:outline-2 focus-visible:outline-success"
          >
            <Icon name="x" size={16} />
          </button>
        </p>
      )}

      <div className="grid items-start gap-6 lg:grid-cols-[minmax(0,1fr)_360px]">
        <section
          aria-labelledby="activity-title"
          className="rounded-3xl border border-sand bg-white px-5 pt-5 pb-2 sm:px-6"
        >
          <div className="flex items-center justify-between gap-3">
            <h2 id="activity-title" className="text-lg font-semibold tracking-[-0.02em]">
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

function AccountPanel({ account }: { account: MemberAccount }) {
  const conversations = useQuery(conversationsQuery)
  const asked = new Set(conversations.data?.map((conversation) => conversation.transaction_id))
  const fees = account.transactions.filter((entry) => entry.refundable_fee && !asked.has(entry.id))
  const openRequests =
    conversations.data?.filter((conversation) => conversation.step !== 'answered').length ?? 0
  const facts = [
    { icon: 'receipt' as const, label: t('member.feesToAsk'), value: String(fees.length) },
    { icon: 'message' as const, label: t('member.openRequests'), value: String(openRequests) },
  ]
  return (
    <section
      aria-label={t('member.accountLabel')}
      className="grid gap-6 rounded-3xl bg-navy p-6 text-white sm:grid-cols-[minmax(0,1fr)_auto] sm:items-end sm:p-7"
    >
      <div className="grid gap-1">
        <span className="flex items-center gap-2 text-sm text-white/75">
          <Icon name="card" size={16} />
          {t('member.accountName')
            .replace('{name}', account.name)
            .replace('{last4}', account.last4)}
        </span>
        <span className="pt-2 text-[44px] leading-none font-bold tracking-[-0.05em] tabular-nums sm:text-[56px]">
          {money(account.available)}
        </span>
        <span className="text-sm text-white/75">{t('member.available')}</span>
      </div>
      <dl className="grid grid-cols-2 gap-2 sm:w-[300px]">
        {facts.map((fact) => (
          <div key={fact.label} className="grid gap-1 rounded-2xl bg-white/[0.07] px-4 py-3">
            <dt className="flex items-center gap-1.5 text-[13px] text-white/70">
              <Icon name={fact.icon} size={14} />
              {fact.label}
            </dt>
            <dd className="text-2xl font-semibold tracking-[-0.03em] tabular-nums">{fact.value}</dd>
          </div>
        ))}
      </dl>
    </section>
  )
}

import { useQuery } from '@tanstack/react-query'
import { Link, Outlet, useRouterState } from '@tanstack/react-router'
import { useEffect, useRef, useState } from 'react'
import { ACTORS } from '../shared/actor/store'
import type { AccountTransaction } from '../shared/api/types'
import { t } from '../shared/i18n/t'
import { useDraft } from '../shared/test-mode/draft-context'
import { useNudge } from '../shared/test-mode/nudge-context'
import { Avatar } from '../shared/ui/Avatar'
import { Icon } from '../shared/ui/Icon'
import { Logo } from '../shared/ui/Logo'
import { SignOutButton } from '../shared/ui/SignOutButton'
import { accountQuery, conversationsQuery } from './api'
import { AskContext } from './ask'
import { Composer } from './Composer'

const navItem =
  'press flex min-h-10 flex-none items-center gap-3 rounded-xl px-3 text-[15px] text-navy/80 hover:bg-navy/5 hover:text-navy focus-visible:outline-2 focus-visible:outline-navy'
const navActive = 'bg-clay font-semibold text-navy hover:bg-clay lg:bg-white lg:hover:bg-white'

export function MemberShell() {
  const draft = useDraft()
  const { setNudge } = useNudge()
  const account = useQuery(accountQuery)
  const conversations = useQuery(conversationsQuery)
  const [fee, setFee] = useState<AccountTransaction | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const main = useRef<HTMLElement>(null)
  const pathname = useRouterState({ select: (state) => state.location.pathname })

  // A new page starts at its top, with its title in view.
  useEffect(() => {
    main.current?.scrollTo({ top: 0 })
    main.current?.parentElement?.scrollTo({ top: 0 })
  }, [pathname])

  // A sample message can name its fee: the first one with that date not disputed yet.
  const disputed = new Set(conversations.data?.map((item) => item.transaction_id))
  const sampleFee = draft.feeDate
    ? account.data?.transactions.find(
        (entry) => entry.refundable_fee && entry.date === draft.feeDate && !disputed.has(entry.id),
      )
    : undefined

  const ask = (transaction: AccountTransaction | null) => {
    setFee(transaction)
    setNotice(null)
    draft.setText('')
    draft.setFeeDate(null)
    draft.setOpen(true)
  }
  const close = () => draft.setOpen(false)

  return (
    <AskContext value={ask}>
      <div className="h-full lg:grid lg:grid-cols-[248px_minmax(0,1fr)]">
        <MemberNav />
        <main ref={main} className="min-h-0 lg:h-full lg:overflow-auto">
          <div className="mx-auto grid max-w-[880px] gap-4 p-4 sm:p-6 lg:px-8 lg:py-6">
            {notice && <SentNotice text={notice} onDismiss={() => setNotice(null)} />}
            <Outlet />
          </div>
        </main>
      </div>
      {draft.isOpen && (
        <Composer
          fee={sampleFee ?? fee}
          onClose={close}
          onSent={() => {
            close()
            setNotice(t('member.sent'))
            setNudge({ text: t('test.nudgeSent'), role: 'luis', path: '/luis' })
          }}
        />
      )}
    </AskContext>
  )
}

function MemberNav() {
  const account = useQuery(accountQuery)
  const conversations = useQuery(conversationsQuery)
  const open = conversations.data?.filter((item) => item.step !== 'answered').length ?? 0
  return (
    <nav
      aria-label={t('member.nav')}
      className="flex gap-1 overflow-x-auto border-b border-sand bg-white p-3 lg:flex-col lg:overflow-y-auto lg:border-b-0 lg:bg-transparent lg:px-3 lg:py-6"
    >
      <div className="flex flex-none flex-col justify-center px-2 py-1 lg:pb-5">
        <Logo />
        <span className="hidden pl-9 text-xs font-medium text-steel lg:block">
          {t('member.product')}
        </span>
      </div>
      <div className="flex flex-none gap-1 lg:flex-col lg:pt-2">
        <Link
          to="/ana"
          className={navItem}
          activeOptions={{ exact: true }}
          activeProps={{ className: navActive }}
        >
          <Icon name="ledger" />
          <span className="truncate">{t('member.navActivity')}</span>
        </Link>
        <Link to="/ana/requests" className={navItem} activeProps={{ className: navActive }}>
          <Icon name="message" />
          <span className="truncate">{t('member.navRequests')}</span>
          {open > 0 && (
            <span className="ml-auto min-w-6 rounded-full bg-clay px-1.5 text-center text-xs leading-5 font-semibold text-steel tabular-nums">
              {open}
            </span>
          )}
        </Link>
      </div>
      <div className="mt-auto hidden items-center gap-3 p-3 lg:flex">
        <Avatar name={ACTORS.member.name} />
        <span className="min-w-0 flex-1">
          <span className="block truncate text-sm font-semibold">{ACTORS.member.name}</span>
          <span className="flex items-center gap-1 text-[13px] text-steel">
            <Icon name="card" size={13} />
            {account.data
              ? t('member.roleLine').replace('{last4}', account.data.last4)
              : t('actor.member')}
          </span>
        </span>
        <SignOutButton className="ml-auto" />
      </div>
      <SignOutButton className="sticky right-0 ml-auto self-center bg-white lg:hidden" />
    </nav>
  )
}

function SentNotice({ text, onDismiss }: { text: string; onDismiss: () => void }) {
  return (
    <p
      role="status"
      className="slide-up flex items-center gap-3 rounded-2xl bg-success/10 px-5 py-3.5 text-sm font-medium text-success"
    >
      <Icon name="check" size={18} strokeWidth={2.2} />
      <span className="flex-1">{text}</span>
      <button
        type="button"
        aria-label={t('common.dismiss')}
        onClick={onDismiss}
        className="press grid size-8 place-items-center rounded-full hover:bg-success/10 focus-visible:outline-2 focus-visible:outline-success"
      >
        <Icon name="x" size={16} />
      </button>
    </p>
  )
}

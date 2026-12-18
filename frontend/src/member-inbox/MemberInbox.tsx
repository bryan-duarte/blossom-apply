import { t } from '../shared/i18n/t'

export function MemberInbox() {
  return (
    <section>
      <h1 className="text-2xl font-semibold">{t('member.title')}</h1>
      <p className="mt-2 text-navy/60">{t('placeholder.soon')}</p>
    </section>
  )
}

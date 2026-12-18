import { createFileRoute } from '@tanstack/react-router'
import { t } from '../shared/i18n/t'

export const Route = createFileRoute('/_console/luis/')({
  component: NoCaseChosen,
})

function NoCaseChosen() {
  return (
    <div className="grid h-full min-h-60 place-items-center p-8">
      <p className="max-w-xs text-center text-steel">{t('queue.pick')}</p>
    </div>
  )
}

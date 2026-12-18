import { createFileRoute } from '@tanstack/react-router'
import { t } from '../shared/i18n/t'
import { Icon } from '../shared/ui/Icon'

export const Route = createFileRoute('/_console/luis/')({
  component: NoCaseChosen,
})

function NoCaseChosen() {
  return (
    <div className="grid h-full min-h-60 place-items-center p-8">
      <div className="grid max-w-xs justify-items-center gap-3 text-center">
        <span className="grid size-14 place-items-center rounded-2xl bg-white text-navy">
          <Icon name="inbox" size={24} />
        </span>
        <p className="font-semibold">{t('queue.pickTitle')}</p>
        <p className="text-sm text-steel">{t('queue.pick')}</p>
      </div>
    </div>
  )
}

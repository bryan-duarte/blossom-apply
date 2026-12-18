import { useQueryClient } from '@tanstack/react-query'
import { useNavigate } from '@tanstack/react-router'
import { t } from '../i18n/t'
import { clearSession, SIGN_IN_PATH } from '../session/store'
import { Icon } from './Icon'

// Ends the demo session on this browser and goes back to the sign-in page.
export function SignOutButton({ className = '' }: { className?: string }) {
  const queryClient = useQueryClient()
  const navigate = useNavigate()

  const signOut = () => {
    clearSession()
    queryClient.clear()
    void navigate({ to: SIGN_IN_PATH })
  }

  return (
    <button
      type="button"
      onClick={signOut}
      aria-label={t('signOut.action')}
      title={t('signOut.action')}
      className={`press grid size-9 flex-none place-items-center rounded-full text-steel hover:bg-navy/5 hover:text-navy focus-visible:outline-2 focus-visible:outline-navy ${className}`}
    >
      <Icon name="signOut" size={17} />
    </button>
  )
}

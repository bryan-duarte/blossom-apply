import { useMutation } from '@tanstack/react-query'
import { useNavigate } from '@tanstack/react-router'
import { useEffect, useState, type FormEvent } from 'react'
import { homePath } from '../shared/actor/guard'
import { api, errorMessage } from '../shared/api/http'
import { t } from '../shared/i18n/t'
import { saveSession } from '../shared/session/store'
import { Button } from '../shared/ui/Button'
import { IconTile } from '../shared/ui/Card'
import { Icon } from '../shared/ui/Icon'
import { Logo } from '../shared/ui/Logo'

type DemoSession = { token: string; expires_at: number }

const FIELD =
  'h-13 w-full rounded-xl border border-fog bg-white px-4 text-base text-navy placeholder:text-ash hover:border-steel focus:border-navy focus:outline-none disabled:opacity-60'

// The one sign-in of the demo, on the Navy studio background (Option 2, "Navy vault").
export function SignInPage() {
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [missing, setMissing] = useState(false)

  useEffect(() => {
    document.title = t('signIn.pageTitle')
  }, [])

  const signIn = useMutation({
    mutationFn: () =>
      api<DemoSession>('/session', { method: 'POST', body: { email: email.trim(), password } }),
    onSuccess: (session) => {
      saveSession(session.token, session.expires_at)
      void navigate({ to: homePath() })
    },
  })

  const submit = (event: FormEvent) => {
    event.preventDefault()
    const isMissing = !email.trim() || !password
    setMissing(isMissing)
    if (!isMissing) signIn.mutate()
  }

  const problem = missing ? t('signIn.missing') : signIn.isError ? errorMessage(signIn.error) : null
  const busy = signIn.isPending

  return (
    <div className="relative isolate flex min-h-full flex-col overflow-hidden bg-navy px-5 py-8 sm:px-10 sm:py-10">
      <img
        src="/backgrounds/sign-in-navy-1280.webp"
        srcSet="/backgrounds/sign-in-navy-1280.webp 1280w, /backgrounds/sign-in-navy-2560.webp 2560w"
        sizes="100vw"
        width={2560}
        height={1440}
        alt=""
        fetchPriority="high"
        className="absolute inset-0 -z-10 size-full object-cover"
      />

      <header className="mx-auto flex w-full max-w-[1200px] items-center gap-3 text-white">
        <Logo onNavy />
        <span className="rounded-xl bg-white px-2.5 py-1 text-sm font-medium text-navy">
          {t('signIn.demo')}
        </span>
      </header>

      <main className="flex flex-1 items-center justify-center py-10">
        <form
          noValidate
          onSubmit={submit}
          aria-busy={busy}
          className="slide-up flex w-full max-w-[440px] flex-col gap-5 rounded-3xl bg-white p-7 sm:p-10"
        >
          <div className="flex flex-col gap-2">
            <div className="mb-2">
              <IconTile name="lock" size="lg" tone="navy" />
            </div>
            <h1 className="text-[32px] leading-[1.16] font-semibold tracking-[-0.03em]">
              {t('signIn.titleStart')}{' '}
              <em className="font-serif font-medium tracking-[-0.02em]">{t('signIn.titleWord')}</em>
            </h1>
            <p className="text-steel">{t('signIn.lead')}</p>
          </div>

          <p className="flex items-start gap-2 rounded-xl bg-navy/5 px-3 py-2.5 text-sm leading-normal">
            <Icon name="info" size={15} className="mt-0.5" />
            {t('signIn.demoNote')}
          </p>

          {problem && (
            <p
              role="alert"
              className="flex items-start gap-2.5 rounded-xl bg-error/10 px-3.5 py-3 text-sm leading-normal text-error"
            >
              <Icon name="alert" size={17} className="mt-0.5" />
              {problem}
            </p>
          )}

          <div className="flex flex-col gap-2">
            <label htmlFor="sign-in-email" className="text-sm font-medium">
              {t('signIn.email')}
            </label>
            <input
              id="sign-in-email"
              type="email"
              autoComplete="username"
              inputMode="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              disabled={busy}
              aria-invalid={problem ? true : undefined}
              className={FIELD}
            />
          </div>

          <div className="flex flex-col gap-2">
            <label htmlFor="sign-in-password" className="text-sm font-medium">
              {t('signIn.password')}
            </label>
            <div className="relative">
              <input
                id="sign-in-password"
                type={showPassword ? 'text' : 'password'}
                autoComplete="current-password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                disabled={busy}
                aria-invalid={problem ? true : undefined}
                className={`${FIELD} pr-20`}
              />
              <button
                type="button"
                onClick={() => setShowPassword((shown) => !shown)}
                aria-label={t(
                  showPassword ? 'signIn.hidePasswordLabel' : 'signIn.showPasswordLabel',
                )}
                className="press absolute top-1.5 right-1.5 h-10 rounded-full px-3 text-sm font-medium hover:bg-navy/5 focus-visible:outline-2 focus-visible:outline-navy"
              >
                {t(showPassword ? 'signIn.hidePassword' : 'signIn.showPassword')}
              </button>
            </div>
          </div>

          <Button type="submit" variant="primary" pending={busy} className="mt-1 h-13">
            {t(busy ? 'signIn.submitting' : 'signIn.submit')}
          </Button>
        </form>
      </main>
    </div>
  )
}

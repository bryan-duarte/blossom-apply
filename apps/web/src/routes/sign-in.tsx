import { createFileRoute, redirect } from '@tanstack/react-router'
import { homePath } from '../shared/actor/guard'
import { sessionToken } from '../shared/session/store'
import { SignInPage } from '../sign-in/SignInPage'

export const Route = createFileRoute('/sign-in')({
  beforeLoad: () => {
    if (sessionToken()) throw redirect({ to: homePath() })
  },
  component: SignInPage,
})

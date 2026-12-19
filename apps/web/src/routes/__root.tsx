import type { QueryClient } from '@tanstack/react-query'
import { createRootRouteWithContext, Outlet, useRouterState } from '@tanstack/react-router'
import { ActorProvider } from '../shared/actor/ActorContext'
import { useActor } from '../shared/actor/context'
import { SIGN_IN_PATH } from '../shared/session/store'
import { DraftProvider } from '../shared/test-mode/draft'
import { NudgeProvider } from '../shared/test-mode/nudge'
import { TestRibbon } from '../shared/test-mode/TestRibbon'

export const Route = createRootRouteWithContext<{ queryClient: QueryClient }>()({
  component: RootLayout,
})

function RootLayout() {
  // The test ribbon picks a persona inside the demo, so it starts after sign-in.
  const onSignIn = useRouterState({ select: (state) => state.location.pathname === SIGN_IN_PATH })
  return (
    <ActorProvider>
      <DraftProvider>
        <NudgeProvider>
          <div className="flex h-dvh flex-col">
            {!onSignIn && <TestRibbon />}
            <Product />
          </div>
        </NudgeProvider>
      </DraftProvider>
    </ActorProvider>
  )
}

// A new persona gets a fresh product tree, so no screen keeps the last person's data.
function Product() {
  const { actor } = useActor()
  return (
    <div key={actor.role} className="min-h-0 flex-1 overflow-auto">
      <Outlet />
    </div>
  )
}

import type { QueryClient } from '@tanstack/react-query'
import { createRootRouteWithContext, Outlet } from '@tanstack/react-router'
import { ActorProvider } from '../shared/actor/ActorContext'
import { useActor } from '../shared/actor/context'
import { DraftProvider } from '../shared/test-mode/draft'
import { TestRibbon } from '../shared/test-mode/TestRibbon'

export const Route = createRootRouteWithContext<{ queryClient: QueryClient }>()({
  component: RootLayout,
})

function RootLayout() {
  return (
    <ActorProvider>
      <DraftProvider>
        <div className="flex h-dvh flex-col">
          <TestRibbon />
          <Product />
        </div>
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

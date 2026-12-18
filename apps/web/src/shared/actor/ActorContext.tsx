import { useQueryClient } from '@tanstack/react-query'
import { useRouter } from '@tanstack/react-router'
import { useState, type ReactNode } from 'react'
import { ActorContext } from './context'
import { ACTORS, currentActor, saveActor, type ActorRole } from './store'

export function ActorProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient()
  const router = useRouter()
  const [actor, setActor] = useState(currentActor)

  const switchTo = (role: ActorRole) => {
    saveActor(role)
    setActor(ACTORS[role])
    queryClient.clear()
    void router.invalidate()
  }

  return <ActorContext value={{ actor, switchTo }}>{children}</ActorContext>
}

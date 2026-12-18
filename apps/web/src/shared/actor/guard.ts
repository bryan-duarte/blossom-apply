import { redirect } from '@tanstack/react-router'
import { areaOf, currentActor, HOME_PATHS, type ActorArea } from './store'

export function homePath() {
  return HOME_PATHS[areaOf(currentActor().role)]
}

export function requireArea(area: ActorArea) {
  return () => {
    if (areaOf(currentActor().role) !== area) throw redirect({ to: homePath() })
  }
}

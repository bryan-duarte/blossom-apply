import { redirect } from '@tanstack/react-router'
import { sessionToken, SIGN_IN_PATH } from '../session/store'
import { areaOf, currentActor, HOME_PATHS, type ActorArea } from './store'

export function homePath() {
  return HOME_PATHS[areaOf(currentActor().role)]
}

export function requireArea(area: ActorArea) {
  return () => {
    if (!sessionToken()) throw redirect({ to: SIGN_IN_PATH })
    if (areaOf(currentActor().role) !== area) throw redirect({ to: homePath() })
  }
}

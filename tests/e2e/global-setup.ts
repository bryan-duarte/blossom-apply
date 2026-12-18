import { execFileSync } from 'node:child_process'
import { REPOSITORY_ROOT } from './support/env'
import { resetE2eCases } from './support/seed'

// The stack keeps running after the tests: developers run them against their own stack.
export default function globalSetup(): void {
  execFileSync('docker', ['compose', 'up', '-d', '--wait'], {
    cwd: REPOSITORY_ROOT,
    stdio: 'inherit',
  })
  resetE2eCases(true)
}

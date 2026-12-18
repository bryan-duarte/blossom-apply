import { expect, test } from '@playwright/test'
import { E2E_STALE } from '../support/env'
import { caseView, decideAsSupervisor, signIn } from '../support/session'
import { step } from '../support/steps'

test('Luis sees a conflict when an admin decided first', async ({ page, request }) => {
  await step(page, 'Luis opens the case', async () => {
    await signIn(page, 'Luis Ramírez')
    await page.goto(`/luis/cases/${E2E_STALE}`)
    await expect(page.getByRole('button', { name: 'Approve $35.00 refund' })).toBeEnabled()
  })
  await step(page, 'An admin approves it through the API', async () => {
    await decideAsSupervisor(request, E2E_STALE)
  })
  await step(page, 'Luis approves and sees the conflict', async () => {
    await page.getByRole('button', { name: 'Approve $35.00 refund' }).click()
    await expect(page.getByRole('alert')).toContainText('Someone already decided this case')
  })
  await step(page, 'The case has one decision', async () => {
    const decided = await caseView(request, E2E_STALE)
    expect(decided.decisions).toHaveLength(1)
  })
})

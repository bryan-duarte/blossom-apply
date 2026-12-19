import { expect, test } from '@playwright/test'
import { E2E_HAPPY } from '../support/env'
import { caseView, signIn } from '../support/session'
import { step } from '../support/steps'

test('Luis edits the reply and approves a refund', async ({ page, request }) => {
  await step(page, 'Luis signs in', async () => {
    await signIn(page, 'Luis Ramírez')
  })
  await step(page, 'Luis opens the case', async () => {
    await page.goto(`/luis/cases/${E2E_HAPPY}`)
    await expect(page.getByRole('heading', { name: 'Refund $35.00' })).toBeVisible()
  })
  await step(page, 'Luis edits the reply and adds an eval note', async () => {
    const reply = page.getByRole('textbox', { name: 'Reply to the member' })
    await reply.fill('Good news, Henry: the $35.00 Courtesy Pay fee is refunded today.')
    await page
      .getByRole('textbox', { name: /What should the assistant have done/ })
      .fill('Use the first name of the member.')
  })
  await step(page, 'Luis approves the refund', async () => {
    await page.getByRole('button', { name: 'Approve $35.00 refund' }).click()
    // The rail confirms the decision: on its way, or sent once core banking posted it.
    await expect(
      page.getByRole('status').getByText(/^(Approved\. The refund is on its way\.|Refund sent)$/),
    ).toBeVisible()
    // The decision history is in the Assistant tab of the work area.
    await page.getByRole('tab', { name: 'Assistant' }).click()
    const history = page.getByRole('region', { name: 'History' })
    await expect(history.getByText('Approved')).toBeVisible()
    await expect(history.getByText(/reply edited/)).toBeVisible()
  })
  await step(page, 'The refund waits for core banking', async () => {
    const approved = await caseView(request, E2E_HAPPY)
    expect(['refund_pending', 'resolved']).toContain(approved.status)
    expect(approved.decisions).toHaveLength(1)
  })
})

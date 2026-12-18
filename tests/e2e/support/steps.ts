import { test, type Page } from '@playwright/test'

// Each step ends with a full-page screenshot in the HTML report. Animations with an end are
// finished first; a loading pulse runs forever and stays as it is.
export async function step(page: Page, title: string, body: () => Promise<void>): Promise<void> {
  await test.step(title, async () => {
    await body()
    await page.evaluate(() => {
      for (const animation of document.getAnimations()) {
        const hasEnd = animation.effect?.getComputedTiming().endTime !== Infinity
        if (hasEnd) animation.finish()
      }
    })
    await test.info().attach(title, {
      body: await page.screenshot({ fullPage: true }),
      contentType: 'image/png',
    })
  })
}

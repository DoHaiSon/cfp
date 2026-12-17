/**
 * The search sheet on an iPhone sized screen in WebKit, in light and dark.
 * The results start right under the search bar, as they did not on the
 * live site, where they sat halfway down the screen.
 */
import { expect, test } from "@playwright/test";
import { SAMPLE_MONTH, openSite } from "./helpers.js";

for (const theme of ["light", "dark"]) {
  test(`results sit under the search bar, ${theme}`, async ({ page }, testInfo) => {
    await page.emulateMedia({ colorScheme: theme });
    await openSite(page, `date=${SAMPLE_MONTH}`);
    await page.locator("#search-toggle").click();
    const field = page.getByRole("combobox", { name: "Search conferences" });
    await field.fill("ic");
    const first = page.locator("#search-panel .sr-group-title, #search-panel .sr-row").first();
    await expect(first).toBeVisible();
    const bar = await field.boundingBox();
    const top = await first.boundingBox();
    expect(top.y).toBeGreaterThanOrEqual(bar.y + bar.height);
    expect(top.y - (bar.y + bar.height)).toBeLessThan(40);
    await testInfo.attach(`search-iphone-${theme}`, { body: await page.screenshot(), contentType: "image/png" });

    await field.fill("zzqxv");
    const note = page.locator("#search-panel .sr-empty");
    await expect(note).toBeVisible();
    const box = await note.boundingBox();
    expect(box.y - (bar.y + bar.height)).toBeLessThan(60);
  });
}

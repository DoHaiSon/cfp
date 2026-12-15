/**
 * Every button that can be seen has an accessible name, in each main state
 * of the page.
 */
import { expect, test } from "@playwright/test";
import { SAMPLE_MONTH, openSite, visibleEvents } from "./helpers.js";

/**
 * Check the accessible name of each visible button.
 *
 * Parameters
 * ----------
 * page
 *     Playwright page.
 * where
 *     Name of the state, used in failure messages.
 *
 * Returns
 * -------
 * A promise that resolves when all buttons were checked.
 */
async function expectNamedButtons(page, where) {
  const buttons = page.getByRole("button");
  const count = await buttons.count();
  expect(count, `${where}: buttons found`).toBeGreaterThan(0);
  for (let index = 0; index < count; index += 1) {
    const button = buttons.nth(index);
    if (!(await button.isVisible())) continue;
    const html = await button.evaluate((element) => element.outerHTML.slice(0, 160));
    await expect(button, `${where}: ${html}`).toHaveAccessibleName(/\S/);
  }
}

test("every visible button has an accessible name", async ({ page }) => {
  await openSite(page, `date=${SAMPLE_MONTH}`);
  await expectNamedButtons(page, "month view");

  await visibleEvents(page).first().click();
  await expect(page.locator("#detail h3", { hasText: /^change history$/i })).toBeVisible();
  await expectNamedButtons(page, "detail panel");
  await page.keyboard.press("Escape");
  await expect(page.locator("#detail")).toBeHidden();

  await page.locator('#view-switch [data-view="table"]').click();
  await expect(page.locator("#table-view table")).toBeVisible();
  await expectNamedButtons(page, "table view");
});

test.describe("narrow screen", () => {
  test.use({ viewport: { width: 390, height: 844 } });

  test("every visible button has an accessible name", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}`);
    await expectNamedButtons(page, "phone month view");
    await page.locator("#menu-toggle").click();
    await expect(page.locator("#sidebar")).toHaveClass(/open/);
    await expectNamedButtons(page, "filter sheet");
    await page.keyboard.press("Escape");
    await expect(page.locator("#sidebar")).not.toHaveClass(/open/);
    await page.locator(".agenda-row").first().click();
    await expect(page.locator("#detail")).toBeVisible();
    await expectNamedButtons(page, "detail sheet");
  });
});

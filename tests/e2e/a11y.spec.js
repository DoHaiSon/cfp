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

  for (const chip of ["Rank", "Status", "Milestones"]) {
    await page.getByRole("button", { name: new RegExp(`^${chip}`) }).click();
    await expect(page.getByRole("dialog", { name: chip })).toBeVisible();
    await expectNamedButtons(page, `${chip} popover`);
    await page.keyboard.press("Escape");
    await expect(page.getByRole("dialog", { name: chip })).toBeHidden();
  }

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
    await expectNamedButtons(page, "menu drawer");
    await page.keyboard.press("Escape");
    await expect(page.locator("#sidebar")).not.toHaveClass(/open/);
    await page.getByRole("button", { name: /^Place/ }).click();
    await expect(page.getByRole("dialog", { name: "Place" })).toBeVisible();
    await expectNamedButtons(page, "filter sheet");
    await page.keyboard.press("Escape");
    await expect(page.getByRole("dialog", { name: "Place" })).toBeHidden();
    await page.locator("#search-toggle").click();
    await page.getByRole("combobox", { name: "Search conferences" }).fill("ic");
    await expect(page.locator("#search-panel")).toBeVisible();
    await expectNamedButtons(page, "search sheet");
    await page.getByRole("button", { name: "Cancel" }).click();
    await page.locator(".agenda-row").first().click();
    await expect(page.locator("#detail")).toBeVisible();
    await expectNamedButtons(page, "detail sheet");
  });
});

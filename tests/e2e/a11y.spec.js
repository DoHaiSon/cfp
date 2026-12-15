/**
 * Every button that can be seen has an accessible name, in each main state
 * of the page.
 */
import { expect, test } from "@playwright/test";
import { SAMPLE_MONTH, filterButton, openSite, visibleEvents } from "./helpers.js";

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

  await filterButton(page).click();
  const filters = page.getByRole("dialog", { name: "Filters" });
  await expect(filters).toBeVisible();
  await expectNamedButtons(page, "filter panel");
  await page.keyboard.press("Escape");
  await expect(filters).toBeHidden();

  await page.getByRole("combobox", { name: "Search conferences" }).fill("ic");
  await expect(page.locator("#search-panel")).toBeVisible();
  await expectNamedButtons(page, "search panel");
  await page.keyboard.press("Escape");

  await page.getByRole("button", { name: "Year", exact: true }).click();
  await expect(page.getByRole("region", { name: "Year overview" }).getByRole("grid")).toHaveCount(12);
  await expectNamedButtons(page, "year view");
  await page.locator('#year-view [data-day="2027-03-09"]').click();
  await expect(page.getByRole("dialog", { name: "Tuesday, March 9" })).toBeVisible();
  await expectNamedButtons(page, "day list");
});

test("every day of the year view has a name", async ({ page }) => {
  await openSite(page, `date=${SAMPLE_MONTH}&view=year`);
  const days = page.locator("#year-view td[data-day]");
  await expect(days.first()).toBeVisible();
  const unnamed = await days.evaluateAll((cells) => cells.filter((cell) => !/\d{4}/.test(cell.getAttribute("aria-label") || "")).length);
  expect(unnamed).toBe(0);
  // One day only is in the tab order.
  await expect(page.locator('#year-view td[tabindex="0"]')).toHaveCount(1);
});

test.describe("narrow screen", () => {
  test.use({ viewport: { width: 390, height: 844 } });

  test("every visible button has an accessible name", async ({ page }) => {
    // March 9 has deadlines of ranked conferences, so its agenda has rows.
    await openSite(page, "date=2027-03-09");
    await expectNamedButtons(page, "phone month view");
    await filterButton(page).click();
    const filters = page.getByRole("dialog", { name: "Filters" });
    await expect(filters).toBeVisible();
    await expectNamedButtons(page, "filter sheet");
    await page.keyboard.press("Escape");
    await expect(filters).toBeHidden();
    await page.locator("#search-toggle").click();
    await page.getByRole("combobox", { name: "Search conferences" }).fill("ic");
    await expect(page.locator("#search-panel")).toBeVisible();
    await expectNamedButtons(page, "search sheet");
    await page.getByRole("button", { name: "Cancel" }).click();
    await page.locator("#agenda .agenda-row").first().click();
    await expect(page.locator("#detail")).toBeVisible();
    await expectNamedButtons(page, "detail sheet");
  });
});

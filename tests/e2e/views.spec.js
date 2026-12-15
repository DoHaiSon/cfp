/**
 * Theme, narrow screens and the table view.
 */
import { expect, test } from "@playwright/test";
import { SAMPLE_MONTH, openSite, waitReady } from "./helpers.js";

test("theme button cycles system, light, dark and the choice survives a reload", async ({ page }) => {
  await openSite(page);
  const html = page.locator("html");
  const button = page.locator("#theme-toggle");
  const stored = () => page.evaluate(() => window.localStorage.getItem("cfp.theme"));

  await expect(button).toHaveAttribute("aria-label", /System/);
  await expect(html).not.toHaveAttribute("data-theme");
  expect(await stored()).toBeNull();

  await button.click();
  await expect(html).toHaveAttribute("data-theme", "light");
  await expect(button).toHaveAttribute("aria-label", /Light/);
  expect(await stored()).toBe("light");

  await button.click();
  await expect(html).toHaveAttribute("data-theme", "dark");
  await expect(button).toHaveAttribute("aria-label", /Dark/);
  expect(await stored()).toBe("dark");

  await page.reload();
  await waitReady(page);
  await expect(html).toHaveAttribute("data-theme", "dark");
  await expect(button).toHaveAttribute("aria-label", /Dark/);

  await button.click();
  await expect(html).not.toHaveAttribute("data-theme");
  await expect(button).toHaveAttribute("aria-label", /System/);
  expect(await stored()).toBeNull();
});

test.describe("narrow screen", () => {
  test.use({ viewport: { width: 390, height: 844 } });

  test("a 390 px wide screen shows the month grid, not the list", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}`);
    await expect(page.locator("#phone-grid [role=grid]")).toBeVisible();
    await expect(page.locator("#calendar .fc-listMonth-view")).toHaveCount(0);
    await expect(page.locator('#view-switch [data-view="month"]')).toHaveAttribute("aria-pressed", "true");
    await expect(page.locator('#view-switch [data-view="week"]')).toBeHidden();
    await expect(page.locator("#menu-toggle")).toBeVisible();
  });

  test("the list view is in the menu drawer", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}`);
    await page.getByRole("button", { name: "Main menu" }).click();
    const drawer = page.locator("#sidebar");
    await expect(drawer).toHaveClass(/open/);
    await drawer.getByRole("button", { name: "List" }).click();
    await expect(drawer).not.toHaveClass(/open/);
    await expect(drawer.getByRole("button", { name: "List", includeHidden: true })).toHaveAttribute("aria-pressed", "true");
    await expect(page.locator("#calendar .fc-listMonth-view")).toBeVisible();
    // The list moves by month with the arrows of the bar.
    await expect(page.getByRole("button", { name: "Next", exact: true })).toBeVisible();
    await expect(page.locator("#menu-toggle")).toBeFocused();
    await expect(page.locator("#phone-month")).toBeHidden();
    await expect(page.locator("#calendar .fc-list-event").first()).toBeVisible();
    await expect(page).toHaveURL(/view=list/);
  });
});

test("the table view sorts when a header button is pressed", async ({ page }) => {
  await openSite(page);
  await page.locator('#view-switch [data-view="table"]').click();
  const view = page.locator("#table-view");
  await expect(view).toBeVisible();
  await expect(page.locator("#calendar")).toBeHidden();
  await expect(page).toHaveURL(/view=table/);
  const table = view.locator("table.cfp-table");
  await expect(table).toBeVisible();

  const header = table.locator("th").filter({ has: page.getByRole("button", { name: "Sort by Acronym" }) });
  await expect(header).not.toHaveAttribute("aria-sort");
  const names = () => table.locator("tbody td.acr button").allTextContents();
  const inOrder = (values, sign) => values.every((value, index) => {
    if (index === 0) return true;
    const a = values[index - 1].toLowerCase();
    const b = value.toLowerCase();
    return sign > 0 ? a <= b : a >= b;
  });

  await page.getByRole("button", { name: "Sort by Acronym" }).click();
  await expect(header).toHaveAttribute("aria-sort", "ascending");
  const ascending = await names();
  expect(ascending.length).toBeGreaterThan(1);
  expect(inOrder(ascending, 1)).toBe(true);

  await page.getByRole("button", { name: "Sort by Acronym" }).click();
  await expect(header).toHaveAttribute("aria-sort", "descending");
  const descending = await names();
  expect(inOrder(descending, -1)).toBe(true);
  expect(descending[0]).toBe(ascending[ascending.length - 1]);
});

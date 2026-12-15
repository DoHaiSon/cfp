/**
 * Theme, the Month and Year switch, the year overview and old links.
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

test("only Month and Year are offered", async ({ page }) => {
  await openSite(page, `date=${SAMPLE_MONTH}`);
  const views = page.getByRole("group", { name: "View", exact: true }).getByRole("button");
  await expect(views).toHaveText(["Month", "Year"]);
  await expect(page.getByRole("button", { name: "Month", exact: true })).toHaveAttribute("aria-pressed", "true");
});

test.describe("year view", () => {
  test("Year shows twelve small months with marked days", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}`);
    await page.getByRole("button", { name: "Year", exact: true }).click();
    await expect(page.getByRole("button", { name: "Year", exact: true })).toHaveAttribute("aria-pressed", "true");
    await expect(page).toHaveURL(/view=year/);
    await expect(page.locator("#range-title")).toHaveText("2027");
    const year = page.getByRole("region", { name: "Year overview" });
    await expect(year).toBeVisible();
    await expect(page.locator("#calendar")).toBeHidden();
    await expect(year.getByRole("grid")).toHaveCount(12);
    await expect(year.getByRole("button", { name: "Open January 2027" })).toBeVisible();
    await expect(year.getByRole("button", { name: "Open December 2027" })).toBeAttached();
    // Deadlines show as dots and conference days as a band.
    await expect(year.locator('[data-day="2027-03-09"] .yd-dot').first()).toBeVisible();
    // Only deadline types that are drawn are in the legend.
    const legend = year.getByRole("list", { name: "Colors" });
    await expect(legend).toContainText("Submission");
    await expect(legend).not.toContainText("Camera ready");
    await expect(year.locator('[data-day="2027-03-15"]')).toHaveClass(/yd-conf/);
    await expect(year.locator('[data-day="2027-03-03"]')).not.toHaveClass(/yd-has/);
  });

  test("a day opens its list, a row opens the details and Escape goes back", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}&view=year`);
    const year = page.getByRole("region", { name: "Year overview" });
    const day = year.locator('[data-day="2027-03-09"]');
    await expect(day).toHaveAttribute("aria-label", /^Tuesday, March 9, 2027, 4 events$/);
    await day.click();
    const list = page.getByRole("dialog", { name: "Tuesday, March 9" });
    await expect(list).toBeVisible();
    const rows = list.locator(".agenda-row");
    await expect(rows).toHaveCount(4);
    await expect(rows.first()).toBeFocused();

    await page.keyboard.press("Escape");
    await expect(list).toBeHidden();
    await expect(day).toBeFocused();

    await page.keyboard.press("Enter");
    await expect(list).toBeVisible();
    await rows.first().click();
    await expect(list).toBeHidden();
    const detail = page.locator("#detail");
    await expect(detail).toBeVisible();
    await expect(page).toHaveURL(/edition=/);
    await expect(detail.getByRole("button", { name: "Close details" })).toBeFocused();
    await page.keyboard.press("Escape");
    await expect(detail).toBeHidden();
  });

  test("the arrow keys move between days and the arrows of the bar change the year", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}&view=year`);
    const year = page.getByRole("region", { name: "Year overview" });
    await year.locator('[data-day="2027-03-09"]').click();
    await page.keyboard.press("Escape");
    await page.keyboard.press("ArrowRight");
    await expect(year.locator('[data-day="2027-03-10"]')).toBeFocused();
    await page.keyboard.press("ArrowDown");
    await expect(year.locator('[data-day="2027-03-17"]')).toBeFocused();

    await page.getByRole("button", { name: "Next", exact: true }).click();
    await expect(page.locator("#range-title")).toHaveText("2028");
    await page.getByRole("button", { name: "Previous", exact: true }).click();
    await expect(page.locator("#range-title")).toHaveText("2027");
  });

  test("a month title opens that month", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}&view=year`);
    await page.getByRole("button", { name: "Open May 2027" }).click();
    await expect(page.locator("#range-title")).toHaveText("May 2027");
    await expect(page.getByRole("button", { name: "Month", exact: true })).toHaveAttribute("aria-pressed", "true");
    await expect(page.locator("#calendar .fc-dayGridMonth-view")).toBeVisible();
    await expect(page).not.toHaveURL(/view=/);
    await expect(page).toHaveURL(/date=2027-05-01/);
  });
});

for (const old of ["week", "list", "table"]) {
  test(`an old link with view=${old} opens the month`, async ({ page }) => {
    await openSite(page, `view=${old}&date=${SAMPLE_MONTH}`);
    await expect(page.locator("#range-title")).toHaveText("March 2027");
    await expect(page.locator("#calendar .fc-dayGridMonth-view")).toBeVisible();
    await expect(page.getByRole("button", { name: "Month", exact: true })).toHaveAttribute("aria-pressed", "true");
  });
}

test.describe("phone year view", () => {
  test.use({ viewport: { width: 390, height: 844 }, hasTouch: true });

  test("a day opens its list as a bottom sheet", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}&view=year`);
    const year = page.getByRole("region", { name: "Year overview" });
    await expect(year.getByRole("grid")).toHaveCount(12);
    await year.locator('[data-day="2027-03-09"]').tap();
    const list = page.getByRole("dialog", { name: "Tuesday, March 9" });
    await expect(list).toBeVisible();
    await list.evaluate((element) => Promise.all(element.getAnimations().map((animation) => animation.finished)));
    const box = await list.boundingBox();
    expect(box.x).toBeLessThanOrEqual(1);
    expect(Math.round(box.y + box.height)).toBeGreaterThanOrEqual(843);
    await list.getByRole("button", { name: "Close" }).click();
    await expect(list).toBeHidden();
  });
});

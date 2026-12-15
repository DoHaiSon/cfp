/**
 * Loading, the month view and the detail panel.
 */
import { expect, test } from "@playwright/test";
import { SAMPLE_MONTH, openSite, visibleEvents } from "./helpers.js";

test("page loads and shows the sample data banner", async ({ page }) => {
  await openSite(page);
  await expect(page).toHaveTitle(/CFP Tracker/);
  const banner = page.locator("#demo-banner");
  await expect(banner).toBeVisible();
  await expect(banner).toHaveText(/sample data/i);
  await expect(page.locator("#status")).toHaveText("");
});

test("month view shows events", async ({ page }) => {
  await openSite(page, `date=${SAMPLE_MONTH}`);
  await expect(page.locator("#calendar .fc-dayGridMonth-view")).toBeVisible();
  await expect(page.locator("#range-title")).toHaveText("March 2027");
  await expect(visibleEvents(page).first()).toBeVisible();
  expect(await visibleEvents(page).count()).toBeGreaterThan(3);
});

test("the arrows and Today move the month", async ({ page }) => {
  await openSite(page, `date=${SAMPLE_MONTH}`);
  await page.getByRole("button", { name: "Next", exact: true }).click();
  await expect(page.locator("#range-title")).toHaveText("April 2027");
  await expect(page).toHaveURL(/date=2027-04-01/);
  await page.getByRole("button", { name: "Previous", exact: true }).click();
  await page.getByRole("button", { name: "Previous", exact: true }).click();
  await expect(page.locator("#range-title")).toHaveText("February 2027");
  await page.getByRole("button", { name: "Today", exact: true }).click();
  await expect(page.locator("#range-title")).not.toHaveText("February 2027");
  await expect(page).not.toHaveURL(/date=/);
});

test("conferences show as bars beside the deadline events", async ({ page }) => {
  await openSite(page, `date=${SAMPLE_MONTH}`);
  const bars = page.locator("#calendar .fc-event.ev-conference").filter({ visible: true });
  const deadlines = page.locator("#calendar .fc-event:not(.ev-conference)").filter({ visible: true });
  await expect(bars.first()).toBeVisible();
  await expect(deadlines.first()).toBeVisible();
  await expect(deadlines.first().locator(".ev-dot")).toHaveCount(1);
  await expect(bars.first().locator(".ev-dot")).toHaveCount(0);
  const fill = (locator) => locator.evaluate((element) => getComputedStyle(element).backgroundColor);
  expect(await fill(bars.first())).not.toBe(await fill(deadlines.first()));
});

test.describe("detail panel", () => {
  test("the details list the rank of every loaded table", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}`);
    await visibleEvents(page).first().click();
    const detail = page.locator("#detail");
    await expect(detail).toBeVisible();
    const tiles = detail.locator(".rank-tile");
    await expect(tiles).toHaveCount(3);
    await expect(tiles.first()).toContainText("ICORE 2026");
  });

  test("clicking an event opens the details with a Deadlines section and add to calendar", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}`);
    const event = visibleEvents(page).first();
    await event.click();
    const detail = page.locator("#detail");
    await expect(detail).toBeVisible();
    await expect(page.getByRole("dialog")).toBeVisible();
    await expect(detail.locator("#detail-title")).not.toBeEmpty();
    await expect(detail.locator("h3", { hasText: /^deadlines$/i })).toBeVisible();
    await expect(detail.locator("h3", { hasText: /^add to calendar$/i })).toBeVisible();
    await expect(page).toHaveURL(/edition=/);
  });

  test("Escape closes the details and focus returns to the event", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}`);
    const event = visibleEvents(page).first();
    const label = await event.getAttribute("aria-label");
    await event.click();
    const detail = page.locator("#detail");
    await expect(detail).toBeVisible();
    // Wait for the full record, which redraws the panel once more.
    await expect(detail.locator("h3", { hasText: /^change history$/i })).toBeVisible();
    await expect(detail.getByRole("button", { name: "Close details" })).toBeFocused();
    await page.keyboard.press("Escape");
    await expect(detail).toBeHidden();
    await expect(event).toBeFocused();
    const focused = await page.evaluate(() => ({
      label: document.activeElement && document.activeElement.getAttribute("aria-label"),
      isEvent: Boolean(document.activeElement && document.activeElement.classList.contains("fc-event")),
    }));
    expect(focused).toEqual({ label, isEvent: true });
    await expect(page).not.toHaveURL(/edition=/);
  });

  test("Tab to an event and Enter opens the details", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}`);
    let onEvent = false;
    for (let step = 0; step < 250 && !onEvent; step += 1) {
      await page.keyboard.press("Tab");
      onEvent = await page.evaluate(() => Boolean(document.activeElement && document.activeElement.classList.contains("fc-event")));
    }
    expect(onEvent, "Tab reaches a calendar event").toBe(true);
    await page.keyboard.press("Enter");
    const detail = page.locator("#detail");
    await expect(detail).toBeVisible();
    await expect(detail.locator("h3", { hasText: /^deadlines$/i })).toBeVisible();
    await expect(detail.getByRole("button", { name: "Close details" })).toBeFocused();
  });
});

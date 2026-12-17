/**
 * Loading, the month view and the detail panel.
 */
import { expect, test } from "@playwright/test";
import { SAMPLE_MONTH, openSite, visibleEvents } from "./helpers.js";

test("page loads and shows the sample data banner", async ({ page }) => {
  await openSite(page);
  await expect(page).toHaveTitle(/Calls For Papers Tracker/);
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
  test("the details list only the tables that rank the conference", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}&edition=icassp-2027`);
    const detail = page.locator("#detail");
    await expect(detail).toBeVisible();
    // ICASSP is in ICORE 2026 (A*) and CORE 2023 (A), not in CORE 2021.
    // Both are CORE tables, so they share one block.
    const tiles = detail.locator(".rank-tile");
    await expect(tiles).toHaveCount(1);
    await expect(tiles.first().locator(".rank-src")).toHaveText("CORE");
    await expect(tiles.first().locator(".rank-year")).toHaveText("ICORE 2026");
    await expect(tiles.first().locator(".rank-history")).toHaveText("A 2023");
    await expect(detail.locator(".rank-grid")).not.toContainText("2021");
    await expect(detail.locator(".rank-val", { hasText: "–" })).toHaveCount(0);
  });

  test("add to calendar has four choices that add every date at once", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}&edition=icassp-2027`);
    const detail = page.locator("#detail");
    const choices = detail.locator(".add-choice");
    await expect(choices).toHaveText(["Apple Calendar", "Google Calendar", "Outlook", "Download .ics"]);
    await expect(choices.locator(".cal-icon")).toHaveCount(4);
    await expect(detail.getByRole("link", { name: "Apple Calendar" })).toHaveAttribute("href", /^webcal:\/\/.*\/ics\/icassp\.ics$/);
    await expect(detail.getByRole("link", { name: "Google Calendar" })).toHaveAttribute("href", /calendar\.google\.com\/calendar\/r\?cid=webcal/);
    await expect(detail.getByRole("link", { name: "Outlook" })).toHaveAttribute("href", /outlook\.live\.com\/calendar\/0\/addfromweb\?url=/);
    await expect(detail.getByText(/work or school/i)).toHaveCount(0);
    await expect(detail.locator('input[type="checkbox"]')).toHaveCount(0);
    const download = page.waitForEvent("download");
    await detail.getByRole("button", { name: "Download .ics" }).click();
    const file = await download;
    expect(file.suggestedFilename()).toBe("icassp-2027.ics");
  });

  test("the details have no Copy link or Open homepage and list sources as tiles", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}&edition=icassp-2027`);
    const detail = page.locator("#detail");
    await expect(detail.locator(".add-choice")).toHaveCount(4);
    await expect(detail.getByRole("button", { name: "Copy link" })).toHaveCount(0);
    await expect(detail.getByText("Open homepage")).toHaveCount(0);
    const tiles = detail.locator(".link-grid .link-tile");
    await expect(detail.getByRole("link", { name: /2026/ })).toHaveAttribute("href", "https://example.org/proceedings/icassp/2026");
    await expect(tiles.filter({ hasText: "EasyChair" })).toHaveCount(1);
    await expect(detail.locator(".tag-list .tag", { hasText: /easychair/i })).toHaveCount(0);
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

test.describe("going to a date from the details", () => {
  test("the conference dates move the calendar and keep the panel open", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}&edition=icassp-2027`);
    const detail = page.locator("#detail");
    await expect(detail).toBeVisible();
    await expect(detail).not.toContainText("The file holds");
    await expect(detail.locator(".ms-go").first()).toHaveAttribute("title", /^Show /);
    await detail.locator(".fact-go").click();
    await expect(page.locator('#calendar td.fc-day[data-date="2027-01-10"]')).toBeVisible();
    await expect(detail).toBeVisible();
  });
});

test.describe("going to a date from the details on a phone", () => {
  test.use({ viewport: { width: 390, height: 844 }, hasTouch: true });

  test("a date closes the sheet and shows that month", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}&edition=icassp-2027`);
    const detail = page.locator("#detail");
    await expect(detail).toBeVisible();
    await detail.locator(".fact-go").click();
    await expect(detail).toBeHidden();
    await expect(page.locator('#phone-grid [data-day="2027-01-10"]')).toBeVisible();
  });
});

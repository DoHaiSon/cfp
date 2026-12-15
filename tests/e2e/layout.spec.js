/**
 * The calendar app layout: the full height month grid, the sidebar with its
 * mini calendar on wide screens, and the phone month grid with the day
 * agenda and the bottom sheet.
 */
import { expect, test } from "@playwright/test";
import { SAMPLE_MONTH, openSite, waitReady } from "./helpers.js";

/**
 * Whether the page can be scrolled sideways.
 *
 * Parameters
 * ----------
 * page
 *     Playwright page.
 *
 * Returns
 * -------
 * A promise of ``true`` when the document is wider than the window.
 */
function scrollsSideways(page) {
  return page.evaluate(() => document.documentElement.scrollWidth > document.documentElement.clientWidth
    || document.body.scrollWidth > document.body.clientWidth);
}

test.describe("wide screen", () => {
  test("the month grid fills the window below the bar and the page does not scroll", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}`);
    await expect(page.locator("#calendar .fc-dayGridMonth-view")).toBeVisible();
    await expect(page.locator("#sidebar")).toBeVisible();
    await expect(page.locator("#mini-cal [role=grid]")).toBeVisible();
    const sizes = await page.evaluate(() => ({
      scroll: document.documentElement.scrollHeight,
      height: window.innerHeight,
      bottom: document.getElementById("calendar").getBoundingClientRect().bottom,
    }));
    expect(sizes.scroll).toBeLessThanOrEqual(sizes.height);
    expect(sizes.bottom).toBeGreaterThan(sizes.height - 40);
    expect(await scrollsSideways(page)).toBe(false);
  });

  test("the mini calendar moves on its own and a day in it moves the main calendar", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}`);
    const mini = page.locator("#mini-cal");
    await expect(page.locator("#mini-title")).toHaveText("March 2027");
    await expect(mini.locator('[data-day="2027-03-01"]')).toHaveAttribute("aria-selected", "true");
    await expect(mini.locator(".mg-dot").first()).toBeVisible();

    await mini.getByRole("button", { name: "Next month" }).click();
    await expect(page.locator("#mini-title")).toHaveText("April 2027");
    await expect(page.locator("#range-title")).toHaveText("March 2027");

    await mini.locator('[data-day="2027-04-15"]').click();
    await expect(page.locator("#range-title")).toHaveText("April 2027");
    await expect(mini.locator('[data-day="2027-04-15"]')).toHaveAttribute("aria-selected", "true");
    await expect(page).toHaveURL(/date=2027-04-15/);
  });

  test("the mini calendar works from the keyboard", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}`);
    const mini = page.locator("#mini-cal");
    const start = mini.locator('[data-day="2027-03-01"]');
    await expect(start).toHaveAttribute("tabindex", "0");
    await start.focus();
    await page.keyboard.press("ArrowRight");
    await expect(mini.locator('[data-day="2027-03-02"]')).toBeFocused();
    await page.keyboard.press("PageDown");
    await expect(page.locator("#mini-title")).toHaveText("April 2027");
    await expect(mini.locator('[data-day="2027-04-02"]')).toBeFocused();
    await page.keyboard.press("Enter");
    await expect(page.locator("#range-title")).toHaveText("April 2027");
  });

  test("the menu button folds the sidebar and the choice survives a reload", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}`);
    const toggle = page.locator("#menu-toggle");
    const sidebar = page.locator("#sidebar");
    const stored = () => page.evaluate(() => window.localStorage.getItem("cfp.sidebar"));
    const calendarLeft = () => page.locator("#calendar").evaluate((element) => element.getBoundingClientRect().left);

    await expect(toggle).toHaveAttribute("aria-expanded", "true");
    const before = await calendarLeft();
    await toggle.click();
    await expect(sidebar).toBeHidden();
    await expect(toggle).toHaveAttribute("aria-expanded", "false");
    expect(await stored()).toBe("closed");
    await expect.poll(calendarLeft).toBeLessThan(before);

    await page.reload();
    await waitReady(page);
    await expect(sidebar).toBeHidden();
    await expect(toggle).toHaveAttribute("aria-expanded", "false");

    await toggle.click();
    await expect(sidebar).toBeVisible();
    expect(await stored()).toBeNull();
  });
});

test.describe("short wide screen", () => {
  test.use({ viewport: { width: 1280, height: 560 } });

  test("a day with more events than fit shows a more link that opens a popover", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}`);
    const more = page.locator("#calendar .fc-daygrid-more-link").filter({ visible: true }).first();
    await expect(more).toBeVisible();
    await more.click();
    const popover = page.locator("#calendar .fc-popover");
    await expect(popover).toBeVisible();
    await expect(popover.locator(".fc-event").first()).toBeVisible();
  });
});

test.describe("phone", () => {
  test.use({ viewport: { width: 390, height: 844 }, hasTouch: true });

  test("shows the month grid with the agenda of the selected day", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}`);
    await expect(page.locator("#phone-grid [role=grid]")).toBeVisible();
    await expect(page.locator("#calendar")).toBeHidden();
    await expect(page.locator("#sidebar")).toBeHidden();
    const grid = page.locator("#phone-grid");
    await expect(grid.locator('[data-day="2027-03-01"]')).toHaveAttribute("aria-selected", "true");
    await expect(grid.locator(".mg-bar").first()).toBeVisible();
    await expect(page.locator("#agenda-title")).toHaveText("Monday, March 1");
    await expect(page.locator(".agenda-row").first()).toBeVisible();
    expect(await scrollsSideways(page)).toBe(false);
  });

  test("tapping a day changes the agenda", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}`);
    const grid = page.locator("#phone-grid");
    await grid.locator('[data-day="2027-03-09"]').tap();
    await expect(page.locator("#agenda-title")).toHaveText("Tuesday, March 9");
    await expect(grid.locator('[data-day="2027-03-09"]')).toHaveAttribute("aria-selected", "true");
    await expect(page.locator(".agenda-row")).toHaveCount(4);
    await expect(page).toHaveURL(/date=2027-03-09/);

    await grid.locator('[data-day="2027-03-03"]').tap();
    await expect(page.locator("#agenda-title")).toHaveText("Wednesday, March 3");
    await expect(page.locator(".agenda-row")).toHaveCount(0);
    await expect(page.locator(".agenda-empty")).toBeVisible();
  });

  test("a swipe to the left shows the next month", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}`);
    await page.evaluate(() => {
      const element = document.getElementById("phone-grid");
      const box = element.getBoundingClientRect();
      const y = box.top + box.height / 2;
      const touch = (x) => new Touch({ identifier: 1, target: element, clientX: x, clientY: y });
      element.dispatchEvent(new TouchEvent("touchstart", { bubbles: true, touches: [touch(box.right - 40)], changedTouches: [touch(box.right - 40)] }));
      element.dispatchEvent(new TouchEvent("touchend", { bubbles: true, touches: [], changedTouches: [touch(box.left + 40)] }));
    });
    await expect(page.locator("#range-title")).toHaveText("April 2027");
    await expect(page.locator("#agenda-title")).toHaveText("Thursday, April 1");
  });

  test("an agenda row opens the details as a bottom sheet that closes", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}`);
    await page.locator('#phone-grid [data-day="2027-03-09"]').tap();
    const row = page.locator(".agenda-row").first();
    const detail = page.locator("#detail");

    await row.click();
    await expect(detail).toBeVisible();
    await expect(detail.locator(".sheet-grabber")).toBeVisible();
    await expect(detail.locator("h3", { hasText: /^deadlines$/i })).toBeVisible();
    await expect(page).toHaveURL(/edition=/);
    const box = await detail.boundingBox();
    expect(Math.round(box.y + box.height)).toBeGreaterThanOrEqual(843);
    expect(box.x).toBeLessThanOrEqual(1);

    await detail.getByRole("button", { name: "Close details" }).click();
    await expect(detail).toBeHidden();
    await expect(row).toBeFocused();
    await expect(page).not.toHaveURL(/edition=/);

    await row.click();
    await expect(detail.getByRole("button", { name: "Close details" })).toBeFocused();
    await page.keyboard.press("Escape");
    await expect(detail).toBeHidden();

    await row.click();
    await expect(detail).toBeVisible();
    // Wait for the full record, which draws the panel once more.
    await expect(detail.locator("h3", { hasText: /^change history$/i })).toBeVisible();
    // Let the sheet finish sliding up, or the handle moves under the pointer.
    await detail.evaluate((element) => Promise.all(element.getAnimations().map((animation) => animation.finished)));
    const grabber = await detail.locator(".sheet-grabber").boundingBox();
    const x = grabber.x + grabber.width / 2;
    const y = grabber.y + grabber.height / 2;
    await page.mouse.move(x, y);
    await page.mouse.down();
    await page.mouse.move(x, y + 120, { steps: 4 });
    await page.mouse.move(x, y + 320, { steps: 4 });
    await page.mouse.up();
    await expect(detail).toBeHidden();
  });

  test("the menu opens a drawer from the left with the views and the deadlines", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}`);
    const sidebar = page.locator("#sidebar");
    await page.getByRole("button", { name: "Main menu" }).click();
    await expect(sidebar).toHaveClass(/open/);
    await expect(sidebar).toBeVisible();
    await expect(page.locator("#sidebar-close")).toBeFocused();
    await expect(sidebar.getByRole("button", { name: "List" })).toBeVisible();
    await expect(sidebar.getByRole("heading", { name: "Upcoming deadlines" })).toBeVisible();
    await expect(page.locator("#mini-cal")).toBeHidden();
    await page.keyboard.press("Escape");
    await expect(sidebar).not.toHaveClass(/open/);
    await expect(page.locator("#menu-toggle")).toBeFocused();
    expect(await page.evaluate(() => window.localStorage.getItem("cfp.sidebar"))).toBeNull();
  });

  test("the filter chips scroll in one row and open as a bottom sheet", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}`);
    const chip = page.getByRole("button", { name: /^Topic/ });
    await expect(chip).toBeVisible();
    await chip.click();
    const dialog = page.getByRole("dialog", { name: "Topic" });
    await expect(dialog).toBeVisible();
    const box = await dialog.boundingBox();
    expect(box.x).toBeLessThanOrEqual(1);
    expect(Math.round(box.y + box.height)).toBeGreaterThanOrEqual(843);
    await dialog.getByRole("checkbox", { name: /Signal processing/ }).check();
    await expect(page).toHaveURL(/topic=signal-processing/);
    await dialog.getByRole("button", { name: "Done" }).click();
    await expect(dialog).toBeHidden();
    await expect(chip).toContainText("Signal processing");
    expect(await scrollsSideways(page)).toBe(false);
  });

  test("the search button opens search as a full screen sheet", async ({ page }) => {
    await openSite(page);
    const search = page.getByRole("combobox", { name: "Search conferences" });
    const toggle = page.getByRole("button", { name: "Search", exact: true });
    await expect(search).toBeHidden();
    await toggle.click();
    await expect(search).toBeVisible();
    await expect(search).toBeFocused();
    const sheet = await page.locator("#search-box").boundingBox();
    expect(sheet.x).toBeLessThanOrEqual(1);
    expect(sheet.width).toBeGreaterThanOrEqual(389);

    await search.fill("ICASSP");
    await expect(page.locator("#search-panel").getByRole("option").first()).toBeVisible();
    await search.press("Enter");
    await expect(page).toHaveURL(/q=ICASSP/);
    await expect(search).toBeHidden();
    await expect(toggle).toBeFocused();

    // Cancel leaves search and keeps the calendar as it was.
    await toggle.click();
    await expect(search).toHaveValue("ICASSP");
    await page.getByRole("button", { name: "Cancel" }).click();
    await expect(search).toBeHidden();
    await expect(page).toHaveURL(/q=ICASSP/);
    await expect(toggle).toBeFocused();
  });

  test("choosing a search result opens its details as a bottom sheet", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}`);
    await page.getByRole("button", { name: "Search", exact: true }).click();
    const search = page.getByRole("combobox", { name: "Search conferences" });
    await search.fill("neurips");
    await page.locator("#search-panel").getByRole("group", { name: "Conferences" }).getByRole("option").first().click();
    await expect(search).toBeHidden();
    const detail = page.locator("#detail");
    await expect(detail).toBeVisible();
    await expect(detail.locator("#detail-title")).toContainText("NeurIPS");
    await expect(page).toHaveURL(/edition=neurips-2027/);
  });
});

test("no width from 320 to 768 px scrolls sideways", async ({ page }) => {
  await openSite(page, `date=${SAMPLE_MONTH}`);
  for (const width of [320, 360, 414, 600, 768]) {
    await page.setViewportSize({ width, height: 740 });
    await expect(page.locator("#phone-grid [role=grid]")).toBeVisible();
    expect(await scrollsSideways(page), `${width} px`).toBe(false);
  }
});

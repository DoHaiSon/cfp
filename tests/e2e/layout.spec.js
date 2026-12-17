/**
 * The calendar app layout: the month grid that fills the window with the
 * slim footer under it on wide screens, and on phones the month grid with
 * the day agenda, the bottom toolbar and the bottom sheets.
 */
import { expect, test } from "@playwright/test";
import { SAMPLE_MONTH, filterButton, openSite, scrollsSideways } from "./helpers.js";

test.describe("wide screen", () => {
  test("the month grid fills the window and the footer sits under it", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}`);
    await expect(page.locator("#calendar .fc-dayGridMonth-view")).toBeVisible();
    const footer = page.locator("footer.foot");
    await expect(footer).toBeVisible();
    await expect(footer.getByRole("link", { name: "Source code" })).toHaveAttribute("href", "https://github.com/DoHaiSon/cfp");
    await expect(footer.getByRole("link", { name: "© 2026 Do Hai Son" })).toHaveAttribute("href", "https://dohaison.github.io/");
    await expect(footer.getByRole("link", { name: "About" })).toHaveAttribute("href", /docs\/ABOUT\.md$/);
    await expect(footer.getByRole("link", { name: "Disclaimer" })).toHaveAttribute("href", /DISCLAIMER\.md$/);
    // The sources and licences moved to the About page.
    await expect(footer.getByRole("link", { name: "GeoNames" })).toHaveCount(0);
    await expect(page.locator("#updated")).toHaveText(/^Updated /);
    const sizes = await page.evaluate(() => ({
      scroll: document.documentElement.scrollHeight,
      height: window.innerHeight,
      bottom: document.getElementById("calendar").getBoundingClientRect().bottom,
      footTop: document.querySelector(".foot").getBoundingClientRect().top,
      footBottom: document.querySelector(".foot").getBoundingClientRect().bottom,
    }));
    expect(sizes.scroll).toBeLessThanOrEqual(sizes.height);
    expect(sizes.footBottom).toBeLessThanOrEqual(sizes.height);
    expect(Math.abs(sizes.footTop - sizes.bottom)).toBeLessThan(4);
    // The footer is one slim strip, not a block of text.
    expect(sizes.footBottom - sizes.footTop).toBeLessThan(80);
    expect(await scrollsSideways(page)).toBe(false);
  });

  test("the bar holds the logo, the search and the theme, and nothing else", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}`);
    await expect(page.getByRole("link", { name: "Calls For Papers Tracker" })).toBeVisible();
    await expect(page.getByRole("combobox", { name: "Search conferences" })).toBeVisible();
    await expect(page.locator("#menu-toggle")).toHaveCount(0);
    await expect(page.getByRole("button", { name: /Export/ })).toHaveCount(0);
    await expect(page.locator("#result-count")).toHaveCount(0);
    await expect(filterButton(page)).toBeVisible();
    await expect(page.getByRole("button", { name: "Today", exact: true })).toBeVisible();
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
    // INFOCOM is held on March 5.
    await openSite(page, "date=2027-03-05");
    await expect(page.locator("#phone-grid [role=grid]")).toBeVisible();
    await expect(page.locator("#calendar")).toBeHidden();
    const grid = page.locator("#phone-grid");
    await expect(grid.locator('[data-day="2027-03-05"]')).toHaveAttribute("aria-selected", "true");
    await expect(grid.locator(".mg-bar").first()).toBeVisible();
    await expect(page.locator("#agenda-title")).toHaveText("Friday, March 5");
    await expect(page.locator("#agenda .agenda-row").first()).toBeVisible();
    expect(await scrollsSideways(page)).toBe(false);
  });

  test("tapping a day changes the agenda", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}`);
    const grid = page.locator("#phone-grid");
    await grid.locator('[data-day="2027-03-09"]').tap();
    await expect(page.locator("#agenda-title")).toHaveText("Tuesday, March 9");
    await expect(grid.locator('[data-day="2027-03-09"]')).toHaveAttribute("aria-selected", "true");
    await expect(page.locator("#agenda .agenda-row")).toHaveCount(4);
    await expect(page).toHaveURL(/date=2027-03-09/);

    await grid.locator('[data-day="2027-03-03"]').tap();
    await expect(page.locator("#agenda-title")).toHaveText("Wednesday, March 3");
    await expect(page.locator("#agenda .agenda-row")).toHaveCount(0);
    await expect(page.locator("#agenda .agenda-empty")).toBeVisible();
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
    const row = page.locator("#agenda .agenda-row").first();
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

  test("the logo sits alone on the left and the tools sit in a bottom bar", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}`);
    const width = 390;
    const brand = await page.getByRole("link", { name: "Calls For Papers Tracker" }).boundingBox();
    const search = await page.getByRole("button", { name: "Search", exact: true }).boundingBox();
    expect(brand.x).toBeLessThan(width / 3);
    expect(search.x).toBeGreaterThan(width / 2);
    await expect(page.locator("#menu-toggle")).toHaveCount(0);
    // Today, Month and Year and Filters sit in a bar at the bottom.
    for (const button of [
      page.getByRole("button", { name: "Today", exact: true }),
      page.getByRole("button", { name: "Year", exact: true }),
      filterButton(page),
    ]) {
      await expect(button).toBeVisible();
      const box = await button.boundingBox();
      expect(box.y).toBeGreaterThan(844 - 100);
    }
    expect(await scrollsSideways(page)).toBe(false);
  });

  test("Filters opens a bottom sheet and a chip shows the filter", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}`);
    await filterButton(page).click();
    const dialog = page.getByRole("dialog", { name: "Filters" });
    await expect(dialog).toBeVisible();
    await dialog.evaluate((element) => Promise.all(element.getAnimations().map((animation) => animation.finished)));
    const box = await dialog.boundingBox();
    expect(box.x).toBeLessThanOrEqual(1);
    expect(Math.round(box.y + box.height)).toBeGreaterThanOrEqual(843);
    await dialog.getByRole("combobox", { name: "Type to search topic" }).fill("signal");
    await dialog.getByRole("listbox", { name: "Topic" }).getByRole("option", { name: /Signal processing/ }).click();
    await expect(page).toHaveURL(/topic=signal-processing/);
    await dialog.getByRole("button", { name: "Done" }).click();
    await expect(dialog).toBeHidden();
    await expect(page.getByRole("group", { name: "Active filters" })).toContainText("Signal processing");
    await expect(page.getByRole("button", { name: "Filters, 2 on" })).toBeVisible();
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

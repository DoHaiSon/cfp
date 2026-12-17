/**
 * Shared steps of the tests of Today in the year view, on a wide screen and
 * on an iPhone: the clock is fixed, so today is known, and the month of
 * today is checked to be in sight, under the head and above the bottom bar
 * of a phone.
 */
import { expect } from "@playwright/test";
import { openSite } from "./helpers.js";

/**
 * Fix the clock at noon UTC of a day and open the year view of a day.
 *
 * Parameters
 * ----------
 * page
 *     Playwright page.
 * today
 *     Today as ``YYYY-MM-DD``.
 * shown
 *     A day of the year to open, as ``YYYY-MM-DD``.
 */
export async function openYearAt(page, today, shown) {
  await page.clock.setFixedTime(new Date(`${today}T12:00:00Z`));
  await openSite(page, `date=${shown}&view=year`);
  await expect(page.locator("#range-title")).toHaveText(shown.slice(0, 4));
  await expect(page.locator("#year-view .ym")).toHaveCount(12);
}

/**
 * Where the month of a day is, against the part of the year that can be
 * seen.
 *
 * Parameters
 * ----------
 * page
 *     Playwright page.
 * day
 *     Day as ``YYYY-MM-DD``.
 *
 * Returns
 * -------
 * A promise of ``{ whole, month, room, sliding, scrolled, left }``:
 * whether the month is all in sight, the top and bottom of the month and
 * of the part in sight, whether a page still slides, how far the year is
 * scrolled and how much of it is left below.
 */
export function monthInSight(page, day) {
  return page.evaluate((month) => {
    const grid = document.querySelector("#year-view > .year-grid:not(.cfp-ghost):not(.cfp-side)");
    const title = grid && grid.querySelector(`.ym-title[data-month="${month}"]`);
    if (!title) return { whole: false, sliding: true, scrolled: 0, left: 0 };
    const box = title.closest(".ym").getBoundingClientRect();
    // The year scrolls on its own on a wide screen, with the page on a phone.
    const view = document.getElementById("year-view");
    const main = document.getElementById("main");
    const scroller = view.scrollHeight > view.clientHeight + 1 && getComputedStyle(view).overflowY !== "visible" ? view : main;
    const frame = scroller.getBoundingClientRect();
    let bottom = Math.min(frame.bottom, window.innerHeight);
    // The bar at the bottom of a phone covers what is under it.
    const tools = document.getElementById("cal-tools");
    if (tools && getComputedStyle(tools).position === "fixed") bottom = Math.min(bottom, tools.getBoundingClientRect().top);
    const top = Math.max(frame.top, 0);
    const sliding = grid.getAnimations().some((animation) => animation.playState === "running")
      || Boolean(document.querySelector("#year-view .cfp-ghost"));
    return {
      // Two pixels for rounding: at the end of the page a phone stops the
      // last month right at the bar.
      whole: box.top >= top - 2 && box.bottom <= bottom + 2,
      month: [Math.round(box.top), Math.round(box.bottom)],
      room: [Math.round(top), Math.round(bottom)],
      sliding,
      scrolled: scroller.scrollTop,
      left: scroller === view ? view.scrollHeight - view.clientHeight - view.scrollTop : null,
    };
  }, `${day.slice(0, 7)}-01`);
}

/**
 * Press Today and wait until the year of today shows, has stopped sliding
 * and shows the month of today whole.
 *
 * Parameters
 * ----------
 * page
 *     Playwright page.
 * today
 *     Today as ``YYYY-MM-DD``.
 *
 * Returns
 * -------
 * A promise of the last ``monthInSight`` read.
 */
export async function pressTodayInYear(page, today) {
  await page.locator("#nav-today").click();
  await expect(page.locator("#range-title")).toHaveText(today.slice(0, 4));
  await expect(page.locator(`#year-view td[data-day="${today}"]`)).toHaveAttribute("aria-current", "date");
  let read = null;
  await expect.poll(async () => {
    read = await monthInSight(page, today);
    return read.whole && !read.sliding;
  }, { timeout: 5000 }).toBe(true).catch((error) => {
    // Where the month was, to tell a scroll too short from none.
    throw new Error(`${error.message}\nLast read: ${JSON.stringify(read)}`);
  });
  // A scroll that is still easing has come to rest.
  await page.waitForTimeout(400);
  const last = await monthInSight(page, today);
  expect(last).toMatchObject({ whole: true, sliding: false });
  return last;
}

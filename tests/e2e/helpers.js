/**
 * Shared steps of the end to end tests. The tests run on the sample data in
 * web/fixtures, whose dates are fixed, so they open a month that has events.
 */
import { expect } from "@playwright/test";

/** A day in the busiest month of the sample data. */
export const SAMPLE_MONTH = "2027-03-01";

/** A topic id present in the sample data, and its English name. */
export const SAMPLE_TOPIC = { id: "signal-processing", name: "Signal processing" };

/**
 * Open the site and wait until the data is drawn.
 *
 * Parameters
 * ----------
 * page
 *     Playwright page.
 * hash
 *     URL fragment without the ``#``, or empty.
 *
 * Returns
 * -------
 * A promise that resolves once the calendar title is shown.
 */
export async function openSite(page, hash = "") {
  await page.goto(hash ? `./#${hash}` : "./");
  await waitReady(page);
}

/**
 * Wait until the site has loaded its data.
 *
 * Parameters
 * ----------
 * page
 *     Playwright page.
 *
 * Returns
 * -------
 * A promise that resolves once the title of the calendar holds a year,
 * which is drawn only after the data came, and the loading note is gone.
 */
export async function waitReady(page) {
  await expect(page.locator("#range-title")).toHaveText(/\d{4}/);
  await expect(page.locator("#status")).toHaveText("");
}

/**
 * Events drawn by the month calendar of wide screens that can be seen.
 *
 * Parameters
 * ----------
 * page
 *     Playwright page.
 *
 * Returns
 * -------
 * A locator of the visible events.
 */
export function visibleEvents(page) {
  return page.locator("#calendar .fc-event").filter({ visible: true });
}

/**
 * The button that opens the filter panel.
 *
 * Parameters
 * ----------
 * page
 *     Playwright page.
 *
 * Returns
 * -------
 * A locator of the button, whose name is "Filters" or "Filters, N on".
 */
export function filterButton(page) {
  return page.getByRole("button", { name: /^Filters/ });
}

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
export function scrollsSideways(page) {
  return page.evaluate(() => document.documentElement.scrollWidth > document.documentElement.clientWidth
    || document.body.scrollWidth > document.body.clientWidth);
}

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
 * A promise that resolves once the result count is shown.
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
 * A promise that resolves once the result count holds a number.
 */
export async function waitReady(page) {
  await expect(page.locator("#result-count")).toHaveText(/\d/);
}

/**
 * The number in the result count, such as 47 in "47 conferences".
 *
 * Parameters
 * ----------
 * page
 *     Playwright page.
 *
 * Returns
 * -------
 * A promise of the number.
 */
export async function resultCount(page) {
  const text = await page.locator("#result-count").textContent();
  const match = String(text).match(/\d[\d,.\s]*/);
  return match ? Number(match[0].replace(/[^\d]/g, "")) : Number.NaN;
}

/**
 * Events drawn by the calendar that can be seen on screen.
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

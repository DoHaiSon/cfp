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

/**
 * Put a stand-in for ``window.visualViewport`` in the page before it loads,
 * so a test can play the on-screen keyboard: shrink the viewport and move it
 * down the page, as iOS does. Call before opening the site.
 *
 * Parameters
 * ----------
 * page
 *     Playwright page.
 */
export async function fakeViewport(page) {
  await page.addInitScript(() => {
    const viewport = new EventTarget();
    const state = { offsetTop: 0, height: null };
    Object.defineProperties(viewport, {
      offsetTop: { get: () => state.offsetTop },
      offsetLeft: { get: () => 0 },
      height: { get: () => state.height ?? window.innerHeight },
      width: { get: () => window.innerWidth },
      scale: { get: () => 1 },
      pageTop: { get: () => window.scrollY + state.offsetTop },
      pageLeft: { get: () => window.scrollX },
    });
    Object.defineProperty(window, "visualViewport", { configurable: true, get: () => viewport });
    window.__moveViewport = (next) => {
      const resized = "height" in next && next.height !== state.height;
      const moved = "offsetTop" in next && next.offsetTop !== state.offsetTop;
      Object.assign(state, next);
      if (resized) viewport.dispatchEvent(new Event("resize"));
      if (moved) viewport.dispatchEvent(new Event("scroll"));
    };
    window.__isFakeViewport = () => window.visualViewport === viewport;
  });
}

/**
 * Move the stand-in viewport, as the keyboard or iOS would, and send its
 * resize or scroll event.
 *
 * Parameters
 * ----------
 * page
 *     Playwright page.
 * next
 *     ``height`` and, or ``offsetTop`` in CSS pixels.
 *
 * Returns
 * -------
 * A promise that resolves once the event was sent.
 */
export function moveViewport(page, next) {
  return page.evaluate((value) => window.__moveViewport(value), next);
}

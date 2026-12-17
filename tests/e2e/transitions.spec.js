/**
 * Motion between views and pages, as in the Calendar app of iOS: a month
 * tile zooms into the month and back, the next or previous page slides in,
 * a phone grid follows the finger, and reduced motion only fades.
 *
 * Each motion is slowed down ten times and filmed as a few frames, saved in
 * test-results/transition-frames for the review of the change.
 */
import fs from "node:fs";
import path from "node:path";
import { expect, test } from "@playwright/test";
import { SAMPLE_MONTH, openSite } from "./helpers.js";

const FRAMES = path.join("test-results", "transition-frames");
/** Animations run at a tenth of their speed while filmed. */
const SLOW = 0.1;

/**
 * Slow every animation of the page down.
 *
 * Parameters
 * ----------
 * page
 *     Playwright page.
 */
async function slowDown(page) {
  const client = await page.context().newCDPSession(page);
  await client.send("Animation.enable");
  await client.send("Animation.setPlaybackRate", { playbackRate: SLOW });
}

/**
 * Save a few frames of the motion that just started.
 *
 * Parameters
 * ----------
 * page
 *     Playwright page.
 * name
 *     Name of the motion, used in the file names.
 * count
 *     Number of frames, spread over the slowed motion.
 */
async function film(page, name, count = 6) {
  fs.mkdirSync(FRAMES, { recursive: true });
  for (let frame = 0; frame < count; frame += 1) {
    await page.screenshot({ path: path.join(FRAMES, `${name}-${String(frame).padStart(2, "0")}.png`) });
    await page.waitForTimeout(650);
  }
}

/** Whether any element still carries a view transition name. */
async function namesLeft(page) {
  return page.evaluate(() => [...document.querySelectorAll("*")].some((node) => node.style && node.style.viewTransitionName));
}

/** Number of animations running on the first element that matches. */
async function running(page, selector) {
  return page.evaluate((query) => {
    const element = document.querySelector(query);
    return element ? element.getAnimations().length : -1;
  }, selector);
}

test.describe("wide screen", () => {
  test("a month tile zooms into the month and the month shrinks back into it", async ({ page }, testInfo) => {
    await openSite(page, `date=${SAMPLE_MONTH}&view=year`);
    await slowDown(page);

    await page.getByRole("button", { name: "Open May 2027" }).click();
    await expect(page.locator("html")).toHaveAttribute("data-zoom", "in");
    await film(page, `desktop-zoom-in-${testInfo.project.name}`);
    await expect(page.locator("#range-title")).toHaveText("May 2027");
    await expect(page.locator("#calendar .fc-dayGridMonth-view")).toBeVisible();
    await expect(page.locator("html")).not.toHaveAttribute("data-zoom", { timeout: 10000 });
    expect(await namesLeft(page)).toBe(false);

    await page.getByRole("button", { name: "Year", exact: true }).click();
    await expect(page.locator("html")).toHaveAttribute("data-zoom", "out");
    await film(page, `desktop-zoom-out-${testInfo.project.name}`);
    await expect(page.locator("#range-title")).toHaveText("2027");
    await expect(page.getByRole("region", { name: "Year overview" })).toBeVisible();
    await expect(page.locator("html")).not.toHaveAttribute("data-zoom", { timeout: 10000 });
    expect(await namesLeft(page)).toBe(false);
  });

  test("the next month slides in", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}`);
    await slowDown(page);
    await page.getByRole("button", { name: "Next", exact: true }).click();
    await expect(page.locator("#range-title")).toHaveText("April 2027");
    expect(await running(page, "#calendar .fc-view-harness")).toBeGreaterThan(0);
    await film(page, "desktop-slide-month", 4);
  });

  test("the next and the previous year slide in", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}&view=year`);
    await slowDown(page);
    await page.getByRole("button", { name: "Previous", exact: true }).click();
    await expect(page.locator("#range-title")).toHaveText("2026");
    expect(await running(page, "#year-view .year-grid")).toBeGreaterThan(0);
    await film(page, "desktop-slide-year", 4);
  });

  test("with reduced motion the views only fade and the keys still work", async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await openSite(page, `date=${SAMPLE_MONTH}&view=year`);
    await page.getByRole("button", { name: "Open May 2027" }).click();
    await expect(page.locator("#range-title")).toHaveText("May 2027");
    await expect(page.locator("html")).not.toHaveAttribute("data-zoom");

    await page.getByRole("button", { name: "Year", exact: true }).click();
    const year = page.getByRole("region", { name: "Year overview" });
    await year.locator('[data-day="2027-03-09"]').click();
    await page.keyboard.press("Escape");
    await year.locator('[data-day="2027-03-09"]').focus();
    await page.keyboard.press("ArrowRight");
    await expect(year.locator('[data-day="2027-03-10"]')).toBeFocused();
  });
});

test.describe("phone", () => {
  test.use({ viewport: { width: 390, height: 844 }, hasTouch: true });

  /**
   * Drag the phone grid sideways with a finger.
   *
   * Parameters
   * ----------
   * page
   *     Playwright page.
   * share
   *     Share of the width to drag, negative to the left.
   * lift
   *     Whether the finger lifts at the end.
   */
  async function drag(page, share, lift) {
    await page.evaluate(({ part, up }) => {
      const element = document.getElementById("phone-grid");
      const box = element.getBoundingClientRect();
      const y = box.top + box.height / 2;
      const start = part < 0 ? box.right - 20 : box.left + 20;
      const touch = (x) => new Touch({ identifier: 1, target: element, clientX: x, clientY: y });
      const send = (type, x, list) => element.dispatchEvent(new TouchEvent(type, {
        bubbles: true, touches: list ? [touch(x)] : [], changedTouches: [touch(x)],
      }));
      send("touchstart", start, true);
      for (let step = 1; step <= 6; step += 1) send("touchmove", start + (box.width * part * step) / 6, true);
      if (up) send("touchend", start + box.width * part, false);
    }, { part: share, up: lift });
  }

  test("the grid follows the finger, then the next month slides in", async ({ page }, testInfo) => {
    await openSite(page, `date=${SAMPLE_MONTH}`);
    await drag(page, -0.3, false);
    const moved = await page.evaluate(() => document.querySelector("#phone-grid .mgrid").style.transform);
    expect(moved).toMatch(/translateX\(-\d/);
    await slowDown(page);
    await drag(page, -0.4, true);
    await expect(page.locator("#range-title")).toHaveText("April 2027");
    await expect(page.locator("#phone-grid .cfp-ghost")).toHaveCount(1);
    await film(page, `phone-swipe-month-${testInfo.project.name}`, 5);
    await expect(page.locator("#phone-grid .cfp-ghost")).toHaveCount(0, { timeout: 10000 });
    expect(await page.evaluate(() => document.querySelector("#phone-grid .mgrid").style.transform)).toBe("");
  });

  test("a short slow drag springs back to the same month", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}`);
    await page.evaluate(() => {
      const element = document.getElementById("phone-grid");
      const box = element.getBoundingClientRect();
      const y = box.top + box.height / 2;
      const touch = (x) => new Touch({ identifier: 1, target: element, clientX: x, clientY: y });
      element.dispatchEvent(new TouchEvent("touchstart", { bubbles: true, touches: [touch(200)], changedTouches: [touch(200)] }));
      element.dispatchEvent(new TouchEvent("touchmove", { bubbles: true, touches: [touch(170)], changedTouches: [touch(170)] }));
    });
    await page.waitForTimeout(900);
    await page.evaluate(() => {
      const element = document.getElementById("phone-grid");
      const box = element.getBoundingClientRect();
      const touch = (x) => new Touch({ identifier: 1, target: element, clientX: x, clientY: box.top + box.height / 2 });
      element.dispatchEvent(new TouchEvent("touchend", { bubbles: true, touches: [], changedTouches: [touch(170)] }));
    });
    await expect(page.locator("#range-title")).toHaveText("March 2027");
    await expect(page.locator("#phone-grid .cfp-ghost")).toHaveCount(0);
  });

  test("a slow drag shows the month beside, which springs back with the grid", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}`);
    await drag(page, -0.3, false);
    const sides = page.locator("#phone-grid .cfp-side");
    await expect(sides).toHaveCount(2);
    const next = page.locator('#phone-grid .cfp-side:has([data-day="2027-04-15"])');
    await expect(next).toHaveCount(1);
    const box = await next.boundingBox();
    expect(box.x).toBeLessThan(390);
    expect(box.x).toBeGreaterThan(0);
    await page.evaluate(() => document.getElementById("phone-grid").dispatchEvent(new TouchEvent("touchcancel", { bubbles: true })));
    await expect(sides).toHaveCount(0, { timeout: 10000 });
    await expect(page.locator("#range-title")).toHaveText("March 2027");
  });

  test("a slow drag shows the year beside", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}&view=year`);
    await page.evaluate(() => {
      const element = document.getElementById("year-view");
      const y = 300;
      const touch = (x) => new Touch({ identifier: 1, target: element, clientX: x, clientY: y });
      const send = (type, x) => element.dispatchEvent(new TouchEvent(type, { bubbles: true, touches: [touch(x)], changedTouches: [touch(x)] }));
      send("touchstart", 300);
      for (let step = 1; step <= 6; step += 1) send("touchmove", 300 - step * 20);
    });
    const next = page.locator('#year-view .cfp-side:has([data-month^="2028-"])');
    await expect(next).toHaveCount(1);
    await expect(next.locator(".ym")).toHaveCount(12);
    const box = await next.boundingBox();
    expect(box.x).toBeLessThan(390);
    await expect(page.locator('#year-view .cfp-side:has([data-month^="2026-"])')).toHaveCount(1);
    await page.evaluate(() => document.getElementById("year-view").dispatchEvent(new TouchEvent("touchcancel", { bubbles: true })));
    await expect(page.locator("#year-view .cfp-side")).toHaveCount(0, { timeout: 10000 });
    await expect(page.locator("#range-title")).toHaveText("2027");
  });

  test("the bar at the bottom takes no part in the zoom out to the year", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}`);
    const bar = page.locator("#cal-tools");
    const look = () => page.evaluate(() => {
      const element = document.getElementById("cal-tools");
      const style = getComputedStyle(element);
      const box = element.getBoundingClientRect();
      return {
        box: [Math.round(box.left), Math.round(box.top), Math.round(box.width), Math.round(box.height)],
        blur: style.backdropFilter || style.webkitBackdropFilter,
        opacity: style.opacity,
        visibility: style.visibility,
      };
    });
    const before = await look();
    await slowDown(page);
    await page.locator('#view-switch [data-view="year"]').click();
    await expect(page.locator("html")).toHaveAttribute("data-zoom", "out");
    expect(await look()).toEqual(before);
    await expect(bar).toBeVisible();
    // No motion runs on the bar or on anything around it, and the page is
    // not captured as a whole.
    expect(await page.evaluate(() => {
      const element = document.getElementById("cal-tools");
      return document.getAnimations().filter((animation) => {
        const effect = animation.effect;
        return effect && (effect.pseudoElement || (effect.target && effect.target.contains(element)));
      }).length;
    })).toBe(0);
    await expect(page.locator("html")).not.toHaveAttribute("data-zoom", { timeout: 10000 });
    expect(await look()).toEqual(before);
  });

  test("a month tile zooms into the phone month", async ({ page }, testInfo) => {
    await openSite(page, `date=${SAMPLE_MONTH}&view=year`);
    await slowDown(page);
    await page.getByRole("button", { name: "Open March 2027" }).click();
    await expect(page.locator("html")).toHaveAttribute("data-zoom", "in");
    await film(page, `phone-zoom-in-${testInfo.project.name}`);
    await expect(page.locator("#phone-grid [role=grid]")).toBeVisible();
    await expect(page.locator("#range-title")).toHaveText("March 2027");
  });
});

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

/**
 * Count the months of the year, in the grid and in the pages beside it or
 * leaving, that sit in a row on the screen and how many of them the
 * browser skips drawing.
 */
async function skippedOnScreen(page) {
  return page.evaluate(() => {
    let seen = 0;
    let skipped = 0;
    for (const month of document.querySelectorAll("#year-view .ym")) {
      const box = month.getBoundingClientRect();
      if (box.bottom <= 0 || box.top >= window.innerHeight) continue;
      seen += 1;
      if (getComputedStyle(month).contentVisibility !== "visible") skipped += 1;
    }
    return { seen, skipped };
  });
}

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
    // The months of both years in the rows on the screen are drawn while
    // they move, none skipped.
    const result = await skippedOnScreen(page);
    expect(result.seen).toBeGreaterThan(0);
    expect(result.skipped).toBe(0);
    await page.evaluate(() => document.getElementById("year-view").dispatchEvent(new TouchEvent("touchcancel", { bubbles: true })));
    await expect(page.locator("#year-view .cfp-side")).toHaveCount(0, { timeout: 10000 });
    await expect(page.locator("#range-title")).toHaveText("2027");
  });

  test("two years dragged side by side keep the gap of their columns", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}&view=year`);
    await page.evaluate(() => {
      const element = document.getElementById("year-view");
      const touch = (x) => new Touch({ identifier: 1, target: element, clientX: x, clientY: 300 });
      const send = (type, x) => element.dispatchEvent(new TouchEvent(type, { bubbles: true, touches: [touch(x)], changedTouches: [touch(x)] }));
      send("touchstart", 100);
      for (let step = 1; step <= 6; step += 1) send("touchmove", 100 + step * 25);
    });
    await expect(page.locator('#year-view .cfp-side:has([data-month^="2026-"])')).toHaveCount(1);
    const gaps = await page.evaluate(() => {
      const grid = document.querySelector("#year-view > .year-grid:not(.cfp-side):not(.cfp-ghost)");
      const side = [...document.querySelectorAll("#year-view > .cfp-side")].find((page) => page.querySelector('[data-month^="2026-"]'));
      const left = Math.min(...[...grid.querySelectorAll(".ym")].map((month) => month.getBoundingClientRect().left));
      const right = Math.max(...[...side.querySelectorAll(".ym")].map((month) => month.getBoundingClientRect().right));
      return { between: left - right, column: parseFloat(getComputedStyle(grid).columnGap) };
    });
    expect(gaps.column).toBeGreaterThan(0);
    expect(Math.abs(gaps.between - gaps.column)).toBeLessThanOrEqual(1.5);
    await page.evaluate(() => document.getElementById("year-view").dispatchEvent(new TouchEvent("touchcancel", { bubbles: true })));
    await expect(page.locator("#year-view .cfp-side")).toHaveCount(0, { timeout: 10000 });
  });

  test("the years that slide draw the months on the screen", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}&view=year`);
    await slowDown(page);
    await page.evaluate(() => {
      const element = document.getElementById("year-view");
      const y = 300;
      const touch = (x) => new Touch({ identifier: 1, target: element, clientX: x, clientY: y });
      const send = (type, x) => element.dispatchEvent(new TouchEvent(type, { bubbles: true, touches: type === "touchend" ? [] : [touch(x)], changedTouches: [touch(x)] }));
      send("touchstart", 300);
      for (let step = 1; step <= 6; step += 1) send("touchmove", 300 - step * 30);
      send("touchend", 120);
    });
    await expect(page.locator("#range-title")).toHaveText("2028");
    await expect(page.locator("#year-view > .cfp-ghost")).toHaveCount(1);
    const result = await skippedOnScreen(page);
    expect(result.seen).toBeGreaterThan(0);
    expect(result.skipped).toBe(0);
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

/**
 * Turn the wheel as one quick flick: a few notches in a row with no pause.
 *
 * Parameters
 * ----------
 * page
 *     Playwright page.
 * dy
 *     Move of each notch, positive down.
 * notches
 *     Number of notches.
 * dx
 *     Sideways move of each notch, positive right.
 */
async function flick(page, dy, notches = 8, dx = 0) {
  // Sent in one go from the page, since each wheel of the test driver may
  // wait long enough to count as a gesture of its own.
  await page.evaluate(({ dx, dy, notches }) => {
    const { x, y } = window.cfpPointer;
    const target = document.elementFromPoint(x, y);
    for (let notch = 0; notch < notches; notch += 1) {
      target.dispatchEvent(new WheelEvent("wheel", {
        deltaX: dx, deltaY: dy, deltaMode: 0, clientX: x, clientY: y, bubbles: true, cancelable: true,
      }));
    }
  }, { dx, dy, notches });
}

/** Point the mouse at the middle of an element. */
async function hover(page, selector) {
  const box = await page.locator(selector).boundingBox();
  const point = { x: box.x + box.width / 2, y: box.y + box.height / 2 };
  await page.mouse.move(point.x, point.y);
  await page.evaluate((at) => { window.cfpPointer = at; }, point);
}

/** Turn the real wheel, one notch at a time, where the mouse is. */
async function scroll(page, dy, notches) {
  for (let notch = 0; notch < notches; notch += 1) await page.mouse.wheel(0, dy);
}

test.describe("touch on a tablet", () => {
  test.use({ viewport: { width: 820, height: 1180 }, hasTouch: true });

  test("a swipe turns the month and a slow drag shows the month beside", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}`);
    await expect(page.locator("#calendar")).toBeVisible();
    await expect(page.locator("#range-title")).toHaveText("March 2027");
    const drag = (moves, up) => page.evaluate(([count, lift]) => {
      const element = document.getElementById("calendar");
      const box = element.getBoundingClientRect();
      const y = box.top + box.height / 2;
      const touch = (x) => new Touch({ identifier: 1, target: element, clientX: x, clientY: y });
      const send = (type, x) => element.dispatchEvent(new TouchEvent(type, { bubbles: true, touches: type === "touchend" ? [] : [touch(x)], changedTouches: [touch(x)] }));
      const start = box.right - 40;
      send("touchstart", start);
      for (let step = 1; step <= count; step += 1) send("touchmove", start - step * 50);
      if (lift) send("touchend", start - count * 50);
    }, [moves, up]);
    await drag(3, false);
    await expect(page.locator("#pages > .cfp-side")).toHaveCount(2);
    await page.evaluate(() => document.getElementById("calendar").dispatchEvent(new TouchEvent("touchcancel", { bubbles: true })));
    await expect(page.locator("#pages > .cfp-side")).toHaveCount(0, { timeout: 10000 });
    await expect(page.locator("#range-title")).toHaveText("March 2027");
    await drag(6, true);
    await expect(page.locator("#range-title")).toHaveText("April 2027");
    await expect(page.locator("#pages > .cfp-ghost")).toHaveCount(0, { timeout: 10000 });
  });
});

test.describe("wheel on a wide screen", () => {
  test("one flick of the wheel turns exactly one month, down for the next", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}`);
    const title = page.locator("#range-title");
    await hover(page, "#calendar");
    await flick(page, 120);
    await expect(title).toHaveText("April 2027");
    await page.waitForTimeout(500);
    await expect(title).toHaveText("April 2027");
    expect(await page.locator("#calendar .cfp-ghost").count()).toBe(0);

    await flick(page, -120);
    await expect(title).toHaveText("March 2027");
    await page.waitForTimeout(500);
    await flick(page, 0, 6, 120);
    await expect(title).toHaveText("April 2027");
    await page.waitForTimeout(500);
    await expect(title).toHaveText("April 2027");
  });

  test("the old month slides away beside the new one", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}`);
    await slowDown(page);
    await hover(page, "#calendar");
    await flick(page, 120, 3);
    await expect(page.locator("#range-title")).toHaveText("April 2027");
    expect(await running(page, "#calendar")).toBeGreaterThan(0);
    expect(await running(page, ".pages > .cfp-ghost")).toBeGreaterThan(0);
    await film(page, "desktop-wheel-month", 4);
  });

  test("a short pull shows the next month coming and springs back", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}`);
    await hover(page, "#calendar");
    // Every place the month is pulled to, as it glides after the wheel.
    await page.locator("#calendar").evaluate((node) => {
      window.cfpPulls = [];
      new MutationObserver(() => {
        const match = /translateY\((-?[\d.]+)px\)/.exec(node.style.transform);
        if (match) window.cfpPulls.push(Number(match[1]));
      }).observe(node, { attributes: true, attributeFilter: ["style"] });
    });
    await flick(page, 15, 2);
    // April comes in drawn as a month, as the next month does on a phone.
    await expect(page.locator('.pages > .cfp-side [data-date="2027-04-15"]')).toHaveCount(1);
    await expect(page.locator(".pages > .cfp-side")).toHaveCount(0);
    const pulls = await page.evaluate(() => window.cfpPulls);
    // It glides toward the pull of 30 px over a few frames, no further, and
    // springs back once the wheel is still.
    expect(pulls.length).toBeGreaterThan(1);
    expect(Math.min(...pulls)).toBeGreaterThanOrEqual(-30);
    expect(Math.min(...pulls)).toBeLessThan(-15);
    await expect.poll(() => page.locator("#calendar").evaluate((node) => node.style.transform)).toBe("");
    await page.waitForTimeout(300);
    await expect(page.locator("#range-title")).toHaveText("March 2027");
  });

  test("a pull long enough turns the month once the wheel is still", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}`);
    await hover(page, "#calendar");
    await flick(page, -100, 1);
    await expect(page.locator("#range-title")).toHaveText("February 2027");
    await page.waitForTimeout(500);
    await expect(page.locator("#range-title")).toHaveText("February 2027");
    await expect(page.locator(".pages > .cfp-side")).toHaveCount(0);
  });

  test("a short pull on the year shows the next year coming and springs back", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}&view=year`);
    await hover(page, "#year-view");
    await page.locator("#year-view").evaluate((box) => { box.scrollTop = box.scrollHeight; });
    await flick(page, 20, 2);
    const coming = page.locator(".pages > .cfp-side .year-grid");
    await expect(coming).toHaveCount(1);
    await expect(coming.locator('[data-month^="2028-01"]')).toHaveCount(1);
    await expect(page.locator(".pages > .cfp-side")).toHaveCount(0);
    await page.waitForTimeout(300);
    await expect(page.locator("#range-title")).toHaveText("2027");
  });

  test("one flick of the wheel turns exactly one year", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}&view=year`);
    const title = page.locator("#range-title");
    await hover(page, "#year-view");
    // The year may be taller than the window: the wheel scrolls it first.
    await page.locator("#year-view").evaluate((box) => { box.scrollTop = box.scrollHeight; });
    await flick(page, 120);
    await expect(title).toHaveText("2028");
    await page.waitForTimeout(500);
    await expect(title).toHaveText("2028");
  });

  test("a year taller than the window scrolls before it turns", async ({ page }) => {
    await page.setViewportSize({ width: 1280, height: 520 });
    await openSite(page, `date=${SAMPLE_MONTH}&view=year`);
    const box = page.locator("#year-view");
    expect(await box.evaluate((node) => node.scrollHeight > node.clientHeight + 1)).toBe(true);
    await hover(page, "#year-view");
    await scroll(page, 100, 1);
    await page.waitForTimeout(300);
    await expect(page.locator("#range-title")).toHaveText("2027");
    expect(await box.evaluate((node) => node.scrollTop)).toBeGreaterThan(0);
  });

  test("Ctrl with the wheel is left to the browser", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}`);
    await hover(page, "#calendar");
    const kept = page.evaluate(() => new Promise((resolve) => {
      window.addEventListener("wheel", (event) => resolve(event.defaultPrevented), { once: true });
    }));
    await page.keyboard.down("Control");
    await scroll(page, 120, 3);
    await page.keyboard.up("Control");
    expect(await kept).toBe(false);
    await page.waitForTimeout(300);
    await expect(page.locator("#range-title")).toHaveText("March 2027");
  });

  test("the detail panel and the search results still scroll", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}&edition=icassp-2027`);
    const detail = page.locator("#detail");
    await expect(detail).toBeVisible();
    const scroller = await detail.evaluate((node) => {
      for (const element of [node, ...node.querySelectorAll("*")]) {
        if (element.scrollHeight > element.clientHeight + 1 && /(auto|scroll)/.test(getComputedStyle(element).overflowY)) {
          element.id = element.id || "detail-scroller";
          return `#${element.id}`;
        }
      }
      return null;
    });
    if (scroller) {
      await hover(page, scroller);
      await scroll(page, 100, 3);
      await expect.poll(() => page.locator(scroller).evaluate((node) => node.scrollTop)).toBeGreaterThan(0);
    }
    await expect(page.locator("#range-title")).toHaveText("March 2027");
    await page.keyboard.press("Escape");
    await expect(detail).toBeHidden();

    await page.getByRole("combobox", { name: "Search conferences" }).fill("ic");
    const panel = page.locator("#search-panel");
    await expect(panel).toBeVisible();
    // A short panel, so its list has to scroll.
    await panel.evaluate((node) => { node.style.maxHeight = "80px"; node.style.overflowY = "auto"; });
    await hover(page, "#search-panel");
    await scroll(page, 100, 3);
    await expect.poll(() => panel.evaluate((node) => node.scrollTop)).toBeGreaterThan(0);
    await expect(page.locator("#range-title")).toHaveText("March 2027");
  });

  test("Page Down, Page Up and the arrows turn the page", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}`);
    const title = page.locator("#range-title");
    await page.locator("body").focus();
    await page.keyboard.press("PageDown");
    await expect(title).toHaveText("April 2027");
    await page.keyboard.press("PageUp");
    await expect(title).toHaveText("March 2027");
    await page.evaluate(() => document.activeElement && document.activeElement.blur());
    await page.keyboard.press("ArrowRight");
    await expect(title).toHaveText("April 2027");
    await page.keyboard.press("ArrowLeft");
    await expect(title).toHaveText("March 2027");
  });
});

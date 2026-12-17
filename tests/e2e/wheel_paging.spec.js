/**
 * The wheel of a mouse turns page after page on a wide screen with no click
 * in between, and each new month or year starts at the top of the page.
 *
 * The notches come 300 ms apart, as a hand turns a wheel notch by notch.
 * Chrome sends every wheel event of such a run to the element under the
 * pointer when the run began, until the wheel rests for about half a
 * second or the mouse moves. That element is a day or a month of the page
 * just turned, which the next page replaces, so these tests check that the
 * page still turns once the element the wheel latched on is gone.
 */
import { expect, test } from "@playwright/test";
import { SAMPLE_MONTH, openSite } from "./helpers.js";

/** Pause between two notches, shorter than the end of a wheel run. */
const NOTCH_GAP_MS = 300;

/** Put the real mouse over the middle of an element, once. */
async function pointAt(page, selector) {
  const box = await page.locator(selector).boundingBox();
  await page.mouse.move(box.x + box.width / 2, box.y + Math.min(box.height / 2, 300));
}

/** Where the page and the box of the page shown are scrolled. */
async function scrolled(page) {
  return page.evaluate(() => {
    const box = ["year-view", "calendar"].map((id) => document.getElementById(id)).find((node) => node && !node.hidden);
    return { window: window.scrollY, box: box ? box.scrollTop : 0 };
  });
}

/**
 * Turn the wheel notch by notch, without moving the mouse, until the title
 * reads ``title``.
 *
 * Returns
 * -------
 * The number of notches it took.
 */
async function wheelTo(page, dy, title, most = 40) {
  const heading = page.locator("#range-title");
  for (let notch = 1; notch <= most; notch += 1) {
    await page.mouse.wheel(0, dy);
    await page.waitForTimeout(NOTCH_GAP_MS);
    if ((await heading.textContent()) === title) return notch;
  }
  throw new Error(`the wheel did not reach ${title} in ${most} notches, the title reads ${await heading.textContent()}`);
}

test.describe("wheel paging on a wide screen", () => {
  test("months turn one after another with no click", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}`);
    await pointAt(page, "#calendar");
    const down = ["April 2027", "May 2027", "June 2027", "July 2027", "August 2027", "September 2027", "October 2027"];
    for (const title of down) {
      await wheelTo(page, 100, title);
      expect(await scrolled(page)).toEqual({ window: 0, box: 0 });
    }
    for (const title of ["September 2027", "August 2027", "July 2027"]) {
      await wheelTo(page, -100, title);
      expect(await scrolled(page)).toEqual({ window: 0, box: 0 });
    }
  });

  test("years turn one after another with no click and start at the top", async ({ page }) => {
    // The year is taller than this window, so the wheel scrolls it first.
    await page.setViewportSize({ width: 1280, height: 620 });
    await openSite(page, `date=${SAMPLE_MONTH}&view=year`);
    const box = page.locator("#year-view");
    expect(await box.evaluate((node) => node.scrollHeight > node.clientHeight + 1)).toBe(true);
    await pointAt(page, "#year-view");
    for (const title of ["2028", "2029", "2030", "2031", "2032", "2033"]) {
      await wheelTo(page, 100, title);
      expect(await scrolled(page)).toEqual({ window: 0, box: 0 });
    }
    for (const title of ["2032", "2031"]) {
      await wheelTo(page, -100, title);
      expect(await scrolled(page)).toEqual({ window: 0, box: 0 });
    }
  });

  test("a trackpad turns a month for each swipe, each started during the glide of the last", async ({ page }) => {
    const errors = [];
    page.on("pageerror", (error) => errors.push(error.message));
    await openSite(page, `date=${SAMPLE_MONTH}`);
    await pointAt(page, "#calendar");
    const heading = page.locator("#range-title");
    // What became of the moves, for the message of a failure.
    await page.evaluate(() => {
      window.cfpWheel = { seen: 0, taken: 0, scrolled: 0, gaps: [], handled: [], frames: 0 };
      let last = 0;
      window.addEventListener("wheel", (event) => {
        window.cfpWheel.seen += 1;
        if (event.defaultPrevented) window.cfpWheel.taken += 1;
        if (last) window.cfpWheel.gaps.push(Math.round(event.timeStamp - last));
        window.cfpWheel.handled.push(Math.round(performance.now() - event.timeStamp));
        last = event.timeStamp;
      });
      const count = () => { window.cfpWheel.frames += 1; requestAnimationFrame(count); };
      requestAnimationFrame(count);
      window.addEventListener("scroll", () => { window.cfpWheel.scrolled += 1; }, true);
    });
    // A swipe grows, then glides on and fades after the fingers lift. The
    // next swipe starts before the glide has stopped, with no pause.
    const moves = [4, 12, 30, 45, 40];
    for (let size = 36; size >= 1; size *= 0.88) moves.push(Math.round(size));
    for (const title of ["April 2027", "May 2027", "June 2027", "July 2027", "August 2027", "September 2027"]) {
      for (const move of moves) {
        await page.mouse.wheel(0, move);
        await page.waitForTimeout(16);
      }
      expect(errors).toEqual([]);
      const went = JSON.stringify(await page.evaluate(() => window.cfpWheel));
      await expect(heading, `wheel ${went}`).toHaveText(title);
      expect(await scrolled(page)).toEqual({ window: 0, box: 0 });
    }
  });

  test("the next month comes in drawn like the month and slides in, as on a phone", async ({ page }) => {
    await openSite(page, `date=${SAMPLE_MONTH}`);
    await pointAt(page, "#calendar");
    // Every page that comes in beside the month, as the wheel pulls it.
    await page.evaluate(() => {
      window.cfpSides = [];
      new MutationObserver((records) => {
        for (const record of records) {
          for (const node of record.addedNodes) {
            if (node.nodeType !== 1 || !node.classList.contains("cfp-side")) continue;
            window.cfpSides.push({
              hidden: node.getAttribute("aria-hidden"),
              april: node.querySelectorAll('[data-date="2027-04-15"]').length,
              events: node.querySelectorAll(".fc-event").length,
            });
          }
        }
      }).observe(document.getElementById("pages"), { childList: true });
    });
    // One notch pulls the month up and April in after it, with its days.
    await page.mouse.wheel(0, 100);
    // The wheel rests past the turn point: April slides in from where the
    // pull left it while a copy of March slides away.
    await expect(page.locator("#range-title")).toHaveText("April 2027");
    const slide = await page.evaluate(() => {
      const box = document.getElementById("calendar");
      const ghost = document.querySelector(".pages > .cfp-ghost");
      const animation = box.getAnimations()[0];
      return {
        running: box.getAnimations().length,
        ghost: Boolean(ghost && ghost.getAnimations().length),
        duration: animation ? animation.effect.getTiming().duration : 0,
      };
    });
    expect(slide.running).toBeGreaterThan(0);
    expect(slide.ghost).toBe(true);
    expect(slide.duration).toBeGreaterThanOrEqual(380);
    expect(slide.duration).toBeLessThanOrEqual(570);
    const sides = await page.evaluate(() => window.cfpSides);
    expect(sides).toHaveLength(1);
    expect(sides[0].hidden).toBe("true");
    expect(sides[0].april).toBe(1);
    await expect(page.locator(".pages > .cfp-ghost")).toHaveCount(0);
    await expect(page.locator(".pages > .cfp-side")).toHaveCount(0);
    await expect.poll(() => page.locator("#calendar").evaluate((node) => node.getAnimations().length)).toBe(0);
  });
});

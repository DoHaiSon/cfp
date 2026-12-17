/**
 * The end of a year or a month swipe on an iPhone sized screen, in WebKit.
 * The page eases out over its last 30 % and then stops, and nothing on the
 * screen may change in that time: no grid or day list drawn anew, no month
 * the browser skips drawing. Work that waits for the motion, such as
 * loading the pages beside and drawing the data that comes, runs after it
 * and leaves the page as it is when nothing in it changed. The frames of the finish are
 * printed and attached, as frame times on a shared runner vary too much to
 * test against a limit.
 */
import { expect, test } from "@playwright/test";
import { openSite } from "./helpers.js";
import { installFinishProbe, readFinish, swipeNext } from "./slide_finish.js";

test("a year swipe ends with nothing drawn anew", async ({ page }, testInfo) => {
  await installFinishProbe(page);
  // From 2025 to 2026 and 2027: each swipe starts loading the year after
  // the one that comes in, so its data lands near the end of the slide.
  await openSite(page, "date=2025-06-01&view=year");
  await expect(page.locator("#range-title")).toHaveText("2025");
  await page.waitForTimeout(800);
  const numbers = {};
  for (const year of ["2026", "2027"]) {
    await swipeNext(page, "year-view");
    await expect(page.locator("#range-title")).toHaveText(year);
    await page.waitForTimeout(1200);
    const finish = await readFinish(page);
    numbers[year] = finish;
    expect(finish, "the slide ran").not.toBeNull();
    expect(finish.changed, "the grid stays as it is over the finish").toEqual([]);
    expect(finish.offScreen, "every month on the screen stays drawn").toBe(0);
    // Held where it ends while it comes to rest, then let go once idle.
    expect(await page.locator("#year-view > .year-grid").evaluate((grid) => grid.getAnimations().length)).toBe(0);
    // On a touch screen the grid stays on a layer of its own at rest too.
    expect(await page.locator("#year-view > .year-grid").evaluate((grid) => getComputedStyle(grid).willChange)).toBe("transform");
  }
  await expect(page.locator("#year-view .cfp-ghost, #year-view .cfp-side")).toHaveCount(0);
  console.log(`slide-finish ${testInfo.project.name} ${JSON.stringify(numbers)}`);
  await testInfo.attach("slide-finish", { body: JSON.stringify(numbers, null, 2), contentType: "application/json" });
});

test("a month swipe into another year ends with nothing drawn anew", async ({ page }, testInfo) => {
  await installFinishProbe(page);
  // December 2026 to January 2027: the swipe that crosses the year starts
  // loading 2027 once the slide ends, and its data lands while the month
  // settles. It holds the same marks for January, so nothing may change.
  await openSite(page, "date=2026-12-10");
  await expect(page.locator("#range-title")).toHaveText("December 2026");
  await page.waitForTimeout(800);
  const numbers = {};
  for (const month of ["January 2027", "February 2027"]) {
    await swipeNext(page, "phone-grid");
    await expect(page.locator("#range-title")).toHaveText(month);
    await page.waitForTimeout(1200);
    const finish = await readFinish(page);
    numbers[month] = finish;
    expect(finish, "the slide ran").not.toBeNull();
    expect(finish.changed, "the month and its day list stay as they are over the finish").toEqual([]);
  }
  await expect(page.locator("#phone-grid .cfp-ghost")).toHaveCount(0);
  console.log(`month-finish ${testInfo.project.name} ${JSON.stringify(numbers)}`);
  await testInfo.attach("month-finish", { body: JSON.stringify(numbers, null, 2), contentType: "application/json" });
});

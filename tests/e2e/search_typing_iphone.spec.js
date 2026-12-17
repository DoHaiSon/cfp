/**
 * The search sheet on an iPhone while typing, in WebKit.
 *
 * With the keyboard up, iOS shrinks the visual viewport (the part of the
 * page that can be seen) and may move it down the page, for instance to show
 * the caret after a keystroke. A test browser has no keyboard, so these
 * tests put a stand-in for ``window.visualViewport`` in the page before it
 * loads and move it as iOS does. A point is seen at its top minus the
 * viewport's ``offsetTop``. After every keystroke the field has to stay at
 * the top of what can be seen and the first result has to start right under
 * the field: on the live site the results sometimes slid over the field and
 * sometimes sat a gap below it.
 */
import { expect, test } from "@playwright/test";
import { SAMPLE_MONTH, openSite } from "./helpers.js";

/** Most a result may sit below the field: the 8 px margin of the list. */
const GAP = 8;

/** Put a visual viewport that the test can move in the page. */
async function fakeViewport(page) {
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

/** Move the stand-in viewport, as the keyboard or iOS would. */
function moveViewport(page, next) {
  return page.evaluate((value) => window.__moveViewport(value), next);
}

/**
 * Where the field and the first result are seen, once the results for the
 * text in the field are drawn.
 */
async function measure(page, query) {
  await page.waitForFunction((text) => {
    const panel = document.getElementById("search-panel");
    return !panel.hidden && panel.dataset.query === text;
  }, query);
  // One frame for the layout after the results were drawn.
  await page.evaluate(() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done))));
  return page.evaluate(() => {
    const seenFrom = window.visualViewport.offsetTop;
    const field = document.getElementById("search-input").getBoundingClientRect();
    const first = document.querySelector("#search-panel .sr-empty, #search-panel .sr-group-title, #search-panel .sr-row");
    const top = first.getBoundingClientRect().top;
    return {
      fieldTop: field.top - seenFrom,
      fieldBottom: field.bottom - seenFrom,
      firstTop: top - seenFrom,
      seenHeight: window.visualViewport.height,
    };
  });
}

/** The field is at the top of what can be seen, the results right under. */
function expectPinned(at, fieldTop, label) {
  expect(at.fieldTop, `${label}: field moved`).toBeCloseTo(fieldTop, 0);
  expect(at.fieldTop, `${label}: field above the screen`).toBeGreaterThanOrEqual(0);
  expect(at.firstTop - at.fieldBottom, `${label}: result over the field`).toBeGreaterThanOrEqual(-0.5);
  expect(at.firstTop - at.fieldBottom, `${label}: gap under the field`).toBeLessThanOrEqual(GAP + 0.5);
  expect(at.firstTop, `${label}: result below the screen`).toBeLessThan(at.seenHeight);
}

async function openSheet(page) {
  await fakeViewport(page);
  await openSite(page, `date=${SAMPLE_MONTH}`);
  expect(await page.evaluate(() => window.__isFakeViewport())).toBe(true);
  await page.locator("#search-toggle").click();
  const field = page.getByRole("combobox", { name: "Search conferences" });
  await expect(field).toBeFocused();
  return field;
}

test("results stay under the field after every keystroke while the keyboard moves the screen", async ({ page }) => {
  await openSheet(page);
  const fullHeight = await page.evaluate(() => window.innerHeight);
  // The keyboard comes up and leaves the top part of the screen.
  await moveViewport(page, { height: fullHeight - 336 });
  const start = await measure(page, "");
  expectPinned(start, start.fieldTop, "keyboard up");

  // What iOS does between keystrokes: show the caret by moving the screen
  // down the page, change the bar above the keys, move back.
  const moves = {
    1: { offsetTop: 140 },
    3: { height: fullHeight - 382 },
    4: { offsetTop: 0 },
    5: { offsetTop: 220 },
    6: { height: fullHeight - 336, offsetTop: 60 },
  };
  const text = "icassp";
  for (let at = 0; at < text.length; at += 1) {
    await page.keyboard.type(text[at]);
    const query = text.slice(0, at + 1);
    expectPinned(await measure(page, query), start.fieldTop, `typed "${query}"`);
    if (moves[at + 1]) {
      await moveViewport(page, moves[at + 1]);
      expectPinned(await measure(page, query), start.fieldTop, `"${query}", screen moved`);
    }
  }
  // Deleting letters brings the results back under the field.
  for (let length = text.length - 2; length >= 1; length -= 2) {
    await page.keyboard.press("Backspace");
    await page.keyboard.press("Backspace");
    const query = text.slice(0, length);
    expectPinned(await measure(page, query), start.fieldTop, `deleted to "${query}"`);
  }

  // Text that matches nothing: the note says so right under the field.
  await page.getByRole("combobox", { name: "Search conferences" }).fill("");
  const nothing = "zzqxv";
  for (let at = 0; at < nothing.length; at += 1) {
    await page.keyboard.type(nothing[at]);
    const query = nothing.slice(0, at + 1);
    expectPinned(await measure(page, query), start.fieldTop, `typed "${query}"`);
  }
  await expect(page.locator("#search-panel .sr-empty")).toBeVisible();
});

test("new results start under the field when the last list was scrolled", async ({ page }) => {
  await openSheet(page);
  const fullHeight = await page.evaluate(() => window.innerHeight);
  await moveViewport(page, { height: 300 });
  const start = await measure(page, "");
  expect(fullHeight).toBeGreaterThan(300);
  // Scroll the list of next deadlines, as before typing.
  const scrolled = await page.evaluate(() => {
    const panel = document.getElementById("search-panel");
    panel.scrollTop = 200;
    return panel.scrollTop;
  });
  expect(scrolled).toBeGreaterThan(0);
  for (const letter of "ic") {
    await page.keyboard.type(letter);
  }
  expectPinned(await measure(page, "ic"), start.fieldTop, "typed after scrolling");
});

test("the sheet follows the screen when iOS moves it before typing", async ({ page }) => {
  await openSheet(page);
  const fullHeight = await page.evaluate(() => window.innerHeight);
  await moveViewport(page, { height: fullHeight - 336, offsetTop: 180 });
  const start = await measure(page, "");
  expect(start.fieldTop).toBeGreaterThanOrEqual(0);
  expect(start.fieldTop).toBeLessThan(20);
  await page.keyboard.type("ic");
  expectPinned(await measure(page, "ic"), start.fieldTop, "typed with the screen moved");
  // Cancel closes the sheet and drops the place it took.
  await page.getByRole("button", { name: "Cancel" }).click();
  const left = await page.evaluate(() => document.getElementById("search-box").style.getPropertyValue("--sheet-top"));
  expect(left).toBe("");
});

/**
 * Frame times of the view transitions on an iPhone sized screen.
 *
 * Runs only with ``PERF=1``, on the build with the real data, so the month
 * and year chunks have their real size. Chromium runs with the CPU slowed
 * four times, as a phone, and WebKit runs as it is. Each motion is measured
 * from the tap or the swipe to 1.2 s later:
 *
 * - ``frames``: frames drawn.
 * - ``dropped``: frames missed, counted from the gaps between frames.
 * - ``worst``: longest gap between two frames in ms.
 * - ``moving``: frames missed while a motion runs (``html.cfp-moving``),
 *   leaving out the work done once the motion has ended.
 * - ``longTasks``, ``longMs``: tasks over 50 ms and their time (Chromium).
 * - ``top``: functions that took the most time, for some motions
 *   (Chromium).
 *
 * The numbers are printed and saved in test-results/transition-perf.
 */
import fs from "node:fs";
import path from "node:path";
import { test } from "@playwright/test";
import { waitReady } from "./helpers.js";

const OUT = path.join("test-results", "transition-perf");
/** Frame time of a 60 Hz screen. */
const FRAME_MS = 1000 / 60;
/** How long after the tap or the swipe a motion is measured. */
const WINDOW_MS = 1200;

test.skip(!process.env.PERF, "Frame times are measured only with PERF=1.");
test.describe.configure({ mode: "serial" });
test.use({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true });

/** Record the frames and the long tasks from now on. */
async function startRecording(page) {
  await page.evaluate(() => {
    // The start and the end of the window count as frames, so a page that
    // draws nothing for a while shows the gap.
    const record = { stamps: [performance.now()], moving: [false], long: [], on: true };
    window.__perf = record;
    const tick = (time) => {
      if (!record.on) return;
      record.stamps.push(time);
      record.moving.push(document.documentElement.classList.contains("cfp-moving"));
      requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
    if (window.PerformanceObserver && PerformanceObserver.supportedEntryTypes.includes("longtask")) {
      record.observer = new PerformanceObserver((list) => {
        for (const entry of list.getEntries()) record.long.push(entry.duration);
      });
      record.observer.observe({ type: "longtask" });
    }
  });
}

/** Stop recording and sum up the frames. */
async function stopRecording(page) {
  const { stamps, moving, long, hasLong } = await page.evaluate(() => {
    const record = window.__perf;
    record.on = false;
    record.stamps.push(performance.now());
    record.moving.push(document.documentElement.classList.contains("cfp-moving"));
    if (record.observer) record.observer.disconnect();
    return { stamps: record.stamps, moving: record.moving, long: record.long, hasLong: Boolean(record.observer) };
  });
  let dropped = 0;
  let duringMotion = 0;
  let worst = 0;
  for (let index = 1; index < stamps.length; index += 1) {
    const gap = stamps[index] - stamps[index - 1];
    const missed = Math.max(0, Math.round(gap / FRAME_MS) - 1);
    worst = Math.max(worst, gap);
    dropped += missed;
    if (moving[index] || moving[index - 1]) duringMotion += missed;
  }
  return {
    frames: stamps.length - 2,
    dropped,
    moving: duringMotion,
    worst: Math.round(worst),
    longTasks: hasLong ? long.length : null,
    longMs: hasLong ? Math.round(long.reduce((sum, value) => sum + value, 0)) : null,
  };
}

/**
 * Measure one motion.
 *
 * Parameters
 * ----------
 * page
 *     Playwright page.
 * act
 *     Async function that starts the motion.
 * profiler
 *     Profiler from ``profilerOf``, to list the heavy functions, or null.
 */
async function measure(page, act, profiler = null) {
  await page.waitForTimeout(400);
  if (profiler) await profiler.start();
  await startRecording(page);
  await act();
  await page.waitForTimeout(WINDOW_MS);
  const numbers = await stopRecording(page);
  if (profiler) numbers.top = await profiler.stop();
  // Let late data land before the next motion.
  await page.waitForTimeout(600);
  return numbers;
}

/**
 * CPU profiler of Chromium that sums the time spent in each function,
 * named by its place in the bundle, so the heavy work of a motion shows.
 *
 * Parameters
 * ----------
 * client
 *     CDP session of the page.
 */
function profilerOf(client) {
  return {
    async start() {
      await client.send("Profiler.enable");
      await client.send("Profiler.setSamplingInterval", { interval: 200 });
      await client.send("Profiler.start");
    },
    async stop() {
      const { profile } = await client.send("Profiler.stop");
      const step = (profile.endTime - profile.startTime) / Math.max(1, profile.samples.length) / 1000;
      const sums = new Map();
      for (const node of profile.nodes) {
        const frame = node.callFrame;
        const file = frame.url ? frame.url.split("/").pop().split("?")[0] : "";
        const label = `${frame.functionName || "(anon)"} ${file}:${frame.lineNumber + 1}:${frame.columnNumber + 1}`;
        sums.set(label, (sums.get(label) || 0) + (node.hitCount || 0) * step);
      }
      return [...sums].filter(([label]) => !label.startsWith("(idle)") && !label.startsWith("(root)"))
        .sort((a, b) => b[1] - a[1]).slice(0, 12).map(([label, ms]) => `${Math.round(ms)}ms ${label}`);
    },
  };
}

/**
 * Swipe a part of the page to the next page with a finger. The touch
 * events are plain events with the touch lists set on them, as WebKit has
 * no ``Touch`` constructor.
 *
 * Parameters
 * ----------
 * page
 *     Playwright page.
 * id
 *     Id of the element that takes the touches.
 */
async function swipeNext(page, id) {
  await page.evaluate((target) => {
    const element = document.getElementById(target);
    const box = element.getBoundingClientRect();
    const y = box.top + Math.min(box.height / 2, 200);
    const send = (type, x, down) => {
      const point = { identifier: 1, target: element, clientX: x, clientY: y };
      const event = new Event(type, { bubbles: true, cancelable: true });
      Object.defineProperty(event, "touches", { value: down ? [point] : [] });
      Object.defineProperty(event, "changedTouches", { value: [point] });
      element.dispatchEvent(event);
    };
    const start = box.right - 20;
    send("touchstart", start, true);
    for (let step = 1; step <= 6; step += 1) send("touchmove", start - (box.width * 0.5 * step) / 6, true);
    send("touchend", start - box.width * 0.5, false);
  }, id);
}

/**
 * Run the motions and save their numbers.
 *
 * Parameters
 * ----------
 * page
 *     Playwright page, not opened yet.
 * name
 *     Name of the run, for the file and the log.
 * profiler
 *     Profiler from ``profilerOf``, or null.
 * zoomsOnly
 *     Whether to measure only the zooms between the month and the year.
 */
async function run(page, name, profiler, zoomsOnly = false) {
  await page.goto("./");
  await waitReady(page);

  const results = {};
  const swipes = zoomsOnly ? 0 : 4;
  for (let turn = 1; turn <= swipes; turn += 1) {
    results[`swipe month ${turn}`] = await measure(page, () => swipeNext(page, "phone-grid"), turn === 2 ? profiler : null);
  }
  const zooms = zoomsOnly ? 2 : 1;
  for (let turn = 1; turn <= zooms; turn += 1) {
    const suffix = zoomsOnly ? ` ${turn}` : "";
    results[`month to year${suffix}`] = await measure(page, () => page.locator('#view-switch [data-view="year"]').click(), profiler);
    if (!zoomsOnly) {
      for (let swipe = 1; swipe <= 2; swipe += 1) {
        results[`swipe year ${swipe}`] = await measure(page, () => swipeNext(page, "year-view"), swipe === 1 ? profiler : null);
      }
    }
    results[`year to month${suffix}`] = await measure(page, () => page.locator("#year-view .ym button[data-month]").nth(5).click(), profiler);
  }

  results.total = Object.values(results).reduce((sum, item) => ({
    dropped: sum.dropped + item.dropped,
    moving: sum.moving + item.moving,
    longMs: item.longMs === null ? null : (sum.longMs || 0) + item.longMs,
  }), { dropped: 0, moving: 0, longMs: 0 });

  fs.mkdirSync(OUT, { recursive: true });
  fs.writeFileSync(path.join(OUT, `${name}.json`), JSON.stringify(results, null, 2));
  console.log(`transition-perf ${name} ${JSON.stringify(results)}`);
}

test("frame times of the phone transitions", async ({ page, browserName }, testInfo) => {
  test.setTimeout(120000);
  let profiler = null;
  if (browserName === "chromium") {
    const client = await page.context().newCDPSession(page);
    await client.send("Emulation.setCPUThrottlingRate", { rate: 4 });
    profiler = profilerOf(client);
  }
  await run(page, testInfo.project.name, profiler);
});

test("frame times of the zooms without view transitions", async ({ page, browserName }, testInfo) => {
  test.setTimeout(120000);
  if (browserName === "chromium") {
    const client = await page.context().newCDPSession(page);
    await client.send("Emulation.setCPUThrottlingRate", { rate: 4 });
  }
  // Without the API the zoom falls back to its own animation.
  await page.addInitScript(() => {
    delete Document.prototype.startViewTransition;
  });
  await run(page, `${testInfo.project.name}-no-view-transitions`, null, true);
});

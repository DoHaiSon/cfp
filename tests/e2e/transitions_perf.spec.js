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
 * - ``finish``: for the swipes, the frames of the last 30 % of the slide
 *   (``tail``) and of the 300 ms after it (``settle``), and the changes to
 *   the grid shown in that time (``changes``), from slide_finish.js.
 *
 * The numbers are printed and saved in test-results/transition-perf.
 */
import fs from "node:fs";
import path from "node:path";
import { test } from "@playwright/test";
import { waitReady } from "./helpers.js";
import { installFinishProbe, readFinish, swipeNext } from "./slide_finish.js";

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
 */
async function run(page, name, profiler) {
  await installFinishProbe(page);
  await page.goto("./");
  await waitReady(page);

  const results = {};
  for (let turn = 1; turn <= 4; turn += 1) {
    results[`swipe month ${turn}`] = await measure(page, () => swipeNext(page, "phone-grid"), turn === 2 ? profiler : null);
    results[`swipe month ${turn}`].finish = await readFinish(page);
  }
  results["month to year"] = await measure(page, () => page.locator('#view-switch [data-view="year"]').click(), profiler);
  for (let swipe = 1; swipe <= 2; swipe += 1) {
    results[`swipe year ${swipe}`] = await measure(page, () => swipeNext(page, "year-view"), swipe === 1 ? profiler : null);
    results[`swipe year ${swipe}`].finish = await readFinish(page);
  }
  // Back past the year shown first, so a year beside one that comes in is
  // loaded while it slides.
  for (let swipe = 1; swipe <= 3; swipe += 1) {
    results[`swipe year back ${swipe}`] = await measure(page, () => swipeNext(page, "year-view", "prev"));
    results[`swipe year back ${swipe}`].finish = await readFinish(page);
  }
  results["year to month"] = await measure(page, () => page.locator("#year-view .ym button[data-month]").nth(5).click(), profiler);

  const finishes = Object.values(results).map((item) => item.finish).filter(Boolean);
  results.finish = finishes.reduce((sum, item) => ({
    tailDropped: sum.tailDropped + item.tail.dropped,
    settleDropped: sum.settleDropped + item.settle.dropped,
    changes: sum.changes + item.changes,
    hiddenChanges: sum.hiddenChanges + item.hiddenChanges,
  }), { tailDropped: 0, settleDropped: 0, changes: 0, hiddenChanges: 0 });
  results.total = Object.values(results).filter((item) => "dropped" in item).reduce((sum, item) => ({
    dropped: sum.dropped + item.dropped,
    moving: sum.moving + item.moving,
    longMs: item.longMs === null ? null : (sum.longMs || 0) + item.longMs,
  }), { dropped: 0, moving: 0, longMs: 0 });

  fs.mkdirSync(OUT, { recursive: true });
  fs.writeFileSync(path.join(OUT, `${name}.json`), JSON.stringify(results, null, 2));
  console.log(`transition-perf ${name} ${JSON.stringify(results)}`);
}

// A WebKit that has just started draws no frame for about a second around
// the first swipe of whichever test runs first, even after a blank page
// with an animation, and no callback of the page runs longer than 30 ms in
// that time. It is the engine starting, not the page, so that swipe is
// kept apart and the other numbers are taken on a warm browser.
test("first swipe on a browser that has just started", async ({ page }, testInfo) => {
  test.setTimeout(60000);
  await page.goto("./");
  await waitReady(page);
  const results = { "cold swipe month": await measure(page, () => swipeNext(page, "phone-grid")) };
  fs.mkdirSync(OUT, { recursive: true });
  fs.writeFileSync(path.join(OUT, `${testInfo.project.name}-cold.json`), JSON.stringify(results, null, 2));
  console.log(`transition-perf ${testInfo.project.name}-cold ${JSON.stringify(results)}`);
});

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


/**
 * Sum the finishes of some swipes.
 *
 * Parameters
 * ----------
 * finishes
 *     Results of ``readFinish``.
 *
 * Returns
 * -------
 * ``{ tailDropped, settleDropped, worst, gaps, later }``, with the gaps of
 * every swipe over its finish and after it.
 */
function sumFinishes(finishes) {
  return finishes.filter(Boolean).reduce((sum, item) => ({
    tailDropped: sum.tailDropped + item.tail.dropped,
    settleDropped: sum.settleDropped + item.settle.dropped,
    worst: Math.max(sum.worst, item.tail.worst, item.settle.worst),
    gaps: [...sum.gaps, item.gaps.join(" ") || "-"],
    later: [...sum.later, item.later.join(" ") || "-"],
  }), { tailDropped: 0, settleDropped: 0, worst: 0, gaps: [], later: [] });
}

// The end of year swipes, back and forth, first while the years beside
// still load, then with every year loaded, so nothing is fetched or
// decoded: what is left is the page itself coming to rest.
test("the end of year swipes back and forth", async ({ page, browserName }, testInfo) => {
  test.setTimeout(360000);
  if (browserName === "chromium") {
    const client = await page.context().newCDPSession(page);
    await client.send("Emulation.setCPUThrottlingRate", { rate: 4 });
  }
  // Where the time goes at the end: timer and frame callbacks over 8 ms,
  // and gaps in a loop of short timers, which runs whenever the page's
  // own thread is free, so a gap in the frames with none in the loop is
  // spent drawing, not running the page.
  await page.addInitScript(() => {
    const busy = { calls: [], pings: [] };
    window.__busy = busy;
    const wrap = (name, original) => function wrapped(callback, ...rest) {
      if (typeof callback !== "function") return original.call(this, callback, ...rest);
      const label = `${name} ${String(callback.name || callback).replace(/\s+/g, " ").slice(0, 60)}`;
      return original.call(this, function timed(...args) {
        const start = performance.now();
        try {
          return callback.apply(this, args);
        } finally {
          const ms = performance.now() - start;
          if (ms > 8) busy.calls.push({ at: start, ms: Math.round(ms), label });
        }
      }, ...rest);
    };
    window.setTimeout = wrap("timeout", window.setTimeout);
    window.requestAnimationFrame = wrap("frame", window.requestAnimationFrame);
    let last = performance.now();
    const ping = () => {
      const now = performance.now();
      if (now - last > 25) busy.pings.push({ at: last, ms: Math.round(now - last) });
      last = now;
      busy.pingTimer(ping, 0);
    };
    busy.pingTimer = window.setTimeout.bind(window);
    ping();
  });
  // Ways to try one at a time: keep the copy of the old year until idle,
  // keep the new year on a layer of its own, and leave the class on the
  // page as it is while it moves.
  await page.addInitScript(() => {
    const ways = { keep: false, layer: false, still: false };
    window.__ways = ways;
    const remove = Element.prototype.remove;
    Element.prototype.remove = function kept() {
      if (ways.keep && this.classList && this.classList.contains("cfp-ghost")) {
        setTimeout(() => remove.call(this), 900);
        return;
      }
      remove.call(this);
    };
    const toggle = DOMTokenList.prototype.toggle;
    DOMTokenList.prototype.toggle = function still(name, ...rest) {
      if (ways.still && name === "cfp-moving") return false;
      return toggle.call(this, name, ...rest);
    };
  });
  await installFinishProbe(page);
  await page.goto("./#date=2026-06-01&view=year");
  await waitReady(page);
  await page.waitForTimeout(1500);
  await page.addStyleTag({ content: "html.cfp-layer #year-view > .year-grid { will-change: transform; }" });
  const results = {};
  const swipes = async (label, count, ways = {}) => {
    await page.evaluate((set) => {
      Object.assign(window.__ways, { keep: false, layer: false, still: false }, set);
      document.documentElement.classList.toggle("cfp-layer", window.__ways.layer);
    }, ways);
    await page.waitForTimeout(300);
    const finishes = [];
    for (let turn = 0; turn < count; turn += 1) {
      await swipeNext(page, "year-view", turn % 2 ? "prev" : "next");
      await page.waitForTimeout(1500);
      const finish = await readFinish(page);
      finishes.push(finish);
      // The busy spells of the page's thread around the end of the slide.
      const spells = await page.evaluate(() => {
        const probe = window.__finish;
        const slide = probe.slides[probe.slides.length - 1];
        const busy = window.__busy;
        const from = slide.start + slide.duration * 0.7;
        const to = slide.start + slide.duration + 300;
        const near = (item) => item.at + item.ms >= from && item.at <= to;
        const at = (item) => `${Math.round(item.at - slide.start)}ms+${item.ms}`;
        const result = {
          calls: busy.calls.filter(near).map((item) => `${at(item)} ${item.label}`),
          pings: busy.pings.filter(near).map(at),
        };
        busy.calls.length = 0;
        busy.pings.length = 0;
        return result;
      });
      if (finish) finish.spells = spells;
    }
    results[label] = sumFinishes(finishes);
    results[label].spells = finishes.map((finish) => finish && finish.spells);
  };
  await swipes("loading", 4);
  await page.waitForTimeout(2000);
  await swipes("loaded", 8);
  // A check of the browser itself: a bare box that slides as a year does,
  // with nothing else on the page changing. A gap at its end is the
  // browser's, not the calendar's.
  results.bare = await page.evaluate(async () => {
    const gaps = [];
    for (let turn = 0; turn < 8; turn += 1) {
      const box = document.createElement("div");
      box.style.cssText = "position:fixed;left:0;top:0;width:300px;height:300px;background:#888;z-index:99";
      document.body.append(box);
      await new Promise((resolve) => setTimeout(resolve, 300));
      const stamps = [];
      let start = 0;
      const animation = box.animate(
        [{ transform: "translateX(300px)" }, { transform: "translateX(0)" }],
        { duration: 380, easing: "cubic-bezier(0.32,0.72,0,1)" },
      );
      await animation.ready;
      start = animation.startTime;
      await new Promise((resolve) => {
        const tick = (now) => {
          stamps.push(now);
          if (now < start + 700) requestAnimationFrame(tick);
          else resolve();
        };
        requestAnimationFrame(tick);
      });
      box.remove();
      const found = [];
      for (let index = 1; index < stamps.length; index += 1) {
        const ms = stamps[index] - stamps[index - 1];
        if (stamps[index] > start + 266 && ms > 42) found.push(`${Math.round(stamps[index - 1] - start)}ms+${Math.round(ms)}`);
      }
      gaps.push(found.join(" ") || "-");
      await new Promise((resolve) => setTimeout(resolve, 600));
    }
    return { settleDropped: 0, worst: 0, gaps };
  });
  for (const round of [1, 2]) {
    await swipes(`base ${round}`, 8);
    await swipes(`copy kept ${round}`, 8, { keep: true });
    await swipes(`own layer ${round}`, 8, { layer: true });
    await swipes(`class still ${round}`, 8, { still: true });
    await swipes(`all ${round}`, 8, { keep: true, layer: true, still: true });
  }
  fs.mkdirSync(OUT, { recursive: true });
  fs.writeFileSync(path.join(OUT, `${testInfo.project.name}-back-and-forth.json`), JSON.stringify(results, null, 2));
  console.log(`year-back-and-forth ${testInfo.project.name} ${JSON.stringify(results)}`);
});

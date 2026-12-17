/**
 * Watch the end of a page slide: the frames drawn over its last 30 % and
 * just after it, and any change to the grid shown, or to the day list
 * under the month, in that time.
 *
 * The slide of a year or a month eases out, so in its last 30 % the grid
 * moves only a few pixels. A frame missed there, or the grid drawn anew
 * once it stops, shows as a hitch right before the page settles. The probe
 * is installed before the page loads, keeps the slide animations the page
 * starts and logs the frames and the changes to the grid. The numbers are
 * read once the slide has ended.
 */

/** Share of the slide, from its end, measured as its finish. */
export const TAIL = 0.3;
/** Time after the slide that still counts as its finish, in ms. */
export const SETTLE_MS = 300;
/**
 * Time after the slide up to which the gaps are listed apart, in ms, to
 * show where work that waits for the page to rest has gone.
 */
export const LATER_MS = 1000;

/**
 * Install the probe. Call it before ``page.goto``.
 *
 * Parameters
 * ----------
 * page
 *     Playwright page.
 */
export async function installFinishProbe(page) {
  await page.addInitScript(() => {
    const probe = { stamps: [], slides: [], changes: [] };
    window.__finish = probe;
    const tick = (time) => {
      probe.stamps.push(time);
      if (probe.stamps.length > 4000) probe.stamps.splice(0, 2000);
      requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);

    const copy = (node) => node && node.nodeType === 1 && (node.classList.contains("cfp-ghost") || node.classList.contains("cfp-side"));
    const inCopy = (node) => {
      for (let at = node; at && at.nodeType === 1; at = at.parentElement) if (copy(at)) return true;
      return false;
    };
    // A slide is an animation of the grid shown, not of a copy beside it,
    // that moves it along x or y.
    const animate = Element.prototype.animate;
    Element.prototype.animate = function patched(keyframes, options) {
      const animation = animate.call(this, keyframes, options);
      const moves = Array.isArray(keyframes) && keyframes.some((frame) => /translate[XY]/.test(String(frame.transform || "")));
      if (moves && !inCopy(this) && this.closest && this.closest("#year-view, #phone-grid")) {
        // Kept apart, as an animation cancelled once it has ended forgets
        // when it started.
        const slide = { animation, grid: this, start: null, duration: animation.effect.getComputedTiming().duration };
        animation.ready.then(() => { slide.start = animation.startTime; }, () => {});
        probe.slides.push(slide);
      }
      return animation;
    };

    const watch = () => {
      const observer = new MutationObserver((records) => {
        const time = performance.now();
        for (const record of records) {
          if (inCopy(record.target)) continue;
          const nodes = [...record.addedNodes, ...record.removedNodes].filter((node) => !copy(node));
          if (record.type === "childList" && !nodes.length) continue;
          const where = record.target.nodeType === 1 ? record.target : record.target.parentElement;
          if (!where || !where.closest("#year-view, #phone-grid, #agenda")) continue;
          // A view kept hidden, as the year behind the month, is not seen.
          const hidden = Boolean(where.closest("[hidden]"));
          probe.changes.push({ time, hidden, what: `${record.type} ${where.className || where.id || where.tagName}`.slice(0, 80) });
        }
      });
      observer.observe(document.body, { childList: true, subtree: true, characterData: true });
    };
    if (document.body) watch();
    else document.addEventListener("DOMContentLoaded", watch, { once: true });
  });
}

/**
 * Frames missed between two times, from the frames drawn.
 *
 * Parameters
 * ----------
 * stamps
 *     Times of the frames drawn, in ms, in order.
 * from, to
 *     The span.
 *
 * Returns
 * -------
 * ``{ frames, dropped, worst }``: frames drawn in the span, frames missed
 * and the longest gap between two frames, in ms, counting the gap that
 * ends in the span.
 */
export function framesIn(stamps, from, to) {
  const frameMs = 1000 / 60;
  let frames = 0;
  let dropped = 0;
  let worst = 0;
  for (let index = 1; index < stamps.length; index += 1) {
    const time = stamps[index];
    if (time <= from) continue;
    // The gap to the first frame after the span still ends in it.
    const gap = time - stamps[index - 1];
    worst = Math.max(worst, gap);
    dropped += Math.max(0, Math.round(gap / frameMs) - 1);
    if (time > to) break;
    frames += 1;
  }
  return { frames, dropped, worst: Math.round(worst) };
}

/**
 * Gaps between two frames longer than two frames, that end in a span.
 *
 * Parameters
 * ----------
 * stamps
 *     Times of the frames drawn, in ms, in order.
 * from, to
 *     The span.
 *
 * Returns
 * -------
 * A list of ``{ at, ms }``: when the gap starts and its length, in ms.
 */
export function gapsIn(stamps, from, to) {
  const gaps = [];
  for (let index = 1; index < stamps.length; index += 1) {
    const time = stamps[index];
    if (time <= from) continue;
    const gap = time - stamps[index - 1];
    if (gap > 2.5 * (1000 / 60)) gaps.push({ at: stamps[index - 1], ms: Math.round(gap) });
    if (time > to) break;
  }
  return gaps;
}

/**
 * Read the finish of the last slide once it has ended.
 *
 * Parameters
 * ----------
 * page
 *     Playwright page with the probe installed.
 *
 * Returns
 * -------
 * ``null`` with no slide, else ``{ duration, tail, settle, changes,
 * hiddenChanges, gaps, later, offScreen }``: the length of the slide in ms, the frames
 * of its last 30 % and of the 300 ms after it as from ``framesIn``, the
 * changes to the grid shown and to the day list under it from the start
 * of the tail to the end of the settle, those to a hidden view, the gaps
 * of more than two frames in that time, as "start ms+length", the same
 * from then to 1 s after the slide (``later``), and the
 * months of a year on the screen at the end that the browser may skip
 * drawing (with no ``cfp-on``).
 */
export async function readFinish(page) {
  const raw = await page.evaluate(() => {
    const probe = window.__finish;
    const last = probe.slides[probe.slides.length - 1];
    if (!last || last.start === null) return null;
    const offScreen = [...document.querySelectorAll("#year-view > .year-grid:not(.cfp-ghost):not(.cfp-side) > .ym")]
      .filter((month) => {
        const box = month.getBoundingClientRect();
        return box.bottom > 0 && box.top < window.innerHeight && !month.classList.contains("cfp-on");
      }).length;
    return {
      start: last.start,
      duration: last.duration,
      stamps: probe.stamps.slice(),
      changes: probe.changes.slice(),
      offScreen,
    };
  });
  if (!raw) return null;
  const tailFrom = raw.start + raw.duration * (1 - TAIL);
  const end = raw.start + raw.duration;
  const during = raw.changes.filter((change) => change.time >= tailFrom && change.time <= end + SETTLE_MS);
  const changes = during.filter((change) => !change.hidden);
  return {
    duration: raw.duration,
    tail: framesIn(raw.stamps, tailFrom, end),
    settle: framesIn(raw.stamps, end, end + SETTLE_MS),
    changes: changes.length,
    hiddenChanges: during.length - changes.length,
    changed: [...new Set(changes.map((change) => `${Math.round(change.time - raw.start)}ms ${change.what}`))].slice(0, 6),
    gaps: gapsIn(raw.stamps, tailFrom, end + SETTLE_MS).map(({ at, ms }) => `${Math.round(at - raw.start)}ms+${ms}`),
    later: gapsIn(raw.stamps, end + SETTLE_MS, end + LATER_MS).map(({ at, ms }) => `${Math.round(at - raw.start)}ms+${ms}`),
    offScreen: raw.offScreen,
  };
}

/**
 * Swipe a part of the page to the next or the previous page with a finger,
 * half its width.
 * The touch events are plain events with the touch lists set on them, as
 * WebKit has no ``Touch`` constructor.
 *
 * Parameters
 * ----------
 * page
 *     Playwright page.
 * id
 *     Id of the element that takes the touches.
 * step
 *     ``"next"`` (right to left) or ``"prev"``.
 */
export async function swipeNext(page, id, step = "next") {
  await page.evaluate(([target, way]) => {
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
    const sign = way === "prev" ? -1 : 1;
    const start = sign > 0 ? box.right - 20 : box.left + 20;
    send("touchstart", start, true);
    for (let move = 1; move <= 6; move += 1) send("touchmove", start - (sign * box.width * 0.5 * move) / 6, true);
    send("touchend", start - sign * box.width * 0.5, false);
  }, [id, step]);
}

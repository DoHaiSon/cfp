/**
 * Motion between the pages and the views of the calendar, as in the
 * Calendar app of iOS:
 *
 * - a month tile of the year zooms up into the month view, and the month
 *   view shrinks back into its tile;
 * - the next or the previous month or year slides in, and on a phone the
 *   grid follows the finger and settles or springs back on release.
 *
 * Only transform and opacity change, so the browser can run the motion on
 * the compositor. The zoom uses the View Transitions API where the browser
 * has it and a FLIP animation elsewhere. With reduced motion every change
 * is a short fade. Heavy work, such as drawing data that arrives while a
 * page slides, waits for the motion to end with ``afterMotion``. The
 * decisions are pure functions in gestures.js and calendar_view.js. This
 * module touches the DOM.
 */
import "./styles/transitions.css";
import { pageStep, zoomTransform } from "./calendar_view.js";
import { dragAxis, dragOffset, swipeSettle } from "./gestures.js";

/** Easing of the motion, the curve of iOS sheets and scrolls. */
export const EASE = "cubic-bezier(0.32, 0.72, 0, 1)";
/** Length of the zoom between the year and a month, in milliseconds. */
export const ZOOM_MS = 440;
/** Length of a slide to the next or the previous page. */
export const SLIDE_MS = 380;
/** Length of the fade used with reduced motion. */
export const FADE_MS = 160;

/** Name the month view carries in a view transition. */
const MONTH_NAME = "cfp-month";

/**
 * Whether the reader asked the system for reduced motion.
 *
 * Returns
 * -------
 * ``true`` when the media query matches.
 */
export function reducedMotion() {
  return typeof window !== "undefined" && typeof window.matchMedia === "function"
    && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

function canAnimate(element) {
  return Boolean(element) && typeof element.animate === "function";
}

function stop(element) {
  if (!element || typeof element.getAnimations !== "function") return;
  for (const animation of element.getAnimations()) animation.cancel();
}

function fadeIn(element) {
  if (!canAnimate(element)) return;
  stop(element);
  track(element.animate([{ opacity: 0 }, { opacity: 1 }], { duration: FADE_MS, easing: "ease-out" }));
}

/* ------------------------------------------------------------------ */
/* Work that waits for the motion to end                               */
/* ------------------------------------------------------------------ */

/** Motions running now: slides, drags and zooms. */
let moving = 0;
/** Jobs that wait for the motions to end, each once. */
const waiting = [];
/** Longest wait for a job, in case a motion never ends. */
const MAX_WAIT_MS = 1500;
let waitTimer = null;

function setMoving(on) {
  if (typeof document !== "undefined") document.documentElement.classList.toggle("cfp-moving", on);
}

/** Note that a motion starts. */
function begin() {
  moving += 1;
  if (moving === 1) setMoving(true);
}

/** Note that a motion ended, and run the jobs once none is left. */
function end() {
  moving = Math.max(0, moving - 1);
  if (moving) return;
  setMoving(false);
  // Run them after the last frame of the motion is on the screen.
  if (waiting.length) requestAnimationFrame(() => (moving ? null : flush()));
}

function flush() {
  clearTimeout(waitTimer);
  waitTimer = null;
  for (const job of waiting.splice(0)) job();
}

/** Count an animation as a motion until it ends or is cancelled. */
function track(animation) {
  if (!animation) return animation;
  begin();
  let done = false;
  const finish = () => {
    if (done) return;
    done = true;
    end();
  };
  if (animation.finished) animation.finished.then(finish, finish);
  else finish();
  return animation;
}

/**
 * Run a job once no page slides, no grid is dragged and no view zooms, so
 * heavy work such as drawing newly loaded data never lands in the middle of
 * a motion and makes it stutter. A job asked for again while it waits runs
 * once.
 *
 * Parameters
 * ----------
 * job
 *     Function to run, at once when nothing moves.
 */
export function afterMotion(job) {
  if (!moving) {
    job();
    return;
  }
  if (!waiting.includes(job)) waiting.push(job);
  if (!waitTimer) waitTimer = setTimeout(flush, MAX_WAIT_MS);
}

/**
 * Whether a page slides, a grid is dragged or a view zooms now.
 *
 * Returns
 * -------
 * ``true`` while a motion runs.
 */
export function isMoving() {
  return moving > 0;
}

/* ------------------------------------------------------------------ */
/* Slides to the next or the previous page                             */
/* ------------------------------------------------------------------ */

/** Page drawn last, as ``{view, key}``. */
let lastPage = null;
/** Start of the next slide left by a swipe, or null. */
let primed = null;

/**
 * Element that slides when the page changes: the grid of the view shown.
 *
 * Returns
 * -------
 * The year grid, the phone month grid, the FullCalendar view or null.
 */
function slideTarget() {
  const year = document.getElementById("year-view");
  if (year && !year.hidden) return year.querySelector(".year-grid");
  const phone = document.getElementById("phone-month");
  if (phone && !phone.hidden) return phone.querySelector(".mgrid");
  const wide = document.getElementById("calendar");
  if (wide && !wide.hidden) return wide.querySelector(".fc-view-harness") || wide;
  return null;
}

function dropPrimed() {
  if (!primed) return;
  clearTimeout(primed.timer);
  if (primed.ghost) primed.ghost.remove();
  primed = null;
}

/**
 * Slide the new page in.
 *
 * Parameters
 * ----------
 * target
 *     Element drawn with the new page.
 * step
 *     ``"next"`` or ``"prev"``.
 * start
 *     What a swipe left: ``from``, the offset the new page starts at,
 *     ``ghost``, a copy of the old page, ``ghostFrom`` and ``ghostTo``, or
 *     null for a press of a button or a key.
 */
function slideIn(target, step, start) {
  const ghost = start && start.ghost;
  if (!canAnimate(target) || reducedMotion()) {
    if (ghost) ghost.remove();
    if (reducedMotion()) fadeIn(target);
    return;
  }
  stop(target);
  const sign = step === "next" ? 1 : -1;
  const width = target.getBoundingClientRect().width || 320;
  if (start) {
    track(target.animate(
      [{ transform: `translateX(${start.from}px)` }, { transform: "translateX(0)" }],
      { duration: SLIDE_MS, easing: EASE },
    ));
    if (ghost && canAnimate(ghost)) {
      const out = ghost.animate(
        [{ transform: `translateX(${start.ghostFrom}px)` }, { transform: `translateX(${start.ghostTo}px)` }],
        { duration: SLIDE_MS, easing: EASE, fill: "forwards" },
      );
      out.finished.catch(() => {}).finally(() => ghost.remove());
    } else if (ghost) {
      ghost.remove();
    }
    return;
  }
  const offset = sign * Math.min(width * 0.3, 140);
  track(target.animate(
    [{ transform: `translateX(${offset}px)`, opacity: 0 }, { transform: "translateX(0)", opacity: 1 }],
    { duration: SLIDE_MS, easing: EASE },
  ));
}

/**
 * Note the page just drawn and slide it in when it follows or comes before
 * the page drawn last. Call it each time the calendar head is drawn.
 *
 * Parameters
 * ----------
 * view
 *     ``month`` or ``year``.
 * key
 *     Key of the page, from ``pageKey``.
 *
 * Returns
 * -------
 * ``"next"``, ``"prev"`` or ``null``, the slide started.
 */
export function slideOnChange(view, key) {
  const page = { view, key };
  const step = pageStep(lastPage, page);
  lastPage = page;
  if (!step || typeof document === "undefined") {
    if (!step) dropPrimed();
    return step;
  }
  const start = primed;
  if (start) clearTimeout(start.timer);
  primed = null;
  // The page is drawn in the same task, after the head, so wait for it.
  queueMicrotask(() => slideIn(slideTarget(), step, start));
  return step;
}

/**
 * Copy of an element left in place while the new page slides in, so the
 * old page leaves the screen as the finger sent it.
 *
 * Parameters
 * ----------
 * element
 *     The grid being dragged. Its parent must be positioned.
 *
 * Returns
 * -------
 * The copy, hidden from readers and pointers.
 */
function ghostOf(element) {
  const ghost = element.cloneNode(true);
  for (const node of [ghost, ...ghost.querySelectorAll("[id]")]) node.removeAttribute("id");
  for (const node of ghost.querySelectorAll("[tabindex]")) node.removeAttribute("tabindex");
  ghost.setAttribute("aria-hidden", "true");
  ghost.inert = true;
  ghost.classList.add("cfp-ghost");
  ghost.style.left = `${element.offsetLeft}px`;
  ghost.style.top = `${element.offsetTop}px`;
  ghost.style.width = `${element.offsetWidth}px`;
  element.after(ghost);
  return ghost;
}

/**
 * Make a grid follow a finger that drags it sideways, as the months of the
 * Calendar app do. On release the grid turns the page or springs back.
 *
 * Parameters
 * ----------
 * surface
 *     Element that takes the touches. It stays in place while the grid in
 *     it is drawn again.
 * grid
 *     Function that returns the element to move, read at the start of
 *     each drag, since the grid may be drawn anew.
 * onSwipe
 *     Called with ``"next"`` or ``"prev"`` when the page turns. It draws
 *     the new page, which then slides in from where the finger left it.
 */
export function followSwipe(surface, grid, onSwipe) {
  let drag = null;

  function release(element, offset) {
    if (!element) return;
    element.classList.remove("cfp-dragging");
    element.style.transform = "";
    if (!offset || !canAnimate(element)) return;
    track(element.animate(
      [{ transform: `translateX(${offset}px)` }, { transform: "translateX(0)" }],
      { duration: SLIDE_MS * 0.8, easing: EASE },
    ));
  }

  /** Let go of a drag that did not end with a lift of the finger. */
  function abandon() {
    if (!drag) return;
    release(drag.element, drag.offset);
    if (drag.element) end();
    drag = null;
  }

  surface.addEventListener("touchstart", (event) => {
    abandon();
    if (event.touches.length !== 1) return;
    const touch = event.touches[0];
    drag = { x: touch.clientX, y: touch.clientY, time: Date.now(), axis: "", element: null, width: 0, offset: 0 };
  }, { passive: true });

  surface.addEventListener("touchmove", (event) => {
    if (!drag || event.touches.length !== 1) return;
    const touch = event.touches[0];
    const dx = touch.clientX - drag.x;
    const dy = touch.clientY - drag.y;
    if (!drag.axis) drag.axis = dragAxis(dx, dy);
    if (drag.axis !== "x" || reducedMotion()) return;
    if (!drag.element) {
      const element = grid();
      if (!element) return;
      stop(element);
      dropPrimed();
      drag.element = element;
      drag.width = element.getBoundingClientRect().width || surface.getBoundingClientRect().width;
      element.classList.add("cfp-dragging");
      begin();
    }
    drag.offset = dragOffset(dx, drag.width);
    drag.element.style.transform = `translateX(${drag.offset}px)`;
  }, { passive: true });

  surface.addEventListener("touchend", (event) => {
    if (!drag || !event.changedTouches.length) return;
    const touch = event.changedTouches[0];
    const current = drag;
    drag = null;
    if (current.axis === "y") return;
    const width = current.width || surface.getBoundingClientRect().width;
    const direction = swipeSettle({
      dx: touch.clientX - current.x,
      dy: touch.clientY - current.y,
      dt: Date.now() - current.time,
      width,
    });
    const element = current.element;
    // The slide or the spring back that follows counts as its own motion,
    // so the drag ends once that one has started.
    if (!direction) {
      release(element, current.offset);
      if (element) end();
      return;
    }
    if (element) {
      element.classList.remove("cfp-dragging");
      dropPrimed();
      const sign = direction === "next" ? 1 : -1;
      const ghost = element.parentElement ? ghostOf(element) : null;
      element.style.transform = "";
      primed = {
        from: current.offset + sign * width,
        ghost,
        ghostFrom: current.offset,
        ghostTo: -sign * width,
        // A swipe that changes no page leaves no copy behind.
        timer: setTimeout(dropPrimed, 600),
      };
    }
    onSwipe(direction);
    // After the microtask that starts the slide.
    if (element) queueMicrotask(end);
  }, { passive: true });

  surface.addEventListener("touchcancel", abandon, { passive: true });
}

/* ------------------------------------------------------------------ */
/* Zoom between the year and a month                                   */
/* ------------------------------------------------------------------ */

/** Count of zooms started, so an old zoom never clears a newer one. */
let zooms = 0;

function tileOf(key) {
  const button = document.querySelector(`#year-view [data-month^="${key}"]`);
  return button ? button.closest(".ym") : null;
}

/**
 * The month grid shown: the wide calendar or, on a phone, only the grid
 * and not the list of the day under it, so the part that zooms is no
 * taller than the screen and cheap to capture.
 */
function monthPart() {
  const wide = document.getElementById("calendar");
  if (wide && !wide.hidden) return wide;
  const phone = document.getElementById("phone-month");
  if (phone && !phone.hidden) return document.getElementById("phone-grid") || phone;
  return null;
}

function partOf(view, key) {
  return view === "year" ? tileOf(key) : monthPart();
}

/**
 * Put the point the year grows from or shrinks to on the tile of the
 * month, as a share of the screen, for the view transition styles.
 */
function setOrigin(tile) {
  if (!tile) return;
  const width = window.innerWidth;
  const height = window.innerHeight;
  const spot = tile.getBoundingClientRect();
  if (!width || !height) return;
  const x = ((spot.left + spot.width / 2) / width) * 100;
  const y = ((spot.top + spot.height / 2) / height) * 100;
  document.documentElement.style.setProperty("--zoom-x", `${x.toFixed(2)}%`);
  document.documentElement.style.setProperty("--zoom-y", `${y.toFixed(2)}%`);
}

/**
 * Whether the page runs in WebKit, which is Safari and every browser on
 * iPhone. WebKit stalls for about a second while it captures a view
 * transition of the whole calendar, so the zoom there uses the FLIP
 * animation, which measured several times smoother.
 *
 * Parameters
 * ----------
 * agent
 *     User agent to check, the browser's own by default.
 */
export function isWebKit(agent = typeof navigator === "undefined" ? "" : navigator.userAgent) {
  return /AppleWebKit\//.test(agent) && !/(Chrome|Chromium|Edg)\//.test(agent);
}

/**
 * Switch between the year and the month view with a zoom: the tile of the
 * month grows into the month view, or the month view shrinks into its
 * tile while the rest of the year fades in around it.
 *
 * Parameters
 * ----------
 * from, to
 *     View shown now and view to show, ``month`` or ``year``.
 * key
 *     Month the zoom is about, as ``YYYY-MM``.
 * update
 *     Function that switches the view. It runs once, at once or, with the
 *     View Transitions API, on the next frame.
 */
export function zoomView(from, to, key, update) {
  if (typeof document === "undefined" || from === to) {
    update();
    return;
  }
  const before = partOf(from, key);
  if (!before) {
    update();
    return;
  }
  if (reducedMotion()) {
    update();
    fadeIn(to === "year" ? document.getElementById("year-view") : monthPart());
    return;
  }
  const first = before.getBoundingClientRect();
  if (typeof document.startViewTransition === "function" && !isWebKit()) {
    viewTransition(before, from, to, key, update);
    return;
  }
  update();
  const after = partOf(to, key);
  if (!canAnimate(after)) return;
  stop(after);
  track(after.animate(
    [
      { transformOrigin: "0 0", transform: zoomTransform(first, after.getBoundingClientRect()), opacity: 0.5 },
      { transformOrigin: "0 0", transform: "none", opacity: 1 },
    ],
    { duration: ZOOM_MS, easing: EASE },
  ));
  if (to === "year") {
    const grid = document.querySelector("#year-view .year-grid");
    if (canAnimate(grid)) {
      setOrigin(after);
      track(grid.animate(
        [{ opacity: 0, transform: "scale(1.08)" }, { opacity: 1, transform: "none" }],
        { duration: ZOOM_MS, easing: EASE },
      ));
    }
  }
}

function viewTransition(before, from, to, key, update) {
  const root = document.documentElement;
  const zoom = ++zooms;
  const named = [];
  const name = (element, value) => {
    if (!element) return;
    element.style.viewTransitionName = value;
    named.push(element);
  };
  const clear = () => {
    for (const element of named.splice(0)) element.style.viewTransitionName = "";
  };
  root.dataset.zoom = to === "month" ? "in" : "out";
  // The month is captured on one side only, so no box changes size: it
  // only moves, scales and fades, which the compositor does without the
  // page. The year is not captured apart: it is the page, as big as the
  // screen, which grows past the reader or comes back around the tile.
  let tileBox = null;
  let monthBox = null;
  if (from === "year") {
    tileBox = before.getBoundingClientRect();
    setOrigin(before);
  } else {
    monthBox = before.getBoundingClientRect();
    name(before, MONTH_NAME);
  }
  begin();
  let transition;
  try {
    transition = document.startViewTransition(() => {
      clear();
      update();
      if (to === "month") {
        const month = monthPart();
        name(month, MONTH_NAME);
        if (month) monthBox = month.getBoundingClientRect();
      } else {
        const tile = tileOf(key);
        setOrigin(tile);
        if (tile) tileBox = tile.getBoundingClientRect();
      }
      root.style.setProperty("--zoom-from", zoomTransform(tileBox, monthBox));
    });
  } catch (error) {
    end();
    throw error;
  }
  transition.finished.catch(() => {}).finally(() => {
    end();
    if (zoom !== zooms) return;
    clear();
    delete root.dataset.zoom;
  });
}

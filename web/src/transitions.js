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
 * is a short fade. The decisions are pure functions in gestures.js and
 * calendar_view.js. This module touches the DOM.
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

/** Name the zoomed element carries in a view transition. */
const ZOOM_NAME = "cfp-zoom";
/** Name the rest of the year carries in a view transition. */
const SCENE_NAME = "cfp-year";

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
  element.animate([{ opacity: 0 }, { opacity: 1 }], { duration: FADE_MS, easing: "ease-out" });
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
    target.animate(
      [{ transform: `translateX(${start.from}px)` }, { transform: "translateX(0)" }],
      { duration: SLIDE_MS, easing: EASE },
    );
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
  target.animate(
    [{ transform: `translateX(${offset}px)`, opacity: 0 }, { transform: "translateX(0)", opacity: 1 }],
    { duration: SLIDE_MS, easing: EASE },
  );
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
    element.animate(
      [{ transform: `translateX(${offset}px)` }, { transform: "translateX(0)" }],
      { duration: SLIDE_MS * 0.8, easing: EASE },
    );
  }

  surface.addEventListener("touchstart", (event) => {
    if (drag) release(drag.element, drag.offset);
    drag = null;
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
    if (!direction) {
      release(element, current.offset);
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
  }, { passive: true });

  surface.addEventListener("touchcancel", () => {
    if (drag) release(drag.element, drag.offset);
    drag = null;
  }, { passive: true });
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

function monthPart() {
  for (const id of ["calendar", "phone-month"]) {
    const element = document.getElementById(id);
    if (element && !element.hidden) return element;
  }
  return null;
}

function partOf(view, key) {
  return view === "year" ? tileOf(key) : monthPart();
}

/**
 * Put the point the rest of the year grows from or shrinks to on the
 * tile of the month, for the view transition styles.
 */
function setOrigin(tile) {
  const scene = document.getElementById("year-view");
  if (!tile || !scene) return;
  const box = scene.getBoundingClientRect();
  const spot = tile.getBoundingClientRect();
  if (!box.width || !box.height) return;
  const x = ((spot.left + spot.width / 2 - box.left) / box.width) * 100;
  const y = ((spot.top + spot.height / 2 - box.top) / box.height) * 100;
  document.documentElement.style.setProperty("--zoom-x", `${x.toFixed(2)}%`);
  document.documentElement.style.setProperty("--zoom-y", `${y.toFixed(2)}%`);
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
  if (typeof document.startViewTransition === "function") {
    viewTransition(before, from, to, key, update);
    return;
  }
  update();
  const after = partOf(to, key);
  if (!canAnimate(after)) return;
  stop(after);
  after.animate(
    [
      { transformOrigin: "0 0", transform: zoomTransform(first, after.getBoundingClientRect()), opacity: 0.5 },
      { transformOrigin: "0 0", transform: "none", opacity: 1 },
    ],
    { duration: ZOOM_MS, easing: EASE },
  );
  if (to === "year") {
    const grid = document.querySelector("#year-view .year-grid");
    if (canAnimate(grid)) {
      setOrigin(after);
      grid.animate(
        [{ opacity: 0, transform: "scale(1.08)" }, { opacity: 1, transform: "none" }],
        { duration: ZOOM_MS, easing: EASE },
      );
    }
  }
}

function viewTransition(before, from, to, key, update) {
  const root = document.documentElement;
  const scene = document.getElementById("year-view");
  const zoom = ++zooms;
  let after = null;
  root.dataset.zoom = to === "month" ? "in" : "out";
  before.style.viewTransitionName = ZOOM_NAME;
  if (from === "year" && scene) {
    setOrigin(before);
    scene.style.viewTransitionName = SCENE_NAME;
  }
  const transition = document.startViewTransition(() => {
    before.style.viewTransitionName = "";
    if (scene) scene.style.viewTransitionName = "";
    update();
    after = partOf(to, key);
    if (after) after.style.viewTransitionName = ZOOM_NAME;
    if (to === "year" && scene) {
      setOrigin(after);
      scene.style.viewTransitionName = SCENE_NAME;
    }
  });
  transition.finished.catch(() => {}).finally(() => {
    if (zoom !== zooms) return;
    if (after) after.style.viewTransitionName = "";
    if (scene) scene.style.viewTransitionName = "";
    delete root.dataset.zoom;
  });
}

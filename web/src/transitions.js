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
 * the compositor. The zoom is a FLIP animation of the month part and the
 * year grid, so the rest of the page, as the bar at the bottom of a
 * phone, never takes part in it. With reduced motion every change
 * is a short fade. Heavy work, such as drawing data that arrives while a
 * page slides, waits for the motion to end with ``afterMotion``. The
 * decisions are pure functions in gestures.js and calendar_view.js. This
 * module touches the DOM.
 */
import "./styles/transitions.css";
import { pageStep, zoomTransform } from "./calendar_view.js";
import { createWheelPull, dragAxis, dragOffset, swipeSettle, WHEEL, wheelDelta } from "./gestures.js";

const WHEEL_QUIET = WHEEL.quiet;
/** Share of the way to the pull that the pages move in each frame. */
const GLIDE = 0.35;

/** Easing of the motion, the curve of iOS sheets and scrolls. */
export const EASE = "cubic-bezier(0.32, 0.72, 0, 1)";
/** Length of the zoom between the year and a month, in milliseconds. */
export const ZOOM_MS = 440;
/** Length of a slide to the next or the previous page. */
export const SLIDE_MS = 380;
/** Length of the fade used with reduced motion. */
export const FADE_MS = 160;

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
 * Run a job once the browser is idle and nothing moves, for work that can
 * wait, such as drawing the pages beside the one shown. When a motion runs
 * at that time, the wait starts again once it has ended: run right as it
 * ends, the job would hold up the frames that show the page come to rest.
 * Safari has no idle callback and waits 300 ms in its place, which falls
 * in the last frames of a slide.
 *
 * Parameters
 * ----------
 * job
 *     Function to run.
 */
export function whenIdle(job) {
  const later = typeof requestIdleCallback === "function"
    ? requestIdleCallback
    : (callback) => setTimeout(callback, 300);
  const wait = () => later(() => {
    if (moving) afterMotion(wait);
    else job();
  }, { timeout: 2000 });
  wait();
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

/** Transform that moves an element along ``"x"`` or ``"y"``. */
function shift(axis, value) {
  return axis === "y" ? `translateY(${value}px)` : `translateX(${value}px)`;
}

function dropPrimed() {
  if (!primed) return;
  clearTimeout(primed.timer);
  if (primed.ghost) primed.ghost.remove();
  primed = null;
}

/**
 * Draw, in a grid of the year and in its copies, the months in the rows on
 * the screen, so none of them shows blank as it slides into view. A month
 * of the year is otherwise drawn only once the browser sees it on the
 * screen, a frame or more late. The months further down stay skipped.
 *
 * Parameters
 * ----------
 * grid
 *     The grid shown, or a grid of another page. Nothing happens for a
 *     grid with no months of the year.
 * copies
 *     Grids drawn like it: the pages beside it and a copy of the old page.
 */
function drawRowsSeen(grid, ...copies) {
  if (!grid || typeof window === "undefined" || !grid.querySelectorAll) return;
  const months = grid.querySelectorAll(".ym");
  if (!months.length) return;
  const margin = 120;
  const seen = [];
  months.forEach((month, index) => {
    const box = month.getBoundingClientRect();
    if (box.bottom > -margin && box.top < window.innerHeight + margin) seen.push(index);
  });
  for (const root of [grid, ...copies]) {
    if (!root || !root.querySelectorAll) continue;
    const list = root.querySelectorAll(".ym");
    for (const index of seen) if (list[index]) list[index].classList.add("cfp-on");
  }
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
  const axis = (start && start.axis) || "x";
  if (!canAnimate(target) || reducedMotion()) {
    if (ghost) ghost.remove();
    if (reducedMotion()) fadeIn(target);
    return;
  }
  stop(target);
  const sign = step === "next" ? 1 : -1;
  const width = target.getBoundingClientRect().width || 320;
  drawRowsSeen(target, ghost);
  if (start) {
    const duration = start.duration || SLIDE_MS;
    track(target.animate(
      [{ transform: shift(axis, start.from) }, { transform: shift(axis, 0) }],
      { duration, easing: EASE },
    ));
    if (ghost && canAnimate(ghost)) {
      const out = ghost.animate(
        [{ transform: shift(axis, start.ghostFrom) }, { transform: shift(axis, start.ghostTo) }],
        { duration, easing: EASE, fill: "forwards" },
      );
      out.finished.catch(() => {}).finally(() => ghost.remove());
    } else if (ghost) {
      ghost.remove();
    }
    holdAtRest(target);
    return;
  }
  const offset = sign * Math.min(width * 0.3, 140);
  track(target.animate(
    [{ transform: `translateX(${offset}px)`, opacity: 0 }, { transform: "translateX(0)", opacity: 1 }],
    { duration: SLIDE_MS, easing: EASE },
  ));
  holdAtRest(target);
}

/**
 * Keep the slides of a page where they end until the browser is idle and
 * nothing moves. A page whose animation ends leaves the layer it slid on,
 * and the browser paints it again in the page: on a phone that takes 40 to
 * 60 ms, right in the frames where the page comes to rest. Held, the page
 * stays on its layer, and it is painted again once nothing moves, where
 * the same picture drawn again shows no change. A drag, a slide or a zoom
 * of the page stops the hold first.
 *
 * Parameters
 * ----------
 * element
 *     The page that slides.
 */
function holdAtRest(element) {
  if (typeof element.getAnimations !== "function") return;
  for (const animation of element.getAnimations()) {
    const effect = animation.effect;
    if (!effect || typeof effect.updateTiming !== "function") continue;
    effect.updateTiming({ fill: "forwards" });
    animation.finished.then(() => whenIdle(() => {
      if (animation.playState === "finished") animation.cancel();
    }), () => {});
  }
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
  toTop();
  const start = primed;
  if (start) clearTimeout(start.timer);
  primed = null;
  // The page is drawn in the same task, after the head, so wait for it.
  queueMicrotask(() => slideIn((start && start.target) || slideTarget(), step, start));
  return step;
}

/**
 * On a wide screen, show a new month or year from its top: scroll the
 * window and the box of the page back to their start.
 */
function toTop() {
  if (typeof window.matchMedia !== "function" || !window.matchMedia("(min-width: 769px)").matches) return;
  const box = pageBox();
  if (box && box.scrollTop) box.scrollTop = 0;
  if (window.scrollY || window.scrollX) window.scrollTo(0, 0);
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
  ghost.style.height = `${element.offsetHeight}px`;
  element.after(ghost);
  return ghost;
}

/**
 * Leave the old page in place for the slide that the next page starts.
 *
 * Parameters
 * ----------
 * element
 *     The grid shown, about to be drawn with the next page.
 * direction
 *     ``"next"`` or ``"prev"``.
 * offset
 *     Where the grid was dragged to, 0 when it was not.
 * width
 *     Width of the grid.
 */
function prime(element, direction, offset, width) {
  dropPrimed();
  const sign = direction === "next" ? 1 : -1;
  // Whole pixels, so the old page and the new one meet without a seam
  // that shifts as each comes to rest on its own pixel.
  width = Math.round(width);
  const ghost = element.parentElement && !reducedMotion() ? ghostOf(element) : null;
  element.style.transform = "";
  primed = {
    target: element,
    from: offset + sign * width,
    ghost,
    ghostFrom: offset,
    ghostTo: -sign * width,
    // A turn that changes no page leaves no copy behind.
    timer: setTimeout(dropPrimed, 600),
  };
}

/**
 * Distance from a page to the one beside it: its width and the gap
 * between its columns, so the last column of one page and the first of the
 * next stand as far apart as two columns of one page.
 *
 * Parameters
 * ----------
 * element
 *     The page.
 * width
 *     Its width.
 *
 * Returns
 * -------
 * The distance in whole CSS pixels.
 */
function pitchOf(element, width) {
  const gap = parseFloat(getComputedStyle(element).columnGap);
  return Math.round(width + (Number.isFinite(gap) ? gap : 0));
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
 * side
 *     Optional function that returns, for ``"next"`` or ``"prev"``, an
 *     element drawn like the grid with the page beside it, or null. The
 *     pages beside ride along with the finger, as the pages of the iPhone
 *     home screen, so a slow drag never shows an empty edge.
 * options
 *     Object with ``fitHeight``, true to give the pages beside the height
 *     of the grid, for pages that fill a box of a set height.
 */
export function followSwipe(surface, grid, onSwipe, side = null, options = {}) {
  let drag = null;

  /** Put the pages beside the grid, out of sight past its edges. */
  function attachSides(element) {
    const sides = [];
    if (!side || !element.parentElement) return sides;
    for (const step of ["prev", "next"]) {
      const page = side(step);
      if (!page) continue;
      stop(page);
      page.classList.add("cfp-side");
      page.setAttribute("aria-hidden", "true");
      page.inert = true;
      page.style.left = `${element.offsetLeft}px`;
      page.style.top = `${element.offsetTop}px`;
      page.style.width = `${element.offsetWidth}px`;
      if (options.fitHeight) page.style.height = `${element.offsetHeight}px`;
      element.after(page);
      sides.push({ page, sign: step === "next" ? 1 : -1 });
    }
    return sides;
  }

  function moveSides(current) {
    for (const { page, sign } of current.sides) {
      page.style.transform = `translateX(${current.offset + sign * current.pitch}px)`;
    }
  }

  function dropSides(current) {
    for (const { page } of current.sides.splice(0)) {
      stop(page);
      page.style.transform = "";
      page.remove();
    }
  }

  function release(current) {
    const element = current.element;
    if (!element) return;
    element.classList.remove("cfp-dragging");
    element.style.transform = "";
    const offset = current.offset;
    if (!offset || !canAnimate(element)) {
      dropSides(current);
      return;
    }
    const timing = { duration: SLIDE_MS * 0.8, easing: EASE };
    track(element.animate(
      [{ transform: `translateX(${offset}px)` }, { transform: "translateX(0)" }],
      timing,
    ));
    const sides = current.sides.splice(0);
    for (const { page, sign } of sides) {
      const back = page.animate(
        [{ transform: `translateX(${offset + sign * current.pitch}px)` }, { transform: `translateX(${sign * current.pitch}px)` }],
        { ...timing, fill: "forwards" },
      );
      back.finished.catch(() => {}).finally(() => dropSides({ sides: [{ page }] }));
    }
  }

  /** Let go of a drag that did not end with a lift of the finger. */
  function abandon() {
    if (!drag) return;
    release(drag);
    if (drag.element) end();
    drag = null;
  }

  surface.addEventListener("touchstart", (event) => {
    abandon();
    if (event.touches.length !== 1) return;
    const touch = event.touches[0];
    drag = { x: touch.clientX, y: touch.clientY, time: Date.now(), axis: "", element: null, width: 0, pitch: 0, offset: 0, sides: [] };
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
      drag.pitch = pitchOf(element, drag.width);
      element.classList.add("cfp-dragging");
      drag.sides = attachSides(element);
      drawRowsSeen(element, ...drag.sides.map(({ page }) => page));
      begin();
    }
    drag.offset = dragOffset(dx, drag.width);
    drag.element.style.transform = `translateX(${drag.offset}px)`;
    moveSides(drag);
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
      release(current);
      if (element) end();
      return;
    }
    // The new page is drawn and slides in from where its side page was.
    dropSides(current);
    if (element) {
      element.classList.remove("cfp-dragging");
      prime(element, direction, current.offset, current.pitch || width);
    }
    onSwipe(direction);
    // After the microtask that starts the slide.
    if (element) queueMicrotask(end);
  }, { passive: true });

  surface.addEventListener("touchcancel", abandon, { passive: true });
}

/** Parts of the page where the wheel never turns the calendar page. */
const WHEEL_KEEP = "input, select, textarea, [contenteditable], [role=dialog], [role=listbox], .popover, .fc-popover";

/**
 * The element that can still scroll the way the wheel goes, the one itself
 * or one around it, so the wheel scrolls it rather than turning the page.
 *
 * Parameters
 * ----------
 * start
 *     Element under the pointer.
 * along
 *     ``"x"`` or ``"y"``.
 * delta
 *     The move, positive right or down.
 *
 * Returns
 * -------
 * That element, the scrolling root of the document, or null.
 */
function scrollerFor(start, along, delta) {
  const vertical = along === "y";
  const room = (node) => {
    const size = vertical ? node.scrollHeight - node.clientHeight : node.scrollWidth - node.clientWidth;
    const at = vertical ? node.scrollTop : Math.abs(node.scrollLeft);
    return size > 1 && (delta > 0 ? at < size - 1 : at > 0);
  };
  for (let node = start; node && node.nodeType === 1; node = node.parentElement) {
    if (node === document.documentElement || node === document.body) break;
    const style = getComputedStyle(node);
    const overflow = vertical ? style.overflowY : style.overflowX;
    if ((overflow === "auto" || overflow === "scroll") && room(node)) return node;
  }
  const root = document.scrollingElement || document.documentElement;
  return root && room(root) ? root : null;
}

/** The page shown: the year, the month on a wide screen or a phone month. */
function pageBox() {
  for (const id of ["year-view", "calendar", "phone-month"]) {
    const box = document.getElementById(id);
    if (box && !box.hidden) return box;
  }
  return null;
}

/**
 * Length of the slide that a wheel turn starts, for the distance the new
 * page still has to go. A month on a wide screen travels about twice as far
 * as one on a phone, so it slides a little longer to move at about the
 * same speed, and never more than half as long again.
 */
function slideLength(distance) {
  return Math.round(SLIDE_MS * Math.min(1.5, Math.max(1, Math.sqrt(distance / 360))));
}

/**
 * Turn the page with the wheel of a mouse or two fingers on a trackpad.
 * Down past the end of the page pulls it up and the next page comes in
 * after it, following the wheel as a page pulled past its end in iOS; up
 * past the start brings the previous page, and the wheel sideways moves
 * them sideways. A long enough pull turns the page, a short one springs
 * back, and one gesture turns one page at most. Scrolling wins wherever
 * something can still scroll, and a wheel turned with Ctrl or Cmd held is
 * left to the browser's zoom.
 *
 * Parameters
 * ----------
 * surface
 *     Element that takes the wheel.
 * onTurn
 *     Called with ``"next"`` or ``"prev"``. It draws the new page.
 * options
 *     Object with ``neighbour``, an optional function that returns, for
 *     ``"next"`` or ``"prev"`` and the page box, an element that shows the
 *     page coming in, and the defaults of ``createWheelPull`` to override.
 */
export function followWheel(surface, onTurn, options = {}) {
  const wheel = createWheelPull(options);
  let pull = null;
  let timer = null;

  function start(axis, sign) {
    const box = pageBox();
    if (!box || reducedMotion()) return null;
    stop(box);
    dropPrimed();
    begin();
    const size = (axis === "y" ? box.offsetHeight : box.offsetWidth) || 400;
    const page = options.neighbour ? options.neighbour(sign > 0 ? "next" : "prev", box) : null;
    if (page) {
      stop(page);
      page.classList.add("cfp-side");
      page.setAttribute("aria-hidden", "true");
      page.inert = true;
      page.style.left = `${box.offsetLeft}px`;
      page.style.top = `${box.offsetTop}px`;
      page.style.width = `${box.offsetWidth}px`;
      page.style.height = `${box.offsetHeight}px`;
      box.after(page);
    }
    drawRowsSeen(box);
    if (page) drawRowsSeen(page);
    box.classList.add("cfp-dragging");
    return { box, axis, size, sign, page, value: 0, shown: 0, frame: 0 };
  }

  function place(current) {
    const value = current.shown;
    current.box.style.transform = shift(current.axis, -value);
    if (current.page) current.page.style.transform = shift(current.axis, current.sign * current.size - value);
  }

  /**
   * Move the pages toward the pull. A notch of a mouse wheel jumps a long
   * way at once, so the pages glide there over a few frames, as a page
   * dragged by a finger, rather than jump with each notch.
   */
  function draw(current, value) {
    current.value = value;
    if (current.frame) return;
    const step = () => {
      const gap = current.value - current.shown;
      current.shown = Math.abs(gap) < 0.5 ? current.value : current.shown + gap * GLIDE;
      place(current);
      current.frame = current.shown === current.value ? 0 : requestAnimationFrame(step);
    };
    current.frame = requestAnimationFrame(step);
  }

  /** Stop the glide where the pages are now. */
  function halt(current) {
    if (!current.frame) return;
    cancelAnimationFrame(current.frame);
    current.frame = 0;
  }

  function back(current) {
    halt(current);
    const { box, axis, size, sign, page } = current;
    const value = current.shown;
    box.classList.remove("cfp-dragging");
    box.style.transform = "";
    const options = { duration: SLIDE_MS * 0.8, easing: EASE };
    if (value && canAnimate(box)) {
      track(box.animate([{ transform: shift(axis, -value) }, { transform: shift(axis, 0) }], options));
    }
    if (page) {
      if (value && canAnimate(page)) {
        const away = page.animate(
          [{ transform: shift(axis, sign * size - value) }, { transform: shift(axis, sign * size) }],
          { ...options, fill: "forwards" },
        );
        away.finished.catch(() => {}).finally(() => page.remove());
      } else {
        page.remove();
      }
    }
    end();
  }

  function turn(current, direction) {
    const sign = direction === "next" ? 1 : -1;
    if (current) {
      halt(current);
      // The slide goes on from where the pages are on the screen.
      const reached = current.shown;
      const { box, axis, size, page } = current;
      box.classList.remove("cfp-dragging");
      // The new page is drawn in the box, where the page coming in was.
      if (page) page.remove();
      dropPrimed();
      const ghost = box.parentElement ? ghostOf(box) : null;
      if (ghost) {
        ghost.scrollTop = box.scrollTop;
        ghost.style.transform = shift(axis, -reached);
      }
      box.style.transform = "";
      primed = {
        axis,
        target: box,
        from: sign * size - reached,
        ghost,
        ghostFrom: -reached,
        ghostTo: -sign * size,
        duration: slideLength(size - Math.abs(reached)),
        timer: setTimeout(dropPrimed, 600),
      };
    }
    // The new page starts at its top, as slideOnChange leaves it.
    onTurn(direction);
    if (current) queueMicrotask(end);
  }

  /** When the wheel counts as still, or 0 while no wait runs. */
  let due = 0;

  /**
   * Wait for the wheel to go still. A timer that comes late tells of a
   * busy page whose next wheel events may still wait their turn, so it
   * waits once more for them rather than end the pull short.
   */
  function waitStill() {
    const wait = (options.quiet || WHEEL_QUIET) + 20;
    due = performance.now() + wait;
    timer = setTimeout(settle, wait);
  }

  function settle() {
    timer = null;
    if (due && performance.now() - due > 40) {
      due = 0;
      timer = setTimeout(settle, 20);
      return;
    }
    due = 0;
    const direction = wheel.settle(performance.now());
    const current = pull;
    pull = null;
    if (direction) turn(current, direction);
    else if (current) back(current);
  }

  /**
   * Take one wheel event. ``stray`` marks one sent to an element that left
   * the page: Chrome sends the rest of a run of wheel events to the element
   * the run began on, even once a turn of the page has replaced it, until
   * the wheel rests or the mouse moves. Such events never reach the
   * surface, so the element is followed and they are taken from there, for
   * the element now under the pointer.
   */
  function take(event, stray) {
    if (event.ctrlKey || event.metaKey || event.defaultPrevented) return;
    const hit = stray ? document.elementFromPoint(event.clientX, event.clientY) : event.target;
    const target = hit && hit.nodeType === 1 ? hit : null;
    if (stray && (!target || !surface.contains(target))) return;
    if (!stray) latchOn(target);
    if (target && target.closest(WHEEL_KEEP)) return;
    const { dx, dy } = wheelDelta(event, options);
    const along = pull ? pull.axis : Math.abs(dx) > Math.abs(dy) ? "x" : "y";
    const delta = along === "x" ? dx : dy;
    if (!delta) {
      if (pull) event.preventDefault();
      return;
    }
    const time = event.timeStamp || performance.now();
    const scroller = wheel.pulling() ? null : scrollerFor(target, along, delta);
    if (scroller) {
      // The rest of this gesture keeps to the scroll, even at the edge.
      wheel.hold(time, delta);
      if (stray) {
        // The browser would scroll what the run began on, so scroll here.
        event.preventDefault();
        scroller.scrollBy(along === "x" ? { left: delta } : { top: delta });
      }
      return;
    }
    event.preventDefault();
    const result = wheel.feed(delta, time);
    clearTimeout(timer);
    timer = null;
    if (result.turn) {
      const current = pull || start(along, Math.sign(result.pull));
      pull = null;
      turn(current, result.turn);
      return;
    }
    const sign = Math.sign(result.pull);
    if (pull && sign !== pull.sign) {
      back(pull);
      pull = null;
    }
    if (sign && !pull) pull = start(along, sign);
    if (pull) draw(pull, result.pull);
    if (wheel.pulling()) waitStill();
  }

  /** Element the last run of wheel events began on, followed off the page. */
  let latched = null;

  function onStray(event) {
    // While the element is on the page its events reach the surface.
    if (!event.currentTarget.isConnected) take(event, true);
  }

  function latchOn(target) {
    if (target === latched) return;
    if (latched) latched.removeEventListener("wheel", onStray);
    latched = target;
    if (latched) latched.addEventListener("wheel", onStray, { passive: false });
  }

  surface.addEventListener("wheel", (event) => take(event, false), { passive: false });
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
 * Point of a grid that a tile in it sits on, as a transform origin, so the
 * year grows from or shrinks to the tile of the month.
 */
function originOn(grid, tile) {
  const box = grid.getBoundingClientRect();
  const spot = tile.getBoundingClientRect();
  return `${spot.left - box.left + spot.width / 2}px ${spot.top - box.top + spot.height / 2}px`;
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
 *     Function that switches the view. It runs once, at once.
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
  // The zoom moves only the month part and the year grid with transforms.
  // A View Transition would capture the whole page, the bar at the bottom
  // with its blur too, and froze WebKit for more than a second.
  const first = before.getBoundingClientRect();
  update();
  const after = partOf(to, key);
  if (!canAnimate(after)) return;
  stop(after);
  const root = document.documentElement;
  const zoom = ++zooms;
  root.dataset.zoom = to === "month" ? "in" : "out";
  const done = () => {
    if (zoom === zooms) delete root.dataset.zoom;
  };
  const motion = track(after.animate(
    [
      { transformOrigin: "0 0", transform: zoomTransform(first, after.getBoundingClientRect()), opacity: 0.5 },
      { transformOrigin: "0 0", transform: "none", opacity: 1 },
    ],
    { duration: ZOOM_MS, easing: EASE },
  ));
  if (motion && motion.finished) motion.finished.then(done, done);
  else done();
  if (to === "year") {
    const grid = document.querySelector("#year-view .year-grid");
    if (canAnimate(grid)) {
      const origin = originOn(grid, after);
      track(grid.animate(
        [
          { transformOrigin: origin, opacity: 0, transform: "scale(1.08)" },
          { transformOrigin: origin, opacity: 1, transform: "none" },
        ],
        { duration: ZOOM_MS, easing: EASE },
      ));
    }
  }
}

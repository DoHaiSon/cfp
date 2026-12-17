/**
 * The year view: twelve small month grids, as in the year view of a
 * calendar app. A day with deadlines gets a colored dot per type, the days
 * of a conference a band, and a click on a day opens the list of that day.
 * The arithmetic is in year_math.js. This module touches the DOM.
 *
 * The whole year is one set of grids with a single focusable day that the
 * arrow keys move, so the view costs one stop of the Tab key.
 */
import { t } from "./i18n.js";
import { dayLabel, formatDayWith } from "./month_grid.js";
import { monthMatrix, moveDay, sameMonth } from "./month_math.js";
import { followSwipe, reducedMotion, whenIdle } from "./transitions.js";
import { DOT_ORDER, addYears, monthsToRedraw, stayInYear, yearDigest, yearMonths, yearOf } from "./year_math.js";

/** Day the week starts on, as in the month views. */
const FIRST_DAY = 1;

/**
 * Escape text for HTML.
 *
 * Parameters
 * ----------
 * text
 *     Any text.
 *
 * Returns
 * -------
 * The text with ``&``, ``<``, ``>`` and ``"`` escaped.
 */
function escape(text) {
  return String(text).replace(/[&<>"]/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[char]);
}

/**
 * HTML of the legend of the colors.
 *
 * Parameters
 * ----------
 * shown
 *     Milestone types drawn, empty for all.
 *
 * Returns
 * -------
 * The list of the deadline types drawn and the conference band.
 */
function legendHtml(shown = []) {
  const drawn = (type) => !shown.length || shown.includes(type);
  const types = DOT_ORDER.filter((type) => !["rebuttal", "registration"].includes(type) && drawn(type));
  const items = types.map((type) => `<li><i class="yd-dot" style="--ev:var(--c-${type})"></i>${escape(t(`type.${type}`))}</li>`);
  items.push(`<li><i class="yl-band"></i>${escape(t("year.conference_days"))}</li>`);
  return `<ul class="year-legend" aria-label="${escape(t("year.legend"))}">${items.join("")}</ul>`;
}

/**
 * Create the year view.
 *
 * Parameters
 * ----------
 * container
 *     Element to draw into.
 * options
 *     Object with ``onPickDay(day, cell)``, called when a day is clicked or
 *     chosen with Enter, ``onPickMonth(day)``, called with the first day of
 *     a month whose name is pressed, and ``onSwipe(direction)``,
 *     ``"next"`` or ``"prev"``. The grid follows a finger that drags it
 *     sideways.
 *
 * Returns
 * -------
 * An object with ``render(state)``, where state has ``shown`` (a day of
 * the year to draw), ``today``, ``byDay`` and ``types`` (milestone types
 * drawn, for the legend), ``focus(day)``, ``cell(day)`` and
 * ``reveal(day)``.
 */
/** Room left between a month scrolled into sight and the edge, in px. */
const REVEAL_GAP = 8;

/**
 * The element that scrolls an element up and down: the element itself or
 * the nearest one around it whose content is taller than it and may scroll.
 *
 * Parameters
 * ----------
 * element
 *     Element to start from.
 *
 * Returns
 * -------
 * The element, or ``null`` when nothing scrolls.
 */
function scrollParent(element) {
  for (let node = element; node && node !== document.body; node = node.parentElement) {
    const overflow = getComputedStyle(node).overflowY;
    if ((overflow === "auto" || overflow === "scroll") && node.scrollHeight > node.clientHeight + 1) return node;
  }
  return null;
}

export function createYearView(container, options) {
  let focusDay = "";
  let year = 0;

  const cell = (day) => container.querySelector(`td[data-day="${day}"]`);

  function render(state) {
    const months = yearMonths(state.shown);
    const nextYear = yearOf(state.shown);
    if (nextYear !== year || !focusDay || yearOf(focusDay) !== nextYear) {
      focusDay = yearOf(state.today) === nextYear ? state.today : months[0];
    }
    year = nextYear;
    last = state;
    sides = null;
    const hadFocus = container.contains(document.activeElement);
    // Keep the grid element, so a slide that runs while the data of the
    // year arrives goes on, and a copy of the old year sliding away stays.
    let grid = container.querySelector(":scope > .year-grid:not(.cfp-ghost):not(.cfp-side)");
    const legend = legendHtml(state.types || []);
    if (!grid) {
      container.innerHTML = `${legend}<div class="year-grid"></div>`;
      grid = container.querySelector(".year-grid");
      drawn = { year: 0, months: [] };
    } else if (legend !== drawn.legend) {
      container.querySelector(":scope > .year-legend").outerHTML = legend;
    }
    drawn.legend = legend;
    drawMonths(grid, monthsHtml(state, focusDay, true), year);
    // Drawn again under the focus: keep it there without scrolling.
    if (hadFocus) cell(focusDay)?.focus({ preventScroll: true });
    if (options.onSwipe) whenIdle(prepareSides);
  }

  /** HTML of the legend and of each month drawn last, and their year. */
  let drawn = { year: 0, months: [], legend: "" };

  /**
   * Put the months into the grid. A new year replaces them all. The same
   * year, drawn again as data comes in after a slide, changes only the
   * months whose HTML changed and keeps the others as they are, so a
   * month on the screen is never laid out, painted or skipped again for
   * nothing. A month replaced keeps its mark of being drawn while it moves.
   */
  function drawMonths(grid, months, shownYear) {
    const old = grid.children;
    const changed = old.length === drawn.months.length
      ? monthsToRedraw(drawn, { year: shownYear, months })
      : null;
    if (!changed) {
      grid.innerHTML = months.join("");
    } else {
      for (const index of changed) {
        const place = document.createElement("template");
        place.innerHTML = months[index];
        const month = place.content.firstElementChild;
        if (old[index].classList.contains("cfp-on")) month.classList.add("cfp-on");
        old[index].replaceWith(month);
      }
    }
    drawn.year = shownYear;
    drawn.months = months;
  }

  /** HTML of the twelve months of a state, as in ``monthsHtml``, joined. */
  function gridHtml(state, focusDay, withIds) {
    return monthsHtml(state, focusDay, withIds).join("");
  }

  /**
   * HTML of each of the twelve months of a state. ``withIds`` is false for
   * a copy drawn beside the view, which must not repeat its ids.
   */
  function monthsHtml(state, focusDay, withIds) {
    const months = yearMonths(state.shown);
    const digests = yearDigest(state.byDay, state.shown);
    const weekdays = monthMatrix(months[0], { firstDay: FIRST_DAY, weeks: 1 })[0]
      .map(({ day }) => `<th scope="col" aria-label="${escape(formatDayWith(day, { weekday: "long" }))}"><span aria-hidden="true">${escape(formatDayWith(day, { weekday: "narrow" }))}</span></th>`)
      .join("");
    const html = [];
    for (const month of months) {
      const parts = [];
      const titleId = withIds ? `ym-${month.slice(0, 7)}` : "";
      const name = formatDayWith(month, { month: "long" });
      parts.push(`<section class="ym${sameMonth(month, state.today) ? " ym-now" : ""}">`);
      parts.push(`<h2 class="ym-head"${titleId ? ` id="${titleId}"` : ""}><button type="button" class="ym-title" data-month="${month}" aria-label="${escape(t("year.open_month", { month: formatDayWith(month, { month: "long", year: "numeric" }) }))}">${escape(name)}</button></h2>`);
      parts.push(`<table class="ym-grid" role="grid"${titleId ? ` aria-labelledby="${titleId}"` : ""}><thead><tr>${weekdays}</tr></thead><tbody>`);
      for (const week of monthMatrix(month, { firstDay: FIRST_DAY, weeks: 6 })) {
        parts.push("<tr>");
        for (const { day, inMonth } of week) {
          if (!inMonth) {
            parts.push('<td class="yd-out" role="gridcell"></td>');
            continue;
          }
          const digest = digests.get(day);
          const classes = ["yd"];
          if (digest) classes.push("yd-has");
          if (digest && digest.conference) classes.push("yd-conf");
          if (day === state.today) classes.push("yd-today");
          const dots = digest ? digest.types.map((type) => `<i class="yd-dot" style="--ev:var(--c-${type})"></i>`).join("") : "";
          const label = dayLabel(day, digest ? digest.count : 0);
          parts.push(`<td class="${classes.join(" ")}" role="gridcell" data-day="${day}" tabindex="${day === focusDay ? 0 : -1}"`
            + ` aria-label="${escape(label)}"${day === state.today ? ' aria-current="date"' : ""}>`
            + `<span class="yd-num" aria-hidden="true">${Number(day.slice(8))}</span>`
            + `<span class="yd-dots" aria-hidden="true">${dots}</span></td>`);
        }
        parts.push("</tr>");
      }
      parts.push("</tbody></table></section>");
      html.push(parts.join(""));
    }
    return html;
  }

  /** State drawn last, and the years beside it drawn ahead, by step. */
  let last = null;
  let sides = null;
  /** The last page drawn beside, by step, with its HTML. */
  const sideCache = new Map();

  /** The year before or after the one shown, drawn like the grid. */
  function side(step) {
    if (!last) return null;
    sides = sides || new Map();
    if (!sides.has(step)) {
      // The same year drawn from new data that changed nothing in it, as
      // after a slide, keeps the page drawn before.
      const html = gridHtml({ ...last, shown: addYears(last.shown, step === "next" ? 1 : -1) }, "", false);
      let kept = sideCache.get(step);
      if (!kept || kept.html !== html) {
        const page = document.createElement("div");
        page.className = "year-grid";
        page.innerHTML = html;
        kept = { html, page };
        sideCache.set(step, kept);
      }
      sides.set(step, kept.page);
    }
    return sides.get(step);
  }

  /**
   * Draw the pages beside ahead, one at a time, each once the browser is
   * idle, so no one task holds up the frames for long.
   */
  function prepareSides() {
    if (!last || !container.getClientRects().length) return;
    side("next");
    whenIdle(() => {
      if (last && container.getClientRects().length) side("prev");
    });
  }

  function focus(day) {
    const target = cell(day);
    if (!target) return;
    focusDay = day;
    for (const other of container.querySelectorAll('td[tabindex="0"]')) other.tabIndex = -1;
    target.tabIndex = 0;
    target.focus();
  }

  container.addEventListener("click", (event) => {
    const month = event.target.closest("[data-month]");
    if (month) {
      options.onPickMonth(month.dataset.month);
      return;
    }
    const target = event.target.closest("td[data-day]");
    if (!target) return;
    focus(target.dataset.day);
    options.onPickDay(target.dataset.day, target);
  });

  container.addEventListener("keydown", (event) => {
    const target = event.target.closest("td[data-day]");
    if (!target || event.altKey || event.ctrlKey || event.metaKey) return;
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      options.onPickDay(target.dataset.day, target);
      return;
    }
    const moved = moveDay(target.dataset.day, event.key, FIRST_DAY);
    if (!moved) return;
    event.preventDefault();
    const day = stayInYear(target.dataset.day, moved);
    if (day) focus(day);
  });

  if (options.onSwipe) followSwipe(container, () => container.querySelector(".year-grid"), options.onSwipe, side);

  /**
   * Scroll the month of a day into sight, the least that shows it whole,
   * and not at all when it is already in sight. In December the year
   * scrolls to its end.
   *
   * Parameters
   * ----------
   * day
   *     Day as ``YYYY-MM-DD``, of the year shown.
   * covered
   *     Height in pixels hidden at the bottom of the window, as by the bar
   *     of a phone, 0 by default.
   */
  function reveal(day, covered = 0) {
    const month = `${String(day).slice(0, 7)}-01`;
    const title = container.querySelector(`:scope > .year-grid:not(.cfp-ghost):not(.cfp-side) .ym-title[data-month="${month}"]`);
    const section = title && title.closest(".ym");
    const scroller = section && scrollParent(container);
    if (!scroller) return;
    const frame = scroller.getBoundingClientRect();
    const top = Math.max(frame.top, 0) + REVEAL_GAP;
    const bottom = Math.min(frame.bottom, window.innerHeight - covered) - REVEAL_GAP;
    const box = section.getBoundingClientRect();
    let delta = box.bottom > bottom ? box.bottom - bottom : 0;
    // Above the part in sight, or taller than it: show its top.
    if (box.top - delta < top) delta = box.top - top;
    if (Math.abs(delta) < 1) return;
    // To a place, not by a distance: asked again while a smooth scroll
    // runs, WebKit would add the distance to where that scroll ends.
    scroller.scrollTo({ top: scroller.scrollTop + delta, behavior: reducedMotion() ? "auto" : "smooth" });
  }

  return { render, focus, cell, side, reveal };
}

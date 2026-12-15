/**
 * The year view: twelve small month grids, as in the year view of a
 * calendar app. A day with deadlines gets a colored dot per type, the days
 * of a conference a band, and a click on a day opens the list of that day.
 * The arithmetic is in year_math.js. This module touches the DOM.
 *
 * The whole year is one set of grids with a single focusable day that the
 * arrow keys move, so the view costs one stop of the Tab key.
 */
import { swipeDecision } from "./gestures.js";
import { t } from "./i18n.js";
import { dayLabel, formatDayWith } from "./month_grid.js";
import { monthMatrix, moveDay, sameMonth } from "./month_math.js";
import { DOT_ORDER, stayInYear, yearDigest, yearMonths, yearOf } from "./year_math.js";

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
 *     ``"next"`` or ``"prev"``.
 *
 * Returns
 * -------
 * An object with ``render(state)``, where state has ``shown`` (a day of
 * the year to draw), ``today``, ``byDay`` and ``types`` (milestone types
 * drawn, for the legend), ``focus(day)`` and ``cell(day)``.
 */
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
    const hadFocus = container.contains(document.activeElement);
    const digests = yearDigest(state.byDay, state.shown);
    const weekdays = monthMatrix(months[0], { firstDay: FIRST_DAY, weeks: 1 })[0]
      .map(({ day }) => `<th scope="col" aria-label="${escape(formatDayWith(day, { weekday: "long" }))}"><span aria-hidden="true">${escape(formatDayWith(day, { weekday: "narrow" }))}</span></th>`)
      .join("");
    const parts = [legendHtml(state.types || []), '<div class="year-grid">'];
    for (const month of months) {
      const titleId = `ym-${month.slice(0, 7)}`;
      const name = formatDayWith(month, { month: "long" });
      parts.push(`<section class="ym${sameMonth(month, state.today) ? " ym-now" : ""}">`);
      parts.push(`<h2 class="ym-head" id="${titleId}"><button type="button" class="ym-title" data-month="${month}" aria-label="${escape(t("year.open_month", { month: formatDayWith(month, { month: "long", year: "numeric" }) }))}">${escape(name)}</button></h2>`);
      parts.push(`<table class="ym-grid" role="grid" aria-labelledby="${titleId}"><thead><tr>${weekdays}</tr></thead><tbody>`);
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
    }
    parts.push("</div>");
    container.innerHTML = parts.join("");
    if (hadFocus) cell(focusDay)?.focus();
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

  if (options.onSwipe) {
    let start = null;
    container.addEventListener("touchstart", (event) => {
      if (event.touches.length !== 1) {
        start = null;
        return;
      }
      const touch = event.touches[0];
      start = { x: touch.clientX, y: touch.clientY, time: Date.now() };
    }, { passive: true });
    container.addEventListener("touchend", (event) => {
      if (!start || !event.changedTouches.length) return;
      const touch = event.changedTouches[0];
      const direction = swipeDecision({ dx: touch.clientX - start.x, dy: touch.clientY - start.y, dt: Date.now() - start.time });
      start = null;
      if (direction) options.onSwipe(direction);
    }, { passive: true });
    container.addEventListener("touchcancel", () => {
      start = null;
    }, { passive: true });
  }

  return { render, focus, cell };
}

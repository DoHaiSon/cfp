/**
 * Month grids drawn by the site itself: the mini calendar in the sidebar and
 * the month of the phone layout. Both are ARIA grids with one focusable day
 * that the arrow keys move. The day arithmetic is in month_math.js.
 */
import { swipeDecision } from "./gestures.js";
import { lang, t } from "./i18n.js";
import { dayMarks, monthMatrix, monthStart, moveDay, sameMonth, addMonths } from "./month_math.js";

/** Day the week starts on, as in the main calendar. */
const FIRST_DAY = 1;

/**
 * A ``Date`` at noon UTC of a day, for formatting without time zone shifts.
 *
 * Parameters
 * ----------
 * day
 *     Day as ``YYYY-MM-DD``.
 *
 * Returns
 * -------
 * The ``Date``.
 */
function utcDate(day) {
  const [year, month, date] = day.split("-").map(Number);
  return new Date(Date.UTC(year, month - 1, date, 12));
}

/**
 * Format a day with Intl in the interface language.
 *
 * Parameters
 * ----------
 * day
 *     Day as ``YYYY-MM-DD``.
 * options
 *     ``Intl.DateTimeFormat`` options.
 *
 * Returns
 * -------
 * The text.
 */
export function formatDayWith(day, options) {
  return new Intl.DateTimeFormat(lang(), { ...options, timeZone: "UTC" }).format(utcDate(day));
}

/**
 * Accessible name of a day cell.
 *
 * Parameters
 * ----------
 * day
 *     Day as ``YYYY-MM-DD``.
 * count
 *     Events on that day.
 *
 * Returns
 * -------
 * Text such as "Tuesday, March 9, 2027, 4 events".
 */
function dayLabel(day, count) {
  const name = formatDayWith(day, { weekday: "long", month: "long", day: "numeric", year: "numeric" });
  if (!count) return name;
  return `${name}, ${count === 1 ? t("calendar.events_one") : t("calendar.events", { count })}`;
}

/**
 * Create a month grid.
 *
 * Parameters
 * ----------
 * container
 *     Element to draw into.
 * options
 *     Object with ``variant`` (``"mini"`` or ``"phone"``), ``labelledBy``
 *     (id of the element that names the grid), ``weeks`` (6 or ``"auto"``),
 *     ``selectOnFocus`` (the arrow keys also pick the day), ``onPick(day)``,
 *     ``onLeave(day)``, called when the keys move to a day of another month,
 *     and ``onSwipe(direction)`` for swipes, ``"next"`` or ``"prev"``.
 *
 * Returns
 * -------
 * An object with ``render(state)``, where state has ``month`` (a day of the
 * month to draw), ``selected``, ``today`` and ``byDay`` (a ``Map`` from day
 * to its events), ``focus(day)`` and ``slide(direction)``.
 */
export function createMonthGrid(container, options) {
  const variant = options.variant || "mini";
  const table = document.createElement("table");
  table.className = `mgrid mgrid-${variant}`;
  table.setAttribute("role", "grid");
  if (options.labelledBy) table.setAttribute("aria-labelledby", options.labelledBy);
  container.append(table);

  let state = null;
  let focusDay = "";

  function cell(day) {
    return table.querySelector(`[data-day="${day}"]`);
  }

  function render(next) {
    state = { ...next, month: monthStart(next.month) };
    if (!focusDay || !sameMonth(focusDay, state.month)) {
      focusDay = sameMonth(state.selected, state.month) ? state.selected
        : sameMonth(state.today, state.month) ? state.today : state.month;
    }
    const hadFocus = table.contains(document.activeElement);
    table.replaceChildren();
    const head = table.createTHead().insertRow();
    head.setAttribute("role", "row");
    const weeks = monthMatrix(state.month, { firstDay: FIRST_DAY, weeks: options.weeks || 6 });
    for (const { day } of weeks[0]) {
      const th = document.createElement("th");
      th.scope = "col";
      th.setAttribute("role", "columnheader");
      th.setAttribute("aria-label", formatDayWith(day, { weekday: "long" }));
      const letter = document.createElement("span");
      letter.setAttribute("aria-hidden", "true");
      letter.textContent = formatDayWith(day, { weekday: "narrow" });
      th.append(letter);
      head.append(th);
    }
    const body = table.createTBody();
    for (const week of weeks) {
      const row = body.insertRow();
      row.setAttribute("role", "row");
      for (const { day, inMonth } of week) {
        const td = row.insertCell();
        const list = (state.byDay && state.byDay.get(day)) || [];
        td.setAttribute("role", "gridcell");
        td.dataset.day = day;
        td.tabIndex = day === focusDay ? 0 : -1;
        td.setAttribute("aria-selected", String(day === state.selected));
        td.setAttribute("aria-label", dayLabel(day, list.length));
        if (day === state.today) td.setAttribute("aria-current", "date");
        td.className = [
          "mg-day",
          inMonth ? "" : "mg-out",
          day === state.today ? "mg-today" : "",
          day === state.selected ? "mg-selected" : "",
        ].filter(Boolean).join(" ");
        const number = document.createElement("span");
        number.className = "mg-num";
        number.setAttribute("aria-hidden", "true");
        number.textContent = String(Number(day.slice(8)));
        td.append(number);
        if (variant === "mini") {
          if (list.length) {
            const dot = document.createElement("span");
            dot.className = "mg-dot";
            dot.setAttribute("aria-hidden", "true");
            td.append(dot);
          }
        } else {
          const marks = document.createElement("span");
          marks.className = "mg-marks";
          marks.setAttribute("aria-hidden", "true");
          const { types, more } = dayMarks(list, 3);
          for (const type of types) {
            const bar = document.createElement("span");
            bar.className = "mg-bar";
            bar.style.setProperty("--ev", `var(--c-${type})`);
            marks.append(bar);
          }
          if (more) {
            const extra = document.createElement("span");
            extra.className = "mg-more";
            extra.textContent = `+${more}`;
            marks.append(extra);
          }
          td.append(marks);
        }
      }
    }
    if (hadFocus) cell(focusDay)?.focus();
  }

  function focus(day) {
    focusDay = day;
    const target = cell(day);
    if (!target) return;
    for (const other of table.querySelectorAll('[tabindex="0"]')) other.tabIndex = -1;
    target.tabIndex = 0;
    target.focus();
  }

  table.addEventListener("click", (event) => {
    const target = event.target.closest("[data-day]");
    if (!target) return;
    focusDay = target.dataset.day;
    options.onPick(target.dataset.day);
  });

  table.addEventListener("keydown", (event) => {
    const target = event.target.closest("[data-day]");
    if (!target || !state || event.altKey || event.ctrlKey || event.metaKey) return;
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      options.onPick(target.dataset.day);
      return;
    }
    const day = moveDay(target.dataset.day, event.key, FIRST_DAY);
    if (!day) return;
    event.preventDefault();
    focusDay = day;
    if (cell(day) && sameMonth(day, state.month)) {
      focus(day);
      if (options.selectOnFocus) options.onPick(day);
    } else if (options.onLeave) {
      options.onLeave(day);
      focus(day);
    }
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

  function slide(direction) {
    table.classList.remove("mg-slide-next", "mg-slide-prev");
    // Read the layout so the animation starts again.
    void table.offsetWidth;
    table.classList.add(direction === "prev" ? "mg-slide-prev" : "mg-slide-next");
  }

  return { render, focus, slide };
}

/**
 * Create the mini calendar of the sidebar, with its own month buttons.
 *
 * Parameters
 * ----------
 * container
 *     Element to draw into.
 * options
 *     Object with ``onPick(day)``.
 *
 * Returns
 * -------
 * An object with ``sync(state)``, where state has ``shown`` (a day of the
 * month the main calendar shows), ``selected``, ``today`` and ``byDay``.
 */
export function createMiniCalendar(container, options) {
  container.replaceChildren();
  container.classList.add("mini");
  const head = document.createElement("div");
  head.className = "mini-head";
  const title = document.createElement("h2");
  title.className = "mini-title";
  title.id = "mini-title";
  title.setAttribute("aria-live", "polite");
  const button = (label, path, step) => {
    const element = document.createElement("button");
    element.type = "button";
    element.className = "btn icon plain";
    element.setAttribute("aria-label", label);
    element.innerHTML = `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${path}" /></svg>`;
    element.addEventListener("click", () => {
      month = addMonths(month, step);
      draw();
    });
    return element;
  };
  head.append(
    title,
    button(t("mini.prev"), "M15 6l-6 6 6 6", -1),
    button(t("mini.next"), "M9 6l6 6-6 6", 1),
  );
  container.append(head);
  const gridHost = document.createElement("div");
  container.append(gridHost);

  let month = "";
  let lastShown = "";
  let state = null;
  const grid = createMonthGrid(gridHost, {
    variant: "mini",
    labelledBy: title.id,
    weeks: 6,
    onPick: (day) => options.onPick(day),
    onLeave(day) {
      month = monthStart(day);
      draw();
    },
  });

  function draw() {
    title.textContent = formatDayWith(month, { month: "long", year: "numeric" });
    grid.render({ ...state, month });
  }

  return {
    sync(next) {
      state = next;
      // Follow the main calendar when it moves, but keep a month the user
      // browsed to while only the filters change.
      if (!month || monthStart(next.shown) !== lastShown) month = monthStart(next.shown);
      lastShown = monthStart(next.shown);
      draw();
    },
  };
}

/**
 * The month grid of wide screens, drawn by FullCalendar. The phone month
 * grid is in month_grid.js and the year view in year_view.js. This module
 * touches the DOM. The events come from events.js.
 */
import { Calendar } from "@fullcalendar/core";
import dayGridPlugin from "@fullcalendar/daygrid";
import { t } from "./i18n.js";

/** Events a day of the month shows before its "+N more" link. */
export const MAX_EVENTS_PER_DAY = 3;

/**
 * Build the inside of one event, with its badges.
 *
 * Parameters
 * ----------
 * arg
 *     FullCalendar's event content argument.
 *
 * Returns
 * -------
 * An object with ``domNodes`` for FullCalendar.
 */
function eventContent(arg) {
  const props = arg.event.extendedProps;
  const body = document.createElement("span");
  body.className = "ev-body";
  const deadline = props.type !== "conference";
  // A deadline reads as a colored dot with the acronym in bold, the event
  // days as a light tinted bar, as in Google Calendar.
  if (deadline) {
    const dot = document.createElement("span");
    dot.className = "ev-dot";
    dot.setAttribute("aria-hidden", "true");
    body.append(dot);
  }
  if (props.workshop) {
    const tag = document.createElement("span");
    tag.className = "ev-tag ev-w";
    tag.textContent = "W";
    tag.title = t("event.workshop");
    tag.setAttribute("aria-hidden", "true");
    body.append(tag);
  }
  const title = document.createElement("span");
  title.className = "ev-title";
  if (props.name) {
    const name = document.createElement("span");
    name.className = "ev-name";
    name.textContent = props.name;
    title.append(name);
    // The bar itself says "conference", so only deadlines name their type.
    if (deadline && props.label) {
      const type = document.createElement("span");
      type.className = "ev-type";
      type.textContent = ` ${props.label}${props.track && props.track !== "main" ? ` (${props.track})` : ""}`;
      title.append(type);
    }
  } else {
    title.textContent = arg.event.title;
  }
  body.append(title);
  if (props.extended > 0) {
    const tag = document.createElement("span");
    tag.className = "ev-tag ev-ext";
    tag.textContent = `↻${props.extended}`;
    tag.title = t("event.extended", { count: props.extended });
    tag.setAttribute("aria-hidden", "true");
    body.append(tag);
  }
  if (props.status === "tentative" || props.status === "predicted") {
    const hidden = document.createElement("span");
    hidden.className = "visually-hidden";
    hidden.textContent = `, ${t("event.uncertain")}`;
    body.append(hidden);
  }
  return { domNodes: [body] };
}

/**
 * Accessible name of an event, read by screen readers.
 *
 * Parameters
 * ----------
 * event
 *     FullCalendar event.
 *
 * Returns
 * -------
 * The title with its notes.
 */
function eventLabel(event) {
  const props = event.extendedProps;
  const parts = [event.title];
  if (props.workshop) parts.push(t("event.workshop"));
  if (props.extended > 0) parts.push(t("event.extended", { count: props.extended }));
  if (props.status === "tentative" || props.status === "predicted") parts.push(t("event.uncertain"));
  return parts.join(", ");
}

/**
 * Create the calendar in an element.
 *
 * Parameters
 * ----------
 * element
 *     Element to render into.
 * options
 *     Object with ``date`` (``YYYY-MM-DD`` or empty),
 *     ``onEventClick(editionId)`` and ``onDatesChange({title, date})``.
 *
 * Returns
 * -------
 * An object with ``setEvents(events)``, ``prev()``, ``next()``,
 * ``today()``, ``gotoDate(day)``, ``resize()``, ``currentDate()`` and
 * ``title()``.
 */
export function createCalendar(element, options) {
  /** Options that the calendar and its copy for the pages beside share. */
  const look = {
    plugins: [dayGridPlugin],
    initialView: "dayGridMonth",
    initialDate: options.date || undefined,
    headerToolbar: false,
    // Fill the main area and stretch the weeks to its height, as a calendar
    // app does. A day shows at most three events and a "+N more" link.
    height: "100%",
    expandRows: true,
    firstDay: 1,
    dayMaxEvents: MAX_EVENTS_PER_DAY,
    moreLinkContent: (arg) => t("event.more", { count: arg.num }),
    fixedWeekCount: false,
    eventDisplay: "block",
    // Deadlines first, then the event days, then the other dates.
    eventOrder: "order,start,-duration,title",
    eventContent,
    eventDidMount(arg) {
      const target = arg.el;
      target.dataset.edition = arg.event.extendedProps.editionId;
      target.setAttribute("aria-label", eventLabel(arg.event));
      target.setAttribute("role", "button");
    },
  };
  const calendar = new Calendar(element, {
    ...look,
    eventClick(arg) {
      arg.jsEvent.preventDefault();
      options.onEventClick(arg.event.extendedProps.editionId, arg.el);
    },
    datesSet(arg) {
      if (options.onDatesChange) {
        options.onDatesChange({ title: arg.view.title, date: toDay(calendar.getDate()) });
      }
    },
  });
  calendar.render();

  // The months before and after the one shown, drawn by a second calendar
  // off the page and copied, for the wheel to pull into view. The copies
  // are kept by month until the events change.
  let events = [];
  let copier = null;
  let holder = null;
  const copies = new Map();

  /** Put the copier on the page, off sight, showing a month. */
  function showCopier(month) {
    const width = element.offsetWidth;
    const height = element.offsetHeight;
    if (!width || !height || !element.parentElement) return false;
    if (!holder) {
      holder = document.createElement("section");
      holder.className = element.className;
      holder.setAttribute("aria-hidden", "true");
      holder.inert = true;
      holder.style.position = "absolute";
      holder.style.visibility = "hidden";
      holder.style.pointerEvents = "none";
      holder.style.left = "0";
      holder.style.top = "0";
    }
    holder.style.width = `${width}px`;
    holder.style.height = `${height}px`;
    // On the page only while it draws, so nothing else finds it.
    element.parentElement.append(holder);
    if (!copier) {
      copier = new Calendar(holder, { ...look, initialDate: month, events });
      copier.render();
    } else {
      copier.gotoDate(month);
      copier.updateSize();
    }
    return true;
  }

  /** Copy what the copier shows and take it off the page. */
  function takeCopy(month) {
    const copy = holder.cloneNode(true);
    holder.remove();
    for (const node of [copy, ...copy.querySelectorAll("[id]")]) node.removeAttribute("id");
    for (const node of copy.querySelectorAll("[tabindex]")) node.removeAttribute("tabindex");
    copy.removeAttribute("style");
    copy.dataset.month = month;
    return copy;
  }

  function keep(key, copy) {
    // Keep the few months a reader pages through, not every one.
    if (copies.size >= 6) copies.delete(copies.keys().next().value);
    copies.set(key, copy);
  }

  function besideMonth(step) {
    const day = calendar.getDate();
    const month = new Date(day.getFullYear(), day.getMonth() + (step === "next" ? 1 : -1), 1);
    return toDay(month);
  }

  function keyOf(month) {
    return `${month}|${element.offsetWidth}x${element.offsetHeight}`;
  }

  /** Whether a copy is being drawn over a few frames now. */
  let drawing = false;

  /**
   * Draw the months beside ahead, each over two frames so the calendar
   * has measured its days and cut them to the "+N more" link.
   *
   * Parameters
   * ----------
   * calm
   *     Whether the page is still, asked before each drawing.
   *
   * Returns
   * -------
   * A promise of ``false`` when the page moved and the drawing stopped.
   */
  async function prepareSides(calm = () => true) {
    if (drawing) return true;
    drawing = true;
    try {
      for (const step of ["next", "prev"]) {
        // A page pulled or sliding now draws its own month beside, and a
        // drawing here would hold up the wheel events that move it.
        if (!calm()) return false;
        const month = besideMonth(step);
        const key = keyOf(month);
        if (copies.has(key) || !showCopier(month)) continue;
        await new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)));
        if (!calm()) return false;
        // The page may have moved on meanwhile: keep the copy only if the
        // copier still shows that month.
        const copy = takeCopy(month);
        if (toDay(copier.getDate()).slice(0, 7) === month.slice(0, 7)) keep(keyOf(month), copy);
      }
      return true;
    } finally {
      if (holder) holder.remove();
      drawing = false;
    }
  }

  return {
    setEvents(next) {
      events = next;
      copies.clear();
      if (copier) {
        copier.batchRendering(() => {
          copier.removeAllEventSources();
          copier.addEventSource(next);
        });
      }
      calendar.batchRendering(() => {
        calendar.removeAllEventSources();
        calendar.addEventSource(next);
      });
    },
    /**
     * The month before or after the one shown, drawn like it, or null when
     * the calendar is hidden. Each call gives a new element.
     */
    side(step) {
      const month = besideMonth(step);
      const key = keyOf(month);
      if (!copies.has(key)) {
        // Drawn at once when not drawn ahead. A copy on its way for another
        // month then finds the copier moved on and is dropped.
        if (!showCopier(month)) return null;
        keep(key, takeCopy(month));
      }
      return copies.get(key).cloneNode(true);
    },
    /** Draw both months beside ahead, so a pull finds them ready. */
    prepareSides,
    // The calendar may have been hidden behind the year view, so measure it
    // again when it shows.
    resize: () => calendar.updateSize(),
    prev: () => calendar.prev(),
    next: () => calendar.next(),
    today: () => calendar.today(),
    gotoDate: (day) => calendar.gotoDate(day),
    currentDate: () => toDay(calendar.getDate()),
    title: () => calendar.view.title,
  };
}

/**
 * A ``YYYY-MM-DD`` string for a local date.
 *
 * Parameters
 * ----------
 * date
 *     A ``Date``.
 *
 * Returns
 * -------
 * The day in the viewer's time zone.
 */
function toDay(date) {
  const pad = (value) => String(value).padStart(2, "0");
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
}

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
  const calendar = new Calendar(element, {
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

  return {
    setEvents(events) {
      calendar.batchRendering(() => {
        calendar.removeAllEventSources();
        calendar.addEventSource(events);
      });
    },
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

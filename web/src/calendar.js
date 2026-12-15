/**
 * The FullCalendar view: month, week and list. The table view is separate,
 * in table.js, and so is the phone month grid, in month_grid.js. This module touches the DOM. The events come from events.js.
 */
import { Calendar } from "@fullcalendar/core";
import dayGridPlugin from "@fullcalendar/daygrid";
import listPlugin from "@fullcalendar/list";
import { fcViewFor } from "./calendar_view.js";
import { t } from "./i18n.js";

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
  // Deadlines read as a colored dot and text, the event itself as a filled
  // bar, as timed and all day events do in a calendar app.
  if (props.type !== "conference" && arg.view.type.startsWith("dayGrid")) {
    const dot = document.createElement("span");
    dot.className = "ev-dot";
    dot.setAttribute("aria-hidden", "true");
    body.append(dot);
  }
  if (props.workshop) {
    const tag = document.createElement("span");
    tag.className = "ev-tag";
    tag.textContent = "W";
    tag.title = t("event.workshop");
    tag.setAttribute("aria-label", t("event.workshop"));
    body.append(tag);
  }
  const title = document.createElement("span");
  title.className = "ev-title";
  title.textContent = arg.event.title;
  body.append(title);
  if (props.extended > 0) {
    const tag = document.createElement("span");
    tag.className = "ev-tag ev-ext";
    tag.textContent = `↻${props.extended}`;
    tag.title = t("event.extended", { count: props.extended });
    tag.setAttribute("aria-label", t("event.extended", { count: props.extended }));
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
 *     Object with ``view`` (site view), ``date`` (``YYYY-MM-DD`` or empty),
 *     ``onEventClick(editionId)`` and ``onDatesChange({title, date})``.
 *
 * Returns
 * -------
 * An object with ``setEvents(events)``, ``setView(view)``, ``prev()``,
 * ``next()``, ``today()``, ``gotoDate(day)``, ``resize()``,
 * ``currentDate()`` and ``title()``.
 */
export function createCalendar(element, options) {
  let siteView = options.view || "month";
  let hasEvents = false;
  const calendar = new Calendar(element, {
    plugins: [dayGridPlugin, listPlugin],
    initialView: fcViewFor(siteView, window.innerWidth),
    initialDate: options.date || undefined,
    headerToolbar: false,
    // Fill the main area and stretch the weeks to its height, as a calendar
    // app does, and fit as many events per day as the cell has room for.
    height: "100%",
    expandRows: true,
    firstDay: 1,
    dayMaxEvents: true,
    moreLinkContent: (arg) => t("event.more", { count: arg.num }),
    fixedWeekCount: false,
    eventDisplay: "block",
    eventOrder: "start,-duration,title",
    noEventsContent: () => (hasEvents ? t("event.none_in_range") : t("filter.none_match")),
    eventContent,
    eventDidMount(arg) {
      const target = arg.el;
      target.dataset.edition = arg.event.extendedProps.editionId;
      target.setAttribute("aria-label", eventLabel(arg.event));
      target.setAttribute("role", "button");
      // FullCalendar already makes day grid events focusable and opens them
      // on Enter or Space. List rows drawn with our own content are not, so
      // only those get the keys here, else the panel would open twice.
      if (target.hasAttribute("tabindex")) return;
      target.tabIndex = 0;
      target.addEventListener("keydown", (event) => {
        if (event.key === "Enter" || event.key === " ") {
          event.preventDefault();
          options.onEventClick(arg.event.extendedProps.editionId, target);
        }
      });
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
      hasEvents = events.length > 0;
      calendar.batchRendering(() => {
        calendar.removeAllEventSources();
        calendar.addEventSource(events);
      });
    },
    setView(view) {
      siteView = view;
      const wanted = fcViewFor(view, window.innerWidth);
      if (calendar.view.type !== wanted) calendar.changeView(wanted);
      // The calendar may have been hidden behind the table, so measure again.
      else calendar.updateSize();
    },
    resize() {
      const wanted = fcViewFor(siteView, window.innerWidth);
      if (calendar.view.type !== wanted) calendar.changeView(wanted);
      calendar.updateSize();
    },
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

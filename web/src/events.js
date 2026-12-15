/**
 * Turn editions into calendar events. Pure functions, no DOM.
 */

import { isWorkshop, milestoneType, milestonesOf, shortName } from "./model.js";

/**
 * Local calendar day of a moment, in the viewer's time zone.
 *
 * Parameters
 * ----------
 * iso
 *     ISO 8601 time with an offset.
 *
 * Returns
 * -------
 * ``YYYY-MM-DD``, or ``null`` when the time cannot be read.
 */
export function localDay(iso) {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return null;
  const pad = (number) => String(number).padStart(2, "0");
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
}

/**
 * Day after a ``YYYY-MM-DD`` day.
 *
 * Parameters
 * ----------
 * day
 *     Day as ``YYYY-MM-DD``.
 *
 * Returns
 * -------
 * The next day as ``YYYY-MM-DD``.
 */
export function nextDay(day) {
  const [year, month, date] = day.split("-").map(Number);
  const value = new Date(Date.UTC(year, month - 1, date + 1));
  return value.toISOString().slice(0, 10);
}

/**
 * Title of a calendar event, such as ``ICASSP 2027 · Submission``.
 *
 * Parameters
 * ----------
 * edition
 *     Edition summary.
 * type
 *     Milestone type from the contract.
 * labels
 *     Object from milestone type to its display name.
 * track
 *     Track id, shown when it is not ``main``.
 *
 * Returns
 * -------
 * The title text.
 */
export function eventTitle(edition, type, labels, track = "main") {
  const label = labels[type] || type;
  const trackText = track && track !== "main" ? ` (${track})` : "";
  return `${shortName(edition)} · ${label}${trackText}`;
}

/**
 * Place of a type in the list of a day: the deadlines a researcher plans
 * around come first, then the event days, then the other dates.
 *
 * Parameters
 * ----------
 * type
 *     Milestone type, or ``conference``.
 *
 * Returns
 * -------
 * A small number, lower first.
 */
export function typeOrder(type) {
  if (type === "submission" || type === "abstract") return 0;
  if (type === "conference") return 1;
  return 2;
}

/**
 * Calendar events for a list of editions.
 *
 * Each milestone becomes an all day event on the viewer's local day of its
 * time. The conference itself becomes an event from its start to its end.
 * Milestones marked ``tbd`` or without a time are not drawn.
 *
 * Parameters
 * ----------
 * editions
 *     Edition summaries that passed the filters.
 * options
 *     Object with ``labels`` (type to name) and ``types`` (types to show,
 *     empty for all).
 *
 * Returns
 * -------
 * A list of FullCalendar event objects.
 */
export function toEvents(editions, options) {
  const labels = options.labels || {};
  const shown = new Set(options.types || []);
  const show = (type) => shown.size === 0 || shown.has(type);
  const events = [];
  for (const edition of editions) {
    const workshop = isWorkshop(edition);
    const base = { editionId: edition.id, workshop, name: shortName(edition) };
    if (edition.start && show("conference")) {
      const end = edition.end && edition.end >= edition.start ? edition.end : edition.start;
      events.push({
        id: `${edition.id}|conference`,
        title: eventTitle(edition, "conference", labels),
        start: edition.start,
        end: nextDay(end),
        allDay: true,
        classNames: ["ev", "ev-conference", workshop ? "ev-workshop" : "ev-main"],
        extendedProps: {
          ...base, type: "conference", label: labels.conference || "conference", order: typeOrder("conference"),
          status: "confirmed", extended: 0, track: "main",
        },
      });
    }
    for (const milestone of milestonesOf(edition)) {
      if (!milestone.at || milestone.status === "tbd") continue;
      const type = milestoneType(milestone.type);
      if (!show(type)) continue;
      const day = localDay(milestone.at);
      if (!day) continue;
      const status = milestone.status || "confirmed";
      const extended = milestone.extended_count || 0;
      const classNames = ["ev", `ev-${type}`, workshop ? "ev-workshop" : "ev-main"];
      if (status === "tentative" || status === "predicted") classNames.push("ev-uncertain");
      events.push({
        id: `${edition.id}|${milestone.track || "main"}|${type}|${milestone.at}`,
        title: eventTitle(edition, type, labels, milestone.track),
        start: day,
        allDay: true,
        classNames,
        extendedProps: {
          ...base, type, label: labels[type] || type, order: typeOrder(type),
          status, extended, track: milestone.track || "main", at: milestone.at,
        },
      });
    }
  }
  return events;
}

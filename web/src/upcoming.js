/**
 * Dates to jump to and the list of upcoming deadlines. Pure functions, no
 * DOM.
 */
import { localDay } from "./events.js";
import { milestoneType, milestonesOf, submissionDates } from "./model.js";

/** Milestone types listed as the next deadlines in the search panel. */
export const DEADLINE_TYPES = ["abstract", "submission"];

/**
 * Every dated moment of an edition: its milestones and its first day.
 *
 * Parameters
 * ----------
 * edition
 *     Edition summary.
 *
 * Returns
 * -------
 * A list of ``{ type, time, day }`` sorted by time, where ``time`` is in
 * milliseconds and ``day`` is the local ``YYYY-MM-DD``.
 */
export function datedMoments(edition) {
  const moments = [];
  for (const milestone of milestonesOf(edition)) {
    if (!milestone.at || milestone.status === "tbd") continue;
    const time = new Date(milestone.at).getTime();
    const day = localDay(milestone.at);
    if (Number.isNaN(time) || !day) continue;
    moments.push({ type: milestoneType(milestone.type), time, day });
  }
  if (edition && /^\d{4}-\d{2}-\d{2}$/.test(String(edition.start || ""))) {
    const end = /^\d{4}-\d{2}-\d{2}$/.test(String(edition.end || "")) ? edition.end : edition.start;
    // The event counts as upcoming until its last day is over.
    moments.push({ type: "conference", time: new Date(`${end}T23:59:59`).getTime(), day: edition.start });
  }
  return moments.sort((a, b) => a.time - b.time);
}

/**
 * Day the calendar should show for an edition.
 *
 * Parameters
 * ----------
 * edition
 *     Edition summary.
 * now
 *     The current moment.
 * types
 *     Types drawn on the calendar, empty for all. Dates of other types are
 *     used only when the edition has none of these.
 *
 * Returns
 * -------
 * ``{ day, type }`` for the next date that is not over, else for the last
 * date, or ``null`` when the edition has no date.
 */
export function jumpTarget(edition, now = new Date(), types = []) {
  const all = datedMoments(edition);
  const drawn = types.length ? all.filter((moment) => types.includes(moment.type)) : all;
  const moments = drawn.length ? drawn : all;
  if (!moments.length) return null;
  const next = moments.find((moment) => moment.time >= now.getTime()) || moments[moments.length - 1];
  return { day: next.day, type: next.type };
}

/**
 * The day to show when an edition is picked in the search: the first day
 * of the event, else its next deadline, else its next date of any kind.
 *
 * Parameters
 * ----------
 * edition
 *     Edition summary.
 * now
 *     The current moment.
 * types
 *     Milestone types drawn on the calendar, or empty for all.
 *
 * Returns
 * -------
 * Day as ``YYYY-MM-DD``, or an empty string when the edition has no date.
 */
export function searchTarget(edition, now = new Date(), types = []) {
  if (!edition) return "";
  if (edition.start) return edition.start;
  const deadlines = types.length ? types.filter((type) => DEADLINE_TYPES.includes(type)) : DEADLINE_TYPES;
  const next = jumpTarget(edition, now, deadlines.length ? deadlines : types);
  return next ? next.day : "";
}

/**
 * What a search row says about the dates of an edition.
 *
 * Parameters
 * ----------
 * edition
 *     Edition summary.
 * now
 *     The current moment.
 *
 * Returns
 * -------
 * ``{ kind: "deadline", at }`` for the next submission deadline,
 * ``{ kind: "upcoming" }`` when only the event itself is ahead,
 * ``{ kind: "past" }`` when the event is over, and ``{ kind: "none" }`` with
 * no date at all.
 */
export function dateSummary(edition, now = new Date()) {
  const deadline = submissionDates(edition)
    .filter((date) => date.getTime() >= now.getTime())
    .sort((a, b) => a - b)[0];
  if (deadline) return { kind: "deadline", at: deadline };
  if (!edition || !edition.start) return { kind: "none" };
  const end = edition.end && edition.end >= edition.start ? edition.end : edition.start;
  return { kind: new Date(`${end}T23:59:59`).getTime() >= now.getTime() ? "upcoming" : "past" };
}

/**
 * The soonest abstract or submission deadline of each edition.
 *
 * Parameters
 * ----------
 * editions
 *     List of edition summaries, usually the filtered ones.
 * now
 *     The current moment.
 * limit
 *     How many rows to keep.
 *
 * Returns
 * -------
 * A list of ``{ edition, type, at, day }`` sorted by time, one row per
 * edition, at most ``limit`` rows.
 */
export function upcomingDeadlines(editions, now = new Date(), limit = 6) {
  const rows = [];
  const from = now.getTime();
  for (const edition of editions || []) {
    let best = null;
    for (const milestone of milestonesOf(edition)) {
      if (!milestone.at || milestone.status === "tbd" || !DEADLINE_TYPES.includes(milestone.type)) continue;
      const at = new Date(milestone.at);
      const time = at.getTime();
      if (Number.isNaN(time) || time < from) continue;
      if (!best || time < best.at.getTime()) best = { edition, type: milestone.type, at, day: localDay(milestone.at) };
    }
    if (best) rows.push(best);
  }
  rows.sort((a, b) => a.at - b.at || String(a.edition.acronym).localeCompare(String(b.edition.acronym)));
  return rows.slice(0, limit);
}

/**
 * Whole days from one moment to a later one, counted on the local calendar.
 *
 * Parameters
 * ----------
 * at
 *     The later moment.
 * now
 *     The current moment.
 *
 * Returns
 * -------
 * 0 for today, 1 for tomorrow and so on.
 */
export function daysUntil(at, now = new Date()) {
  const start = new Date(now.getFullYear(), now.getMonth(), now.getDate());
  const end = new Date(at.getFullYear(), at.getMonth(), at.getDate());
  return Math.round((end - start) / 86400000);
}

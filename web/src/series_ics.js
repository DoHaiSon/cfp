/**
 * One .ics calendar per conference series, built at build time. Pure
 * functions, no Node, DOM or JSON imports, so tests can call them directly.
 */

import { calendarItems } from "./calendar_items.js";
import { buildIcs } from "./ics.js";

export const SERIES_REFRESH_HOURS = 12;
export const APP_NAME = "Calls For Papers Tracker";

const SAFE_SERIES_ID = /^[A-Za-z0-9][A-Za-z0-9._-]*$/;

/**
 * Whether a series id can be used as a file name and in a link as is.
 *
 * Parameters
 * ----------
 * seriesId
 *     The series id from the data.
 *
 * Returns
 * -------
 * ``true`` for ids of letters, digits, dot, dash and underscore that start
 * with a letter or digit and are at most 100 characters long.
 */
export function isSafeSeriesId(seriesId) {
  return typeof seriesId === "string" && seriesId.length <= 100 && SAFE_SERIES_ID.test(seriesId);
}

/**
 * Milestone type names from a locale file.
 *
 * Parameters
 * ----------
 * messages
 *     The parsed locale messages, with keys such as ``type.submission``.
 *
 * Returns
 * -------
 * An object from type (and ``deadline``) to its name.
 */
export function typeLabelsFrom(messages) {
  const labels = {};
  for (const [key, value] of Object.entries(messages || {})) {
    if (key.startsWith("type.") && typeof value === "string") labels[key.slice(5)] = value;
  }
  return labels;
}

/**
 * Milestones of an edition, read from its tracks.
 *
 * Parameters
 * ----------
 * edition
 *     Edition detail with ``tracks[].milestones``, or a summary with only a
 *     flat ``milestones`` list.
 *
 * Returns
 * -------
 * A list of milestones, each with ``track`` set. The flat list is used when
 * the edition has no tracks with milestones.
 */
export function editionMilestones(edition) {
  const result = [];
  const tracks = Array.isArray(edition && edition.tracks) ? edition.tracks.filter(Boolean) : [];
  for (const track of tracks) {
    for (const milestone of Array.isArray(track.milestones) ? track.milestones : []) {
      if (milestone) result.push({ ...milestone, track: milestone.track || track.id || "main" });
    }
  }
  if (result.length) return result;
  const flat = Array.isArray(edition && edition.milestones) ? edition.milestones : [];
  return flat.filter(Boolean).map((milestone) => ({ ...milestone, track: milestone.track || "main" }));
}

/**
 * Calendar name of a series, such as ``ICASSP · Calls For Papers Tracker``.
 *
 * Parameters
 * ----------
 * seriesId
 *     The series id.
 * editions
 *     Editions of the series, newest last.
 *
 * Returns
 * -------
 * The acronym of the newest edition that has one, or the series id, followed
 * by the site name.
 */
export function seriesCalendarName(seriesId, editions) {
  let acronym = "";
  for (const edition of editions) {
    const text = String(edition.acronym ?? "").trim();
    if (text) acronym = text;
  }
  return `${acronym || seriesId} · ${APP_NAME}`;
}

function compareEditions(a, b) {
  const yearA = Number(a.year) || 0;
  const yearB = Number(b.year) || 0;
  if (yearA !== yearB) return yearA - yearB;
  return String(a.id).localeCompare(String(b.id));
}

function compareItems(a, b) {
  if (a.start !== b.start) return a.start < b.start ? -1 : 1;
  if (a.uid !== b.uid) return a.uid < b.uid ? -1 : 1;
  return a.title < b.title ? -1 : a.title > b.title ? 1 : 0;
}

/**
 * Give items that share a UID a number, so every UID in a file is unique.
 *
 * Parameters
 * ----------
 * items
 *     Calendar items, already in their final order.
 *
 * Returns
 * -------
 * The items, with the second and later of a UID renamed ``<uid>-2`` and so
 * on, before the ``@`` part. The first keeps its UID unchanged.
 */
export function uniqueUids(items) {
  const seen = new Map();
  return items.map((item) => {
    const count = (seen.get(item.uid) || 0) + 1;
    seen.set(item.uid, count);
    if (count === 1) return item;
    const at = item.uid.lastIndexOf("@");
    const uid = at > 0 ? `${item.uid.slice(0, at)}-${count}${item.uid.slice(at)}` : `${item.uid}-${count}`;
    return { ...item, uid };
  });
}

/**
 * Calendar items of every edition of one series.
 *
 * Parameters
 * ----------
 * editions
 *     Editions of the series.
 * options
 *     Options for ``calendarItems``: ``labels``, ``siteUrl``,
 *     ``countryName`` and ``locale``.
 *
 * Returns
 * -------
 * Items in order of time, then UID. Each edition gives one all day item for
 * its event days and one item for every milestone that has a time and is not
 * ``tbd``.
 */
export function seriesItems(editions, options = {}) {
  const items = [];
  for (const edition of editions) {
    const milestones = [{ type: "conference", track: "main" }, ...editionMilestones(edition)];
    items.push(...calendarItems(edition, milestones, options));
  }
  return uniqueUids(items.sort(compareItems));
}

/**
 * One .ics calendar for every series.
 *
 * Parameters
 * ----------
 * editions
 *     Edition records (details, or summaries when there is no detail).
 *     Editions without a ``series_id`` are left out.
 * options
 *     Object with ``labels`` (milestone type to name, plus ``deadline``),
 *     ``siteUrl`` (address of the site, for the link back), ``stamp`` (ISO
 *     time written as ``DTSTAMP``, use the index's ``generated_at`` so every
 *     build gives the same text), ``countryName`` and ``locale``.
 *
 * Returns
 * -------
 * A ``Map`` from series id to the .ics text, in order of series id. Each
 * calendar asks subscribers to reload every ``SERIES_REFRESH_HOURS`` hours.
 */
export function seriesCalendars(editions, options = {}) {
  const groups = new Map();
  for (const edition of editions || []) {
    if (!edition || typeof edition.series_id !== "string" || !edition.series_id) continue;
    if (!groups.has(edition.series_id)) groups.set(edition.series_id, []);
    groups.get(edition.series_id).push(edition);
  }
  const itemOptions = {
    labels: options.labels || {},
    siteUrl: options.siteUrl || "",
    countryName: options.countryName,
    locale: options.locale || "en",
  };
  const result = new Map();
  for (const seriesId of [...groups.keys()].sort()) {
    const list = groups.get(seriesId).slice().sort(compareEditions);
    const text = buildIcs(seriesItems(list, itemOptions), {
      name: seriesCalendarName(seriesId, list),
      stamp: options.stamp,
      refreshHours: SERIES_REFRESH_HOURS,
    });
    result.set(seriesId, text);
  }
  return result;
}

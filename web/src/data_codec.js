/**
 * Compact form of edition summaries in the split public data.
 *
 * The site build (scripts/build_chunks.js) writes the editions of
 * ``index.json`` in a short form, and the site turns them back into the
 * summaries the rest of the code reads. Short keys and the dropped defaults
 * make the files smaller. :func:`decodeEdition` gives back the same fields
 * as ``index.json`` had, except the fields left out on purpose and the
 * ``null`` ones. Every milestone gets ``at``, ``type`` and ``status``
 * (``null`` when missing), ``track`` and ``extended_count`` (``main`` and
 * ``0`` when the source had none).
 *
 * This file has no imports, so the build script can use it in Node.
 */

/** Long name of each short key. */
const KEYS = {
  i: "id",
  a: "acronym",
  y: "year",
  s: "series_id",
  k: "kind",
  n: "name",
  c: "city",
  C: "country",
  t: "topics",
  p: "publisher",
  f: "flags",
  b: "start",
  e: "end",
  r: "rank_latest",
  m: "milestones",
  h: "homepage",
  P: "parent_id",
  v: "venues",
};
const SHORT = Object.fromEntries(Object.entries(KEYS).map(([short, long]) => [long, short]));

/** Fields kept as ``[value, status, method]``. */
const WRAPPED = new Set(["country", "topics", "kind", "publisher"]);

/**
 * Fields the calendar chunks leave out: only the detail panel and search
 * show them, and both load them on their own.
 */
export const CALENDAR_DROP = ["name", "homepage", "parent_id"];

/** Fields the search index leaves out. */
export const SEARCH_DROP = ["homepage"];

const MILESTONE_MAIN = ["at", "type", "status"];

/**
 * Whether a value is a ``{value, status, method}`` field object.
 *
 * Parameters
 * ----------
 * field
 *     Any value.
 *
 * Returns
 * -------
 * True for a plain object whose keys are only those three.
 */
function isWrapped(field) {
  if (!field || typeof field !== "object" || Array.isArray(field)) return false;
  const keys = Object.keys(field);
  return keys.length > 0 && keys.every((key) => key === "value" || key === "status" || key === "method");
}

/**
 * Short form of one milestone.
 *
 * Parameters
 * ----------
 * milestone
 *     Milestone as in ``index.json``.
 *
 * Returns
 * -------
 * ``[at, type, status]``, with a fourth item holding the other keys when
 * they say more than the defaults.
 */
function encodeMilestone(milestone) {
  const row = MILESTONE_MAIN.map((key) => (milestone[key] === undefined ? null : milestone[key]));
  const rest = {};
  for (const [key, value] of Object.entries(milestone)) {
    if (MILESTONE_MAIN.includes(key)) continue;
    if (key === "track" && value === "main") continue;
    if (key === "extended_count" && value === 0) continue;
    rest[key] = value;
  }
  if (Object.keys(rest).length) row.push(rest);
  return row;
}

/**
 * Milestone from its short form.
 *
 * Parameters
 * ----------
 * row
 *     Value from :func:`encodeMilestone`.
 *
 * Returns
 * -------
 * The milestone object.
 */
function decodeMilestone(row) {
  const milestone = {};
  MILESTONE_MAIN.forEach((key, index) => {
    milestone[key] = row[index] ?? null;
  });
  return { ...milestone, track: "main", extended_count: 0, ...(row[3] || {}) };
}

/**
 * Short form of an edition summary.
 *
 * Parameters
 * ----------
 * edition
 *     Edition as in ``index.json``.
 * drop
 *     Field names to leave out.
 *
 * Returns
 * -------
 * An object with short keys. Missing and ``null`` fields are left out.
 * Fields this file does not know go under ``x`` unchanged.
 */
export function encodeEdition(edition, drop = []) {
  const row = {};
  const extra = {};
  for (const [key, value] of Object.entries(edition)) {
    if (drop.includes(key) || value === null || value === undefined) continue;
    const short = SHORT[key];
    if (!short) {
      extra[key] = value;
      continue;
    }
    if (key === "milestones" && Array.isArray(value)) {
      row.m = value.filter(Boolean).map(encodeMilestone);
    } else if (key === "rank_latest" && value && typeof value === "object" && !Array.isArray(value)) {
      row.r = [value.source ?? null, value.match ?? null, value.rank ?? null];
    } else if (WRAPPED.has(key) && isWrapped(value)) {
      row[short] = [value.value ?? null, value.status ?? null, value.method ?? null];
    } else if (key === "rank_latest" || (WRAPPED.has(key) && (Array.isArray(value) || (value && typeof value === "object")))) {
      // Could be read as the short form of a field object: keep it apart.
      extra[key] = value;
    } else {
      row[short] = value;
    }
  }
  if (Object.keys(extra).length) row.x = extra;
  return row;
}

/**
 * Edition summary from its short form.
 *
 * Parameters
 * ----------
 * row
 *     Value from :func:`encodeEdition`.
 *
 * Returns
 * -------
 * The summary with the long field names.
 */
export function decodeEdition(row) {
  const edition = {};
  for (const [short, value] of Object.entries(row)) {
    if (short === "x") continue;
    const key = KEYS[short];
    if (!key) continue;
    if (key === "milestones") edition.milestones = Array.isArray(value) ? value.map(decodeMilestone) : [];
    else if (key === "rank_latest") edition.rank_latest = { source: value[0], match: value[1], rank: value[2] };
    else if (WRAPPED.has(key) && Array.isArray(value)) {
      const field = { value: value[0], status: value[1] };
      if (value[2] !== null && value[2] !== undefined) field.method = value[2];
      edition[key] = field;
    } else edition[key] = value;
  }
  if (row.x) Object.assign(edition, row.x);
  return edition;
}

/**
 * Months, as ``YYYY-MM``, in which an edition has something to draw: a
 * dated milestone, or a day of the event itself.
 *
 * Parameters
 * ----------
 * edition
 *     Edition summary.
 *
 * Returns
 * -------
 * A sorted list of months, empty when the edition has no date.
 */
export function monthsOf(edition) {
  const months = new Set();
  const milestones = Array.isArray(edition.milestones) ? edition.milestones : [];
  for (const milestone of milestones) {
    if (milestone && typeof milestone.at === "string" && /^\d{4}-\d{2}/.test(milestone.at)) months.add(milestone.at.slice(0, 7));
  }
  const start = typeof edition.start === "string" && /^\d{4}-\d{2}/.test(edition.start) ? edition.start.slice(0, 7) : "";
  const endText = typeof edition.end === "string" && /^\d{4}-\d{2}/.test(edition.end) ? edition.end.slice(0, 7) : "";
  if (start) {
    const end = endText && endText > start ? endText : start;
    let year = Number(start.slice(0, 4));
    let month = Number(start.slice(5, 7));
    // A wrong end date far away must not add years of months.
    for (let guard = 0; guard < 24; guard += 1) {
      const key = `${String(year).padStart(4, "0")}-${String(month).padStart(2, "0")}`;
      if (key > end) break;
      months.add(key);
      month += 1;
      if (month > 12) {
        month = 1;
        year += 1;
      }
    }
  } else if (endText) months.add(endText);
  return [...months].sort();
}

/**
 * Months from one month to another, both included.
 *
 * Parameters
 * ----------
 * from, to
 *     Months as ``YYYY-MM``.
 *
 * Returns
 * -------
 * The list of months.
 */
export function monthRange(from, to) {
  const result = [];
  let year = Number(from.slice(0, 4));
  let month = Number(from.slice(5, 7));
  while (result.length < 240) {
    const key = `${String(year).padStart(4, "0")}-${String(month).padStart(2, "0")}`;
    if (key > to) break;
    result.push(key);
    month += 1;
    if (month > 12) {
      month = 1;
      year += 1;
    }
  }
  return result;
}

/**
 * Month a number of months away from another.
 *
 * Parameters
 * ----------
 * month
 *     Month as ``YYYY-MM``.
 * step
 *     Months to add, negative to go back.
 *
 * Returns
 * -------
 * The month as ``YYYY-MM``.
 */
export function addMonths(month, step) {
  const index = Number(month.slice(0, 4)) * 12 + Number(month.slice(5, 7)) - 1 + step;
  const year = Math.floor(index / 12);
  return `${String(year).padStart(4, "0")}-${String((index % 12) + 1).padStart(2, "0")}`;
}

/**
 * Small helpers for reading normalized editions safely.
 *
 * The data contract allows every field except ``id``, ``acronym`` and
 * ``year`` to be missing or ``null``, so every read goes through these.
 */

export const MILESTONE_TYPES = [
  "abstract", "submission", "notification", "rebuttal",
  "camera_ready", "registration", "conference", "other",
];

export const FLAGS_HIDDEN_BY_DEFAULT = ["journal", "test_or_mockup", "placeholder_deadline", "untrusted_domain"];

const warnedTypes = new Set();

/**
 * Plain value of a field that may be a ``{value, status, method}`` object.
 *
 * Parameters
 * ----------
 * field
 *     The field as stored, a plain value, an object or ``null``.
 *
 * Returns
 * -------
 * The value, or ``null`` when there is none.
 */
export function valueOf(field) {
  if (field === undefined || field === null) return null;
  if (typeof field === "object" && !Array.isArray(field) && "value" in field) return field.value ?? null;
  return field;
}

/**
 * Venues of an edition held in more than one place.
 *
 * Parameters
 * ----------
 * edition
 *     Edition summary or detail.
 *
 * Returns
 * -------
 * The list of ``{city, country, start, end, role}``, main venue first, or
 * an empty list when the edition has one place.
 */
export function venuesOf(edition) {
  const list = edition && Array.isArray(edition.venues) ? edition.venues.filter((venue) => venue && venue.city) : [];
  return list.length >= 2 ? list : [];
}

/**
 * Status of a normalized field.
 *
 * Parameters
 * ----------
 * field
 *     The field as stored.
 *
 * Returns
 * -------
 * ``resolved``, ``ambiguous`` or ``unknown``. A plain non empty value counts
 * as resolved.
 */
export function statusOf(field) {
  if (field && typeof field === "object" && !Array.isArray(field) && field.status) return field.status;
  const value = valueOf(field);
  return value === null || (Array.isArray(value) && value.length === 0) ? "unknown" : "resolved";
}

/**
 * Milestone type from the contract, or ``other`` for one it does not list.
 *
 * Parameters
 * ----------
 * type
 *     Type as stored in the data.
 *
 * Returns
 * -------
 * One of ``MILESTONE_TYPES``. An unknown type is reported once in the console.
 */
export function milestoneType(type) {
  if (MILESTONE_TYPES.includes(type)) return type;
  if (type && !warnedTypes.has(type)) {
    warnedTypes.add(type);
    console.warn(`Unknown milestone type "${type}" shown as "other"`);
  }
  return "other";
}

/**
 * Milestones of an edition, never ``null``.
 *
 * Parameters
 * ----------
 * edition
 *     Edition summary or detail.
 *
 * Returns
 * -------
 * The list of milestones, empty when there are none.
 */
export function milestonesOf(edition) {
  return Array.isArray(edition && edition.milestones) ? edition.milestones.filter(Boolean) : [];
}

/**
 * Whether an edition is a workshop.
 *
 * Parameters
 * ----------
 * edition
 *     Edition summary.
 *
 * Returns
 * -------
 * ``true`` for a workshop. A missing kind counts as a conference.
 */
export function isWorkshop(edition) {
  return valueOf(edition && edition.kind) === "workshop";
}

/**
 * Short display name such as ``ICASSP 2027``.
 *
 * Parameters
 * ----------
 * edition
 *     Edition summary.
 *
 * Returns
 * -------
 * Acronym and year, or the acronym alone when the year is already in it.
 */
export function shortName(edition) {
  const acronym = String(edition.acronym ?? "").trim();
  const year = edition.year ? String(edition.year) : "";
  if (!year || acronym.includes(year)) return acronym;
  return `${acronym} ${year}`;
}

/**
 * Submission deadlines of an edition that have a date.
 *
 * Parameters
 * ----------
 * edition
 *     Edition summary.
 *
 * Returns
 * -------
 * A list of ``Date`` objects.
 */
export function submissionDates(edition) {
  const result = [];
  for (const milestone of milestonesOf(edition)) {
    if (milestone.type !== "submission" || !milestone.at || milestone.status === "tbd") continue;
    const date = new Date(milestone.at);
    if (!Number.isNaN(date.getTime())) result.push(date);
  }
  return result;
}

/**
 * Next submission deadline after a moment, or the last one when all passed.
 *
 * Parameters
 * ----------
 * edition
 *     Edition summary.
 * now
 *     The moment to compare with.
 *
 * Returns
 * -------
 * A ``Date``, or ``null`` when the edition has no dated submission deadline.
 */
export function nextSubmission(edition, now) {
  const dates = submissionDates(edition).sort((a, b) => a - b);
  if (!dates.length) return null;
  return dates.find((date) => date >= now) || dates[dates.length - 1];
}

/**
 * Name to show for a source of the data.
 *
 * Parameters
 * ----------
 * source
 *     Object with ``source`` (its name) and ``url``, either of them ``null``.
 *
 * Returns
 * -------
 * The name, else the host of the address, else ``null``.
 */
export function sourceName(source) {
  if (!source) return null;
  if (source.source) return String(source.source);
  try {
    return new URL(source.url).hostname || null;
  } catch {
    return null;
  }
}

/**
 * Whether a milestone's own label says more than its type name.
 *
 * Sources often repeat the type ("submission" under Submission), which
 * would read "Submission: submission".
 *
 * Parameters
 * ----------
 * label
 *     The milestone's label from the source, or null.
 * typeName
 *     The shown name of its type.
 *
 * Returns
 * -------
 * True when the label is worth showing next to the type name.
 */
export function extraLabel(label, typeName) {
  if (!label) return false;
  const plain = (text) => String(text || "").toLowerCase().replace(/[^a-z0-9]+/g, " ").trim();
  return plain(label) !== plain(typeName);
}

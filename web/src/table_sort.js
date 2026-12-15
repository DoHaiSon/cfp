/**
 * Sorting for the table view. Pure functions, no DOM.
 */
import { RANK_LEVELS, UNKNOWN, UNRANKED, countryKey, rankBucket, rankFamily, rankIn } from "./filters.js";
import { isWorkshop, milestonesOf, nextSubmission } from "./model.js";

/** Columns of the table, in order. */
export const COLUMNS = ["acronym", "name", "kind", "place", "dates", "deadline", "rank", "extended"];

/**
 * Most extensions on any milestone of an edition.
 *
 * Parameters
 * ----------
 * edition
 *     Edition summary.
 *
 * Returns
 * -------
 * The count, 0 when none.
 */
export function extensionsOf(edition) {
  return milestonesOf(edition).reduce((most, milestone) => Math.max(most, milestone.extended_count || 0), 0);
}

/**
 * Value of one column, made comparable.
 *
 * Parameters
 * ----------
 * edition
 *     Edition summary.
 * column
 *     Column name.
 * context
 *     Object with ``rankSource``, ``rankings``, ``now`` and ``countryName``.
 *
 * Returns
 * -------
 * A number or a string. Missing values give ``null``.
 */
export function sortValue(edition, column, context) {
  switch (column) {
    case "acronym":
      return `${edition.acronym ?? ""} ${edition.year ?? ""}`.toLowerCase();
    case "name":
      return String(edition.name ?? "").toLowerCase() || null;
    case "kind":
      return isWorkshop(edition) ? "workshop" : "conference";
    case "place": {
      const country = countryKey(edition);
      const name = context.countryName ? context.countryName(country) : country;
      return `${name} ${edition.city ?? ""}`.toLowerCase();
    }
    case "dates":
      return edition.start || null;
    case "deadline": {
      const date = nextSubmission(edition, context.now || new Date());
      return date ? date.getTime() : null;
    }
    case "rank": {
      const rank = rankIn(edition, context.rankSource, context.rankings);
      const family = rankFamily(context.rankSource, context.rankings);
      const bucket = rankBucket(rank, family);
      if (bucket === UNKNOWN) return null;
      // Keys are text, so letter levels, other scales (A1, B2 …) and
      // unranked compare in one order.
      const at = RANK_LEVELS.indexOf(bucket);
      if (at >= 0) return `0${at}`;
      return bucket === UNRANKED ? "9" : `1${bucket}`;
    }
    case "extended":
      return extensionsOf(edition);
    default:
      return null;
  }
}

/**
 * Sort editions by a column.
 *
 * Parameters
 * ----------
 * editions
 *     List of edition summaries.
 * column
 *     Column name.
 * direction
 *     ``asc`` or ``desc``.
 * context
 *     As for ``sortValue``.
 *
 * Returns
 * -------
 * A new sorted list. Missing values go last in both directions, ties keep
 * the order of the next submission deadline.
 */
export function sortEditions(editions, column, direction, context) {
  const sign = direction === "desc" ? -1 : 1;
  const keyed = editions.map((edition) => ({
    edition,
    value: sortValue(edition, column, context),
    tie: sortValue(edition, "deadline", context),
  }));
  keyed.sort((a, b) => {
    if (a.value === null && b.value !== null) return 1;
    if (b.value === null && a.value !== null) return -1;
    if (a.value !== null && b.value !== null && a.value !== b.value) {
      return (a.value < b.value ? -1 : 1) * sign;
    }
    if (a.tie === null) return b.tie === null ? 0 : 1;
    if (b.tie === null) return -1;
    return a.tie - b.tie;
  });
  return keyed.map((entry) => entry.edition);
}

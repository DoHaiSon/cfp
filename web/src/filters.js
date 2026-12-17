/**
 * Filtering of editions. Pure functions only, no DOM.
 *
 * A filter state is a plain object made by :func:`defaultFilters`. Lists that
 * are empty do not filter. The special value ``unknown`` selects editions
 * whose field could not be determined, so they can still be found.
 *
 * Two switches are on or off by default rather than empty: ``rankedOnly``
 * (on) keeps the editions that hold a rank in a loaded table, and
 * ``allMilestones`` (off) adds notification, camera ready and the other
 * dates to the deadlines and event days drawn on the calendar.
 */

import { continentOf } from "./continents.js";
import { FLAGS_HIDDEN_BY_DEFAULT, isWorkshop, milestonesOf, statusOf, submissionDates, valueOf, venuesOf } from "./model.js";
import { makeQueryTest } from "./search.js";

// Kept here so older imports of foldText from filters.js still work.
export { foldText } from "./search.js";

export const UNKNOWN = "unknown";
export const UNRANKED = "unranked";
export const ONLINE = "ONLINE";
export const RANK_LEVELS = ["A*", "A", "B", "C"];

/**
 * Filter state with nothing selected.
 *
 * Parameters
 * ----------
 * rankSource
 *     Ranking source the rank filter starts on, usually the latest ICORE.
 *
 * Returns
 * -------
 * A new filter state.
 */
export function defaultFilters(rankSource = null) {
  return {
    q: "",
    rankSource,
    ranks: [],
    topics: [],
    countries: [],
    continents: [],
    kinds: [],
    types: [],
    publishers: [],
    from: "",
    to: "",
    open: false,
    extended: false,
    hideFlagged: true,
    rankedOnly: true,
    allMilestones: false,
  };
}

/**
 * Milestone types drawn on the calendar unless all milestones are asked
 * for: the deadlines a researcher plans around and the event days.
 */
export const DEFAULT_MILESTONE_TYPES = ["abstract", "submission", "conference"];

/**
 * Milestone types to draw for a filter state.
 *
 * Parameters
 * ----------
 * state
 *     Filter state.
 *
 * Returns
 * -------
 * A list of types, empty for every type.
 */
export function shownTypes(state) {
  return state && state.allMilestones ? [] : [...DEFAULT_MILESTONE_TYPES];
}

/** Families whose tables use the CORE letter scale. */
export const LETTER_FAMILIES = ["CORE", "ERA"];

/**
 * Families whose tables give a number per research field, not a tier.
 *
 * Microsoft Academic Search (MSAR) rated each conference inside its field,
 * so 47 in one field says nothing about 47 in another. These numbers are
 * shown as "Field rating 47" in the detail view and are left out of the rank
 * filter, the rank pills and the header badge.
 */
export const RATING_FAMILIES = ["MSAR"];

/**
 * Whether a family's table gives field ratings instead of a tier.
 *
 * Parameters
 * ----------
 * family
 *     Family name such as ``MSAR``, or ``null``.
 *
 * Returns
 * -------
 * ``true`` for the families in ``RATING_FAMILIES``.
 */
export function isRatingFamily(family) {
  return RATING_FAMILIES.includes(String(family || ""));
}

/**
 * Ranking sources that rank by tier, for the rank filter and the pills.
 *
 * Parameters
 * ----------
 * sources
 *     ``{ id, family }`` source entries.
 *
 * Returns
 * -------
 * The same list without field rating tables.
 */
export function tierSources(sources) {
  return (sources || []).filter((source) => source && !isRatingFamily(source.family));
}

const UNRANKED_RE = /^(unranked|not ranked|n\/a|-+)$|^(national|regional)\b/i;

/**
 * Family of a ranking source, such as ``CORE``, ``ERA`` or ``Qualis``.
 *
 * Parameters
 * ----------
 * source
 *     Source id such as ``ICORE2026``.
 * rankings
 *     Content of ``rankings.json``, or ``null``.
 *
 * Returns
 * -------
 * The family named in ``rankings.json``. Without one, ``CORE`` for ids that
 * look like CORE or ERA tables, else ``null``.
 */
export function rankFamily(source, rankings) {
  const list = rankings && Array.isArray(rankings.sources) ? rankings.sources : [];
  const entry = list.find((item) => item && item.id === source);
  if (entry && entry.family) return String(entry.family);
  if (/^(I?CORE|ERA)\d*/i.test(String(source || ""))) return "CORE";
  return null;
}

/**
 * Whether a family ranks on the A*, A, B, C letter scale.
 *
 * Parameters
 * ----------
 * family
 *     Family name, or ``null`` when not known.
 *
 * Returns
 * -------
 * ``true`` for CORE, ERA and unknown families.
 */
export function usesLetterScale(family) {
  return !family || LETTER_FAMILIES.includes(String(family).toUpperCase());
}

/**
 * Rank bucket of a rank as written in a table.
 *
 * Parameters
 * ----------
 * rank
 *     Rank text such as ``A*``, ``B2`` or ``Unranked``, or ``null``.
 * family
 *     Family of the table the rank comes from. CORE, ERA and unknown
 *     families keep only ``RANK_LEVELS``. Other families keep their own
 *     scale, such as ``A1`` or ``B5`` for Qualis.
 *
 * Returns
 * -------
 * The rank in upper case, ``unranked`` for text that is no rank on the
 * scale (``Unranked``, ``National: France``) and ``unknown`` when there is
 * no rank.
 */
export function rankBucket(rank, family = null) {
  if (rank === null || rank === undefined || String(rank).trim() === "") return UNKNOWN;
  const text = String(rank).trim().replace(/\s+/g, " ").toUpperCase();
  if (usesLetterScale(family)) return RANK_LEVELS.includes(text) ? text : UNRANKED;
  return UNRANKED_RE.test(text) ? UNRANKED : text;
}

/**
 * Compare two rank buckets of one family, best first.
 *
 * Parameters
 * ----------
 * a, b
 *     Values from :func:`rankBucket`.
 * family
 *     Family of the table.
 *
 * Returns
 * -------
 * A number for ``Array.prototype.sort``. Letter scales follow
 * ``RANK_LEVELS``, other scales compare as text with numbers in natural
 * order (A1, A2, B1 … B5, C), and ``unranked`` then ``unknown`` come last.
 */
export function compareRanks(a, b, family = null) {
  const tail = (value) => (value === UNRANKED ? 1 : value === UNKNOWN ? 2 : 0);
  if (tail(a) || tail(b)) return tail(a) - tail(b);
  if (usesLetterScale(family)) {
    const at = (value) => {
      const index = RANK_LEVELS.indexOf(value);
      return index < 0 ? RANK_LEVELS.length : index;
    };
    return at(a) - at(b) || String(a).localeCompare(String(b));
  }
  return String(a).localeCompare(String(b), "en", { numeric: true, sensitivity: "base" });
}

/**
 * Values the rank filter offers for one source, from the ranks in the data.
 *
 * Parameters
 * ----------
 * editions
 *     List of edition summaries.
 * source
 *     Source id.
 * rankings
 *     Content of ``rankings.json``, or ``null``.
 *
 * Returns
 * -------
 * A list of ``{ value, count }`` in scale order. CORE and ERA always offer
 * A*, A, B and C, even with no edition. ``unranked`` and ``unknown`` close
 * the list.
 */
export function rankValues(editions, source, rankings) {
  const family = rankFamily(source, rankings);
  const counts = new Map();
  if (usesLetterScale(family)) for (const level of RANK_LEVELS) counts.set(level, 0);
  counts.set(UNRANKED, 0);
  counts.set(UNKNOWN, 0);
  for (const edition of editions || []) {
    const value = rankBucket(rankIn(edition, source, rankings), family);
    counts.set(value, (counts.get(value) || 0) + 1);
  }
  return [...counts]
    .map(([value, count]) => ({ value, count }))
    .sort((a, b) => compareRanks(a.value, b.value, family));
}

/**
 * Rank of an edition in one ranking source.
 *
 * Parameters
 * ----------
 * edition
 *     Edition summary.
 * source
 *     Source id such as ``ICORE2026``.
 * rankings
 *     Content of ``rankings.json``, or ``null``.
 *
 * Returns
 * -------
 * The rank text, or ``null`` when the series is not matched in that source.
 */
export function rankIn(edition, source, rankings) {
  const latest = edition.rank_latest;
  if (latest && latest.source === source && latest.match !== "none") return latest.rank ?? null;
  const series = rankings && rankings.series && rankings.series[edition.series_id];
  const entry = series && series.ranks && series.ranks[source];
  if (!entry || entry.match === "none") return null;
  return entry.rank ?? null;
}

/**
 * Whether an edition holds a rank in any loaded ranking table.
 *
 * Parameters
 * ----------
 * edition
 *     Edition summary.
 * rankings
 *     Content of ``rankings.json``, or ``null``.
 *
 * Returns
 * -------
 * ``true`` when ``rank_latest`` or a loaded table gives a rank on its
 * scale: A*, A, B or C for CORE and ERA, the table's own ranks for other
 * families. Unranked, national and missing ranks do not count.
 */
export function isRanked(edition, rankings) {
  const ranked = (rank, source) => {
    const bucket = rankBucket(rank, rankFamily(source, rankings));
    return bucket !== UNKNOWN && bucket !== UNRANKED;
  };
  const latest = edition.rank_latest;
  if (latest && latest.match !== "none" && ranked(latest.rank, latest.source)) return true;
  const series = rankings && rankings.series && rankings.series[edition.series_id];
  if (!series || !series.ranks) return false;
  const sources = rankings && Array.isArray(rankings.sources) ? rankings.sources : [];
  const notLoaded = new Set(sources.filter((source) => source && source.loaded === false).map((source) => source.id));
  for (const [source, entry] of Object.entries(series.ranks)) {
    if (notLoaded.has(source) || !entry || entry.match === "none") continue;
    if (ranked(entry.rank, source)) return true;
  }
  return false;
}

/**
 * Country code of an edition, ``ONLINE`` or ``unknown``.
 *
 * Parameters
 * ----------
 * edition
 *     Edition summary.
 *
 * Returns
 * -------
 * The value used by the country filter.
 */
export function countryKey(edition) {
  if (statusOf(edition.country) !== "resolved") return UNKNOWN;
  return valueOf(edition.country) || UNKNOWN;
}

/**
 * Country codes of every place of an edition.
 *
 * An edition held in more than one place has the country of each venue, so
 * that it shows under any of them.
 *
 * Parameters
 * ----------
 * edition
 *     Edition summary.
 *
 * Returns
 * -------
 * A list of distinct values of :func:`countryKey`, the main one first.
 */
export function countryKeys(edition) {
  const keys = [countryKey(edition)];
  for (const venue of venuesOf(edition)) {
    if (typeof venue.country === "string" && /^[A-Z]{2}$/.test(venue.country)) keys.push(venue.country);
  }
  const known = keys.filter((key) => key !== UNKNOWN);
  return known.length ? [...new Set(known)] : [UNKNOWN];
}

/**
 * Topic ids of an edition.
 *
 * Parameters
 * ----------
 * edition
 *     Edition summary.
 *
 * Returns
 * -------
 * A list of topic ids, empty when none is known.
 */
export function topicsOf(edition) {
  const value = valueOf(edition.topics);
  return Array.isArray(value) ? value : [];
}

/**
 * Publisher name of an edition, or ``unknown``.
 *
 * Parameters
 * ----------
 * edition
 *     Edition summary.
 *
 * Returns
 * -------
 * The value used by the publisher filter.
 */
export function publisherKey(edition) {
  return valueOf(edition.publisher) || UNKNOWN;
}

/**
 * Each publisher of an edition. An event held by two societies keeps both
 * in one value, "IEEE/ACM", so it passes a filter on either.
 *
 * Parameters
 * ----------
 * edition
 *     Edition summary.
 *
 * Returns
 * -------
 * A list of publisher names, or ``[unknown]``.
 */
export function publisherKeys(edition) {
  const value = valueOf(edition.publisher);
  if (!value) return [UNKNOWN];
  return String(value).split("/").map((part) => part.trim()).filter(Boolean);
}

function localDayStart(day) {
  const date = new Date(`${day}T00:00:00`);
  return Number.isNaN(date.getTime()) ? null : date;
}

function localDayEnd(day) {
  const date = new Date(`${day}T23:59:59.999`);
  return Number.isNaN(date.getTime()) ? null : date;
}

/**
 * Build the test for one filter state, so it is prepared once per run.
 *
 * Parameters
 * ----------
 * state
 *     Filter state.
 * context
 *     Object with ``rankings`` (content of ``rankings.json``) and ``now``.
 *
 * Returns
 * -------
 * A function that takes an edition and says whether it passes.
 */
export function makeMatcher(state, context = {}) {
  const now = context.now || new Date();
  const rankings = context.rankings || null;
  // Same word rules as the search box (search.js), so both agree.
  const queryTest = makeQueryTest(state.q);
  const ranks = new Set(state.ranks || []);
  const family = rankFamily(state.rankSource, rankings);
  const topics = new Set(state.topics || []);
  const countries = new Set(state.countries || []);
  const continents = new Set(state.continents || []);
  const kinds = new Set(state.kinds || []);
  const publishers = new Set(state.publishers || []);
  const from = state.from ? localDayStart(state.from) : null;
  const to = state.to ? localDayEnd(state.to) : null;
  const hidden = new Set(FLAGS_HIDDEN_BY_DEFAULT);

  return (edition) => {
    if (state.hideFlagged && Array.isArray(edition.flags) && edition.flags.some((flag) => hidden.has(flag))) return false;
    if (state.rankedOnly && !isRanked(edition, rankings)) return false;
    if (queryTest && !queryTest(edition)) return false;
    if (kinds.size && !kinds.has(isWorkshop(edition) ? "workshop" : "conference")) return false;
    if (ranks.size && !ranks.has(rankBucket(rankIn(edition, state.rankSource, rankings), family))) return false;
    if (topics.size) {
      const own = topicsOf(edition);
      if (own.length === 0 ? !topics.has(UNKNOWN) : !own.some((topic) => topics.has(topic))) return false;
    }
    if (countries.size || continents.size) {
      const keys = countryKeys(edition);
      if (countries.size && !keys.some((key) => countries.has(key))) return false;
      if (continents.size) {
        const continentOfKey = (key) => (key === UNKNOWN ? UNKNOWN : key === ONLINE ? ONLINE : continentOf(key) || UNKNOWN);
        if (!keys.some((key) => continents.has(continentOfKey(key)))) return false;
      }
    }
    if (publishers.size && !publisherKeys(edition).some((key) => publishers.has(key))) return false;
    if (from || to || state.open) {
      const deadlines = submissionDates(edition);
      if (state.open && !deadlines.some((date) => date >= now)) return false;
      if ((from || to) && !deadlines.some((date) => (!from || date >= from) && (!to || date <= to))) return false;
    }
    if (state.extended && !milestonesOf(edition).some((milestone) => (milestone.extended_count || 0) > 0)) return false;
    return true;
  };
}

/**
 * Editions that pass every filter.
 *
 * Parameters
 * ----------
 * editions
 *     List of edition summaries.
 * state
 *     Filter state.
 * context
 *     Object with ``rankings`` and ``now``.
 *
 * Returns
 * -------
 * A new list, in the same order.
 */
export function applyFilters(editions, state, context = {}) {
  const matches = makeMatcher(state, context);
  return editions.filter(matches);
}

/**
 * Filter state whose ranking source is one the site can offer.
 *
 * Parameters
 * ----------
 * state
 *     Filter state, often read from a link.
 * sourceIds
 *     Ids of the loaded ranking sources.
 * fallback
 *     Source to use instead of one that is not loaded.
 *
 * Returns
 * -------
 * The same state, or a copy with ``rankSource`` set to ``fallback``. When no
 * source is loaded the state is kept, so ``rank_latest`` can still match.
 */
export function withKnownRankSource(state, sourceIds, fallback) {
  if (!sourceIds.length || sourceIds.includes(state.rankSource)) return state;
  return { ...state, rankSource: fallback };
}

/**
 * Number of filters that differ from the default state.
 *
 * Parameters
 * ----------
 * state
 *     Filter state.
 *
 * Returns
 * -------
 * The count, used to show whether anything is filtered.
 */
export function activeFilterCount(state) {
  let count = 0;
  if (state.q.trim()) count += 1;
  for (const key of ["ranks", "topics", "countries", "continents", "kinds", "types", "publishers"]) {
    if (state[key].length) count += 1;
  }
  if (state.from || state.to) count += 1;
  if (state.open) count += 1;
  if (state.extended) count += 1;
  if (!state.hideFlagged) count += 1;
  if (state.rankedOnly === false) count += 1;
  if (state.allMilestones) count += 1;
  return count;
}

/**
 * Values present in the data for a filter, with how many editions have each.
 *
 * Parameters
 * ----------
 * editions
 *     List of edition summaries.
 * keyOf
 *     Function that returns one key or a list of keys for an edition.
 *
 * Returns
 * -------
 * A ``Map`` from key to count.
 */
export function countValues(editions, keyOf) {
  const counts = new Map();
  for (const edition of editions) {
    let keys = keyOf(edition);
    if (!Array.isArray(keys)) keys = [keys];
    if (keys.length === 0) keys = [UNKNOWN];
    for (const key of keys) counts.set(key, (counts.get(key) || 0) + 1);
  }
  return counts;
}

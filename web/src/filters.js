/**
 * Filtering of editions. Pure functions only, no DOM.
 *
 * A filter state is a plain object made by :func:`defaultFilters`. Lists that
 * are empty do not filter. The special value ``unknown`` selects editions
 * whose field could not be determined, so they can still be found.
 */

import { continentOf } from "./continents.js";
import { FLAGS_HIDDEN_BY_DEFAULT, isWorkshop, milestonesOf, statusOf, submissionDates, valueOf } from "./model.js";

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
  };
}

/**
 * Lower case text without accents, for search.
 *
 * Parameters
 * ----------
 * text
 *     Any text.
 *
 * Returns
 * -------
 * The folded text, so "Hội nghị" and "hoi nghi" compare equal.
 */
export function foldText(text) {
  return String(text ?? "")
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .replace(/đ/g, "d")
    .replace(/Đ/g, "D")
    .toLowerCase();
}

/**
 * Rank bucket of a rank as written in a table.
 *
 * Parameters
 * ----------
 * rank
 *     Rank text such as ``A*`` or ``Unranked``, or ``null``.
 *
 * Returns
 * -------
 * One of ``RANK_LEVELS``, ``unranked`` for any other text and ``unknown``
 * when there is no rank.
 */
export function rankBucket(rank) {
  if (rank === null || rank === undefined || rank === "") return UNKNOWN;
  const text = String(rank).trim().toUpperCase();
  return RANK_LEVELS.includes(text) ? text : UNRANKED;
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

const searchCache = new WeakMap();

function searchText(edition) {
  let text = searchCache.get(edition);
  if (text === undefined) {
    text = foldText(`${edition.acronym ?? ""} ${edition.year ?? ""} ${edition.name ?? ""} ${edition.city ?? ""}`);
    searchCache.set(edition, text);
  }
  return text;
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
  const words = foldText(state.q).split(/\s+/).filter(Boolean);
  const ranks = new Set(state.ranks || []);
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
    if (words.length) {
      const text = searchText(edition);
      if (!words.every((word) => text.includes(word))) return false;
    }
    if (kinds.size && !kinds.has(isWorkshop(edition) ? "workshop" : "conference")) return false;
    if (ranks.size && !ranks.has(rankBucket(rankIn(edition, state.rankSource, rankings)))) return false;
    if (topics.size) {
      const own = topicsOf(edition);
      if (own.length === 0 ? !topics.has(UNKNOWN) : !own.some((topic) => topics.has(topic))) return false;
    }
    if (countries.size || continents.size) {
      const country = countryKey(edition);
      if (countries.size && !countries.has(country)) return false;
      if (continents.size) {
        const continent = country === UNKNOWN ? UNKNOWN : country === ONLINE ? ONLINE : continentOf(country) || UNKNOWN;
        if (!continents.has(continent)) return false;
      }
    }
    if (publishers.size && !publishers.has(publisherKey(edition))) return false;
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

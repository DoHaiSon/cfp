/**
 * Search over conference editions and the catalog of ranked conferences.
 * Pure functions only, no DOM.
 *
 * :func:`buildSearchIndex` folds and splits every searchable field once, so
 * :func:`search` only compares short words while the user types. The same
 * word rules back :func:`makeQueryTest`, which the calendar filter uses, so
 * the calendar and the result list always agree on what matches.
 *
 * Matching rules
 * --------------
 * - Case, accents and punctuation are ignored ("Hà Nội" equals "ha noi").
 * - The words ``ieee``, ``acm``, ``ifip``, ``international``, ``conference``,
 *   ``on`` and ``the`` and ordinals such as ``8th`` are dropped from the query.
 * - A 4-digit year in the query keeps editions of that year only. A query
 *   made of years only matches nothing.
 * - Every other query word must match somewhere (AND), and the score of an
 *   edition is the sum of its words' best scores. Tiers, best first: exact
 *   acronym, acronym prefix, word prefix in the name, substring (3 or more
 *   letters), and one typo (two for words of 8 or more letters, from 4) in an
 *   acronym or a name word.
 */

import { isWorkshop, statusOf, submissionDates, valueOf, venuesOf } from "./model.js";

/** Query words that are dropped because nearly every name contains them. */
export const STOP_WORDS = new Set(["ieee", "acm", "ifip", "international", "conference", "on", "the"]);

/** Leading words dropped from an acronym before it is compared. */
const ACRONYM_PREFIXES = new Set(["ieee", "acm", "ifip", "iapr", "isca", "the"]);

const YEAR_RE = /^(19|20)\d{2}$/;
const ORDINAL_RE = /^\d+(st|nd|rd|th)$/;
const WORD_RE = /[\p{L}\p{N}]+/gu;
const ASCII_RE = /^[\x00-\x7f]*$/;

/** Field names, in the order used to break ties for the reported field. */
export const FIELDS = ["acronym", "name", "series", "alias", "city", "country"];

const SCORES = {
  acronym: { exact: 100, prefix: 60, bonus: 10, substring: 22, fuzzy: 14 },
  name: { exact: 50, prefix: 40, bonus: 5, substring: 18, fuzzy: 10 },
  series: { exact: 48, prefix: 38, bonus: 5, substring: 16, fuzzy: 0 },
  alias: { exact: 46, prefix: 36, bonus: 5, substring: 16, fuzzy: 0 },
  city: { exact: 35, prefix: 28, bonus: 5, substring: 12, fuzzy: 0 },
  country: { exact: 35, prefix: 28, bonus: 5, substring: 12, fuzzy: 0 },
};

const RANK_ORDER = ["A*", "A", "B", "C"];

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
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/đ/g, "d")
    .replace(/Đ/g, "D")
    .toLowerCase();
}

/**
 * Folded text with a map back to positions in the original text.
 *
 * Parameters
 * ----------
 * text
 *     Any text.
 *
 * Returns
 * -------
 * Object with ``folded`` and, for text that is not plain ASCII, ``starts``
 * and ``ends``: for each folded character, the range of the original
 * character it came from. Plain ASCII keeps positions, so both are ``null``.
 */
function foldWithMap(text) {
  const source = String(text ?? "");
  if (ASCII_RE.test(source)) return { folded: source.toLowerCase(), starts: null, ends: null };
  let folded = "";
  const starts = [];
  const ends = [];
  let at = 0;
  for (const char of source) {
    const piece = foldText(char);
    for (let k = 0; k < piece.length; k += 1) {
      starts.push(at);
      ends.push(at + char.length);
    }
    folded += piece;
    at += char.length;
  }
  return { folded, starts, ends };
}

/**
 * Words of a folded text with their positions.
 *
 * Parameters
 * ----------
 * folded
 *     Folded text.
 *
 * Returns
 * -------
 * A list of ``{ w, s }``: the word and where it starts.
 */
function wordsOf(folded) {
  const words = [];
  for (const match of folded.matchAll(WORD_RE)) words.push({ w: match[0], s: match.index, pos: null });
  return words;
}

/**
 * Searchable field: original text, folded text and words.
 *
 * Parameters
 * ----------
 * name
 *     One of ``FIELDS``.
 * text
 *     Original text.
 *
 * Returns
 * -------
 * The field, or ``null`` when the text has no words.
 */
function makeField(name, text) {
  const source = String(text ?? "").trim();
  if (!source) return null;
  const mapped = foldWithMap(source);
  const words = name === "acronym" ? acronymWords(mapped.folded) : wordsOf(mapped.folded);
  if (!words.length) return null;
  return { name, text: source, ...mapped, words };
}

/**
 * The one compact word an acronym is compared as.
 *
 * Leading ``IEEE``, ``ACM`` and similar words and any year are dropped and
 * the rest is joined, so "IEEE ICC 2027 Workshops" becomes "iccworkshops"
 * and "Conf-IRM" becomes "confirm".
 *
 * Parameters
 * ----------
 * folded
 *     Folded acronym.
 *
 * Returns
 * -------
 * A list with one word whose ``pos`` gives the folded position of each of
 * its characters, or an empty list.
 */
function acronymWords(folded) {
  let words = wordsOf(folded).filter((word) => !YEAR_RE.test(word.w));
  while (words.length > 1 && ACRONYM_PREFIXES.has(words[0].w)) words = words.slice(1);
  if (!words.length) words = wordsOf(folded);
  if (!words.length) return [];
  let w = "";
  const pos = [];
  for (const word of words) {
    w += word.w;
    for (let k = 0; k < word.w.length; k += 1) pos.push(word.s + k);
  }
  return [{ w, s: pos[0], pos }];
}

/**
 * Compact acronym key used to compare acronyms and series ids.
 *
 * Parameters
 * ----------
 * acronym
 *     Acronym or series id as written.
 *
 * Returns
 * -------
 * The key, such as ``icc`` for "IEEE ICC 2027", or an empty string.
 */
export function acronymKey(acronym) {
  const words = acronymWords(foldText(acronym));
  return words.length ? words[0].w : "";
}

const countryNames = new Map();
let regionNames;

/**
 * English name of a country code, for search.
 *
 * Parameters
 * ----------
 * code
 *     ISO 3166 code or ``ONLINE``.
 *
 * Returns
 * -------
 * The name, or ``null`` when it is not known.
 */
function countryName(code) {
  if (!code) return null;
  if (code === "ONLINE") return "Online";
  if (countryNames.has(code)) return countryNames.get(code);
  if (regionNames === undefined) {
    try {
      regionNames = new Intl.DisplayNames(["en"], { type: "region" });
    } catch {
      regionNames = null;
    }
  }
  let name = null;
  try {
    name = regionNames ? regionNames.of(code) : null;
  } catch {
    name = null;
  }
  if (name === code) name = null;
  countryNames.set(code, name);
  return name;
}

function localDayStart(day) {
  if (!day) return NaN;
  return new Date(`${day}T00:00:00`).getTime();
}

/**
 * Searchable record of one edition.
 *
 * Parameters
 * ----------
 * edition
 *     Edition summary from ``index.json``.
 *
 * Returns
 * -------
 * Object with ``edition``, ``fields``, ``key``, ``year``, ``dates`` (sorted
 * submission deadlines and the start day, in milliseconds) and ``latest``.
 */
function editionDoc(edition) {
  const fields = [
    makeField("acronym", edition.acronym),
    makeField("name", edition.name),
    makeField("series", edition.series_id),
  ];
  const aliases = Array.isArray(edition.aliases) ? edition.aliases : [];
  for (const alias of aliases) fields.push(makeField("alias", alias));
  fields.push(makeField("city", edition.city));
  if (statusOf(edition.country) === "resolved") fields.push(makeField("country", countryName(valueOf(edition.country))));
  // Every venue of an edition held in more than one place.
  for (const venue of venuesOf(edition).slice(1)) {
    fields.push(makeField("city", venue.city));
    if (venue.country) fields.push(makeField("country", countryName(venue.country)));
  }
  const start = localDayStart(edition.start);
  const dates = submissionDates(edition).map((date) => date.getTime());
  if (!Number.isNaN(start)) dates.push(start);
  dates.sort((a, b) => a - b);
  const year = Number(edition.year) || (edition.start ? Number(String(edition.start).slice(0, 4)) : null);
  return {
    edition,
    fields: fields.filter(Boolean),
    key: acronymKey(edition.acronym),
    year,
    dates,
    latest: Number.isNaN(start) ? (year || 0) * 1e13 : start,
  };
}

/**
 * Searchable record of one catalog row.
 *
 * Parameters
 * ----------
 * row
 *     ``{ acronym, name, rank, source }``.
 *
 * Returns
 * -------
 * Object with ``row``, ``fields`` and ``key``.
 */
function catalogDoc(row) {
  return {
    row,
    fields: [makeField("acronym", row.acronym), makeField("name", row.name)].filter(Boolean),
    key: acronymKey(row.acronym),
  };
}

/**
 * Damerau (optimal string alignment) distance, stopped early past a bound.
 *
 * Parameters
 * ----------
 * a, b
 *     Words to compare.
 * bound
 *     Largest distance of interest.
 *
 * Returns
 * -------
 * The distance, or ``bound + 1`` when it is larger than ``bound``.
 */
export function editDistance(a, b, bound) {
  const la = a.length;
  const lb = b.length;
  if (Math.abs(la - lb) > bound) return bound + 1;
  if (lb + 1 > rowSize) {
    rowSize = lb + 1;
    rows = [new Int32Array(rowSize), new Int32Array(rowSize), new Int32Array(rowSize)];
  }
  let [before, prev, cur] = rows;
  for (let j = 0; j <= lb; j += 1) prev[j] = j;
  for (let i = 1; i <= la; i += 1) {
    cur[0] = i;
    let rowMin = i;
    for (let j = 1; j <= lb; j += 1) {
      const cost = a[i - 1] === b[j - 1] ? 0 : 1;
      let value = Math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost);
      if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) value = Math.min(value, before[j - 2] + 1);
      cur[j] = value;
      if (value < rowMin) rowMin = value;
    }
    if (rowMin > bound) return bound + 1;
    [before, prev, cur] = [prev, cur, before];
  }
  return prev[lb];
}

// Rows reused by editDistance, so typing does not allocate.
let rowSize = 64;
let rows = [new Int32Array(rowSize), new Int32Array(rowSize), new Int32Array(rowSize)];

/**
 * How one query word matches one indexed word.
 *
 * Parameters
 * ----------
 * token
 *     Folded query word.
 * word
 *     Folded indexed word.
 *
 * Returns
 * -------
 * ``null``, or ``{ kind, from, to, ratio, dist }`` where ``kind`` is
 * ``exact``, ``prefix``, ``substring`` or ``fuzzy``, ``from``/``to`` is
 * the matched part of ``word``, ``ratio`` is how much of the word (prefix)
 * or of the query (fuzzy, shared start) agrees and ``dist`` is the number
 * of typos.
 */
function matchWord(token, word) {
  if (word === token) return { kind: "exact", from: 0, to: word.length, ratio: 1, dist: 0 };
  if (word.startsWith(token)) return { kind: "prefix", from: 0, to: token.length, ratio: token.length / word.length, dist: 0 };
  if (token.length >= 3) {
    const at = word.indexOf(token);
    if (at > 0) return { kind: "substring", from: at, to: at + token.length, ratio: 0, dist: 0 };
  }
  if (token.length >= 4 && word.length >= 3) {
    const bound = token.length >= 8 ? 2 : 1;
    const dist = editDistance(token, word, bound);
    if (dist <= bound) {
      // Ties between typos go to the word that starts like the query.
      let same = 0;
      while (same < token.length && token[same] === word[same]) same += 1;
      return { kind: "fuzzy", from: 0, to: word.length, ratio: same / token.length, dist };
    }
  }
  return null;
}

/**
 * Score of a word match in a field.
 *
 * Parameters
 * ----------
 * field
 *     Field name.
 * match
 *     Result of :func:`matchWord`.
 *
 * Returns
 * -------
 * The score, 0 when that kind of match does not count in that field.
 */
function matchScore(field, match) {
  const table = SCORES[field];
  switch (match.kind) {
    case "exact": return table.exact;
    case "prefix": return table.prefix + table.bonus * match.ratio;
    case "substring": return table.substring;
    default: return table.fuzzy ? table.fuzzy - 2 * (match.dist - 1) + 1.5 * match.ratio : 0;
  }
}

/**
 * Split a query into words to match and years to filter on.
 *
 * Parameters
 * ----------
 * query
 *     Text typed by the user.
 *
 * Returns
 * -------
 * Object with ``tokens`` (unique folded words), ``years`` (a ``Set`` of
 * numbers) and ``compact`` (the words joined, to match acronyms typed with
 * spaces or dashes such as "conf-irm").
 */
export function parseQuery(query) {
  const words = foldText(query).match(WORD_RE) || [];
  const years = new Set();
  const rest = [];
  for (const word of words) {
    if (YEAR_RE.test(word)) years.add(Number(word));
    else if (!ORDINAL_RE.test(word)) rest.push(word);
  }
  let tokens = rest.filter((word) => !STOP_WORDS.has(word));
  if (!tokens.length) tokens = rest;
  tokens = [...new Set(tokens)];
  return { tokens, years, compact: tokens.length > 1 ? tokens.join("") : "" };
}

/**
 * Best match of each query word in one record, scored.
 *
 * Parameters
 * ----------
 * doc
 *     Record made by :func:`editionDoc` or :func:`catalogDoc`.
 * parsed
 *     Result of :func:`parseQuery`.
 * memo
 *     ``Map`` from token to a ``Map`` from word to :func:`matchWord` result,
 *     shared across records.
 *
 * Returns
 * -------
 * ``null`` when a word does not match, else ``{ score, hits }`` where each
 * hit is ``{ f, wi, from, to, score }`` (field index, word index, range).
 */
function scoreDoc(doc, parsed, memo) {
  let score = 0;
  const hits = [];
  for (const token of parsed.tokens) {
    let cache = memo.get(token);
    if (!cache) {
      cache = new Map();
      memo.set(token, cache);
    }
    let best = null;
    doc.fields.forEach((field, f) => {
      field.words.forEach((word, wi) => {
        let match = cache.get(word.w);
        if (match === undefined) {
          match = matchWord(token, word.w);
          cache.set(word.w, match);
        }
        if (!match) return;
        const value = matchScore(field.name, match);
        if (value > 0 && (!best || value > best.score)) best = { f, wi, from: match.from, to: match.to, score: value };
      });
    });
    if (!best) return compactHit(doc, parsed);
    score += best.score;
    hits.push(best);
  }
  const compact = compactHit(doc, parsed);
  return compact && compact.score > score ? compact : { score, hits };
}

/**
 * Match of the whole query, words joined, against the acronym.
 *
 * Parameters
 * ----------
 * doc
 *     Searchable record.
 * parsed
 *     Result of :func:`parseQuery`.
 *
 * Returns
 * -------
 * ``{ score, hits }`` when the joined words equal the acronym, else ``null``.
 */
function compactHit(doc, parsed) {
  if (!parsed.compact || doc.key !== parsed.compact) return null;
  const f = doc.fields.findIndex((field) => field.name === "acronym");
  if (f < 0) return null;
  const score = SCORES.acronym.exact * parsed.tokens.length;
  return { score, hits: [{ f, wi: 0, from: 0, to: doc.key.length, score }] };
}

/**
 * Build the search index once, after the data has loaded.
 *
 * Parameters
 * ----------
 * editions
 *     Edition summaries from ``index.json`` ``editions``.
 * catalog
 *     Rows of ``catalog.json``: ``{ acronym, name, rank, source }``. Rows
 *     whose acronym or series already has an edition are left out. May be
 *     empty or missing.
 *
 * Returns
 * -------
 * An opaque index object for :func:`search`.
 */
export function buildSearchIndex(editions, catalog = []) {
  const docs = [];
  const known = new Set();
  for (const edition of editions || []) {
    const doc = editionDoc(edition);
    docs.push(doc);
    if (doc.key) known.add(doc.key);
    const seriesKey = acronymKey(edition.series_id);
    if (seriesKey) known.add(seriesKey);
  }
  const editionCount = docs.length;
  for (const row of catalog || []) {
    const doc = catalogDoc(row);
    if (!doc.fields.length || (doc.key && known.has(doc.key))) continue;
    docs.push(doc);
  }

  // Inverted index: each distinct word once, with where it occurs as
  // (record, field index, word index, field kind) quadruples.
  const lists = new Map();
  docs.forEach((doc, d) => {
    doc.fields.forEach((field, f) => {
      const kind = FIELDS.indexOf(field.name);
      field.words.forEach((word, wi) => {
        let list = lists.get(word.w);
        if (!list) {
          list = [];
          lists.set(word.w, list);
        }
        list.push(d, f, wi, kind);
      });
    });
  });

  // Edition order keys and series groups, so search only compares numbers.
  const seriesOf = new Int32Array(editionCount);
  const seriesIds = [];
  const seriesIndex = new Map();
  const workshop = new Uint8Array(editionCount);
  for (let d = 0; d < editionCount; d += 1) {
    const edition = docs[d].edition;
    const id = edition.series_id || edition.id;
    if (!seriesIndex.has(id)) {
      seriesIndex.set(id, seriesIds.length);
      seriesIds.push(id);
    }
    seriesOf[d] = seriesIndex.get(id);
    workshop[d] = isWorkshop(edition) ? 1 : 0;
  }

  const byKey = new Map();
  docs.forEach((doc, d) => {
    if (!doc.key) return;
    if (!byKey.has(doc.key)) byKey.set(doc.key, []);
    byKey.get(doc.key).push(d);
  });
  return {
    docs,
    editionCount,
    words: [...lists.keys()],
    postings: [...lists.values()].map((list) => Int32Array.from(list)),
    byKey,
    seriesOf,
    seriesIds,
    workshop,
  };
}

/**
 * Character ranges of the hits in one field, in its original text.
 *
 * Parameters
 * ----------
 * field
 *     Field made by :func:`makeField`.
 * hits
 *     Hits in that field.
 *
 * Returns
 * -------
 * Sorted, merged ``[start, end]`` pairs.
 */
function highlightOf(field, hits) {
  const folded = [];
  for (const hit of hits) {
    const word = field.words[hit.wi];
    if (word.pos) {
      // Acronym characters may come from several words: one range per run.
      let runStart = word.pos[hit.from];
      let runEnd = runStart + 1;
      for (let k = hit.from + 1; k < hit.to; k += 1) {
        if (word.pos[k] === runEnd) runEnd += 1;
        else {
          folded.push([runStart, runEnd]);
          runStart = word.pos[k];
          runEnd = runStart + 1;
        }
      }
      folded.push([runStart, runEnd]);
    } else {
      folded.push([word.s + hit.from, word.s + hit.to]);
    }
  }
  const ranges = folded.map(([a, b]) => (field.starts ? [field.starts[a], field.ends[b - 1]] : [a, b]));
  ranges.sort((x, y) => x[0] - y[0] || x[1] - y[1]);
  const merged = [];
  for (const range of ranges) {
    const last = merged[merged.length - 1];
    if (last && range[0] <= last[1]) last[1] = Math.max(last[1], range[1]);
    else merged.push([...range]);
  }
  return merged;
}

/**
 * Field to report for a match, and its highlight.
 *
 * Parameters
 * ----------
 * doc
 *     Searchable record.
 * hits
 *     Hits from :func:`scoreDoc`.
 *
 * Returns
 * -------
 * ``{ field, text, highlight }``.
 */
function describe(doc, hits) {
  let top = hits[0];
  for (const hit of hits) {
    const better = hit.score > top.score
      || (hit.score === top.score && FIELDS.indexOf(doc.fields[hit.f].name) < FIELDS.indexOf(doc.fields[top.f].name));
    if (better) top = hit;
  }
  const field = doc.fields[top.f];
  return { field: field.name, text: field.text, highlight: highlightOf(field, hits.filter((hit) => hit.f === top.f)) };
}

function upcoming(doc, now) {
  for (const date of doc.dates) if (date >= now) return date;
  return Infinity;
}

/**
 * Series name without the year and edition number of one edition.
 *
 * Parameters
 * ----------
 * name
 *     Edition name, such as "2027 8th Arab Conference on ...".
 *
 * Returns
 * -------
 * The name, such as "Arab Conference on ...".
 */
export function seriesName(name) {
  return String(name ?? "")
    .replace(/\b(19|20)\d{2}\b/g, " ")
    .replace(/^\s*(the\s+)?\d+\s*-?\s*(st|nd|rd|th)\b/i, " ")
    .replace(/\(\s+/g, "(")
    .replace(/\s+\)/g, ")")
    .replace(/\(\)/g, "")
    .replace(/\s+/g, " ")
    .replace(/^[\s,.:-]+|[\s,.:-]+$/g, "");
}

function rankOrder(rank) {
  const at = RANK_ORDER.indexOf(String(rank ?? "").trim().toUpperCase());
  return at < 0 ? RANK_ORDER.length : at;
}

/**
 * Search editions, series and the catalog of known conferences.
 *
 * Parameters
 * ----------
 * index
 *     Result of :func:`buildSearchIndex`.
 * query
 *     Text typed by the user.
 * options
 *     ``limit``: rows per group, default 8 (``Infinity`` for all).
 *     ``now``: ``Date`` used to find upcoming editions, default now.
 *
 * Returns
 * -------
 * ``{ editions, series, catalog }``:
 *
 * - ``editions``: ``{ edition, score, field, text, highlight }``, best
 *   first. ``field`` is what matched (one of ``FIELDS``), ``text`` is that
 *   field's text (for ``country``, the English country name; for ``series``,
 *   the series id) and ``highlight`` lists ``[start, end]`` ranges in it.
 * - ``series``: ``{ seriesId, acronym, name, nextEdition, score }``, one row
 *   per matching series. ``nextEdition`` has the soonest upcoming
 *   submission deadline or start, else it is the latest edition.
 * - ``catalog``: ``{ acronym, name, rank, source, score }`` for ranked
 *   conferences that match but have no edition in the data.
 */
export function search(index, query, options = {}) {
  const limit = options.limit ?? 8;
  const now = (options.now || new Date()).getTime();
  const result = { editions: [], series: [], catalog: [] };
  const parsed = parseQuery(query);
  if (!index || !parsed.tokens.length || limit <= 0) return result;

  const { docs, words, postings } = index;
  const count = docs.length;
  const tokenCount = parsed.tokens.length;
  const total = new Float64Array(count);
  const matched = new Uint8Array(count);
  const kindScore = new Float64Array(FIELDS.length);
  // Best hit of each token in each record: score, word, posting offset.
  const bestScore = parsed.tokens.map(() => new Float64Array(count));
  const bestWord = parsed.tokens.map(() => new Int32Array(count));
  const bestAt = parsed.tokens.map(() => new Int32Array(count));

  parsed.tokens.forEach((token, t) => {
    const best = bestScore[t];
    for (let w = 0; w < words.length; w += 1) {
      const match = matchWord(token, words[w]);
      if (!match) continue;
      for (let k = 0; k < FIELDS.length; k += 1) kindScore[k] = matchScore(FIELDS[k], match);
      const list = postings[w];
      for (let p = 0; p < list.length; p += 4) {
        const d = list[p];
        if (matched[d] !== t) continue;
        const value = kindScore[list[p + 3]];
        if (value > best[d]) {
          best[d] = value;
          bestWord[t][d] = w;
          bestAt[t][d] = p;
        }
      }
    }
    for (let d = 0; d < count; d += 1) {
      if (matched[d] === t && best[d] > 0) {
        matched[d] = t + 1;
        total[d] += best[d];
      }
    }
  });

  // Whole query joined, such as "conf irm" for Conf-IRM.
  const compact = new Map();
  for (const d of (parsed.compact && index.byKey.get(parsed.compact)) || []) {
    const hit = compactHit(docs[d], parsed);
    if (hit && (matched[d] !== tokenCount || hit.score > total[d])) compact.set(d, hit);
  }
  const scoreOf = (d) => (compact.has(d) ? compact.get(d).score : total[d]);
  const hitsOf = (d) => {
    if (compact.has(d)) return compact.get(d).hits;
    return parsed.tokens.map((token, t) => {
      const list = postings[bestWord[t][d]];
      const p = bestAt[t][d];
      const match = matchWord(token, words[bestWord[t][d]]);
      return { f: list[p + 1], wi: list[p + 2], from: match.from, to: match.to, score: bestScore[t][d] };
    });
  };

  const editionRows = [];
  const catalogRows = [];
  const groupScore = new Float64Array(index.seriesIds.length);
  const groupPick = new Int32Array(index.seriesIds.length).fill(-1);
  const groupNext = new Float64Array(index.seriesIds.length);
  const groups = [];
  for (let d = 0; d < count; d += 1) {
    if (matched[d] !== tokenCount && !compact.has(d)) continue;
    const score = scoreOf(d);
    if (d >= index.editionCount) {
      catalogRows.push({ d, score, rank: rankOrder(docs[d].row.rank) });
      continue;
    }
    const doc = docs[d];
    if (parsed.years.size && !parsed.years.has(doc.year)) continue;
    const next = upcoming(doc, now);
    editionRows.push({ d, score, next });
    const g = index.seriesOf[d];
    if (groupPick[g] < 0) {
      groups.push(g);
      groupScore[g] = score;
      groupPick[g] = d;
      groupNext[g] = next;
      continue;
    }
    if (score > groupScore[g]) groupScore[g] = score;
    const pick = groupPick[g];
    if (next < groupNext[g] || (next === Infinity && groupNext[g] === Infinity && doc.latest > docs[pick].latest)) {
      groupPick[g] = d;
      groupNext[g] = next;
    }
  }

  const acronymOf = (d) => String(docs[d].edition ? docs[d].edition.acronym ?? "" : docs[d].row.acronym ?? "");
  const byEdition = (a, b) => b.score - a.score
    || a.next - b.next
    || index.workshop[a.d] - index.workshop[b.d]
    || docs[b.d].latest - docs[a.d].latest
    || acronymOf(a.d).localeCompare(acronymOf(b.d));
  const bySeries = (a, b) => groupScore[b] - groupScore[a]
    || groupNext[a] - groupNext[b]
    || acronymOf(groupPick[a]).localeCompare(acronymOf(groupPick[b]));
  const byCatalog = (a, b) => b.score - a.score || a.rank - b.rank || acronymOf(a.d).localeCompare(acronymOf(b.d));

  result.editions = topK(editionRows, limit, byEdition).map((row) => {
    const doc = docs[row.d];
    const { field, text, highlight } = describe(doc, hitsOf(row.d));
    return { edition: doc.edition, score: row.score, field, text, highlight };
  });
  result.series = topK(groups, limit, bySeries).map((g) => {
    const edition = docs[groupPick[g]].edition;
    return {
      seriesId: index.seriesIds[g], acronym: edition.acronym, name: seriesName(edition.name), nextEdition: edition, score: groupScore[g],
    };
  });
  result.catalog = topK(catalogRows, limit, byCatalog).map(({ d, score }) => {
    const row = docs[d].row;
    return { acronym: row.acronym, name: row.name, rank: row.rank ?? null, source: row.source ?? null, score };
  });
  return result;
}

/**
 * The first items of a list in sorted order, without sorting all of it.
 *
 * Parameters
 * ----------
 * items
 *     Any list; it is not changed.
 * limit
 *     How many to keep.
 * compare
 *     Sort comparator.
 *
 * Returns
 * -------
 * A new sorted list of at most ``limit`` items.
 */
function topK(items, limit, compare) {
  if (items.length <= limit * 4 || !Number.isFinite(limit)) return [...items].sort(compare).slice(0, limit);
  const top = [];
  for (const item of items) {
    if (top.length === limit && compare(item, top[limit - 1]) >= 0) continue;
    let at = top.length;
    while (at > 0 && compare(item, top[at - 1]) < 0) at -= 1;
    top.splice(at, 0, item);
    if (top.length > limit) top.pop();
  }
  return top;
}

const docCache = new WeakMap();

/**
 * Test for one query against single editions, for the calendar filter.
 *
 * It accepts exactly the editions that :func:`search` returns for the same
 * query with no limit.
 *
 * Parameters
 * ----------
 * query
 *     Text typed by the user.
 *
 * Returns
 * -------
 * ``null`` when the query is blank, else a function that takes an edition
 * and says whether it matches.
 */
export function makeQueryTest(query) {
  if (!String(query ?? "").trim()) return null;
  const parsed = parseQuery(query);
  if (!parsed.tokens.length) return () => false;
  const memo = new Map();
  return (edition) => {
    let doc = docCache.get(edition);
    if (!doc) {
      doc = editionDoc(edition);
      docCache.set(edition, doc);
    }
    if (parsed.years.size && !parsed.years.has(doc.year)) return false;
    return scoreDoc(doc, parsed, memo) !== null;
  };
}

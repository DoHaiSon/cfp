/**
 * Rows of the search panel, built from the result of ``search()`` in
 * search.js, and the keyboard movement through them. Pure functions, no DOM.
 */
import { t } from "./i18n.js";
import { shortName } from "./model.js";
import { foldText, parseQuery } from "./search.js";
import { formatDay, formatRange } from "./timefmt.js";
import { dateSummary } from "./upcoming.js";

const WORD_RE = /[\p{L}\p{N}]+/gu;

/**
 * Parts of a text that match the words of a query, for highlighting.
 *
 * A query word marks the start of a word it begins (``icas`` in
 * ``ICASSP``) or, from three letters on, any place inside a word. Typos are
 * not marked. Case and accents are ignored.
 *
 * Parameters
 * ----------
 * text
 *     Text shown in a row.
 * query
 *     Text typed by the user.
 *
 * Returns
 * -------
 * A sorted list of ``[start, end]`` ranges in ``text``, merged where they
 * touch.
 */
export function markRanges(text, query) {
  const source = String(text ?? "");
  const tokens = parseQuery(query).tokens;
  if (!source || !tokens.length) return [];
  // Fold each character on its own so positions map back to the text.
  let folded = "";
  const origin = [];
  let at = 0;
  for (const char of source) {
    const piece = foldText(char);
    for (let k = 0; k < piece.length; k += 1) origin.push([at, at + char.length]);
    folded += piece;
    at += char.length;
  }
  const ranges = [];
  const words = [...folded.matchAll(WORD_RE)];
  for (const token of tokens) {
    for (const word of words) {
      let from = -1;
      if (word[0].startsWith(token)) from = 0;
      else if (token.length >= 3) from = word[0].indexOf(token);
      if (from < 0) continue;
      const start = word.index + from;
      const end = start + token.length;
      ranges.push([origin[start][0], origin[end - 1][1]]);
    }
  }
  // An acronym typed whole, such as "icassp" for "IEEE ICASSP".
  const compact = tokens.join("");
  if (!ranges.length && compact.length >= 3) {
    const index = folded.indexOf(compact);
    if (index >= 0) ranges.push([origin[index][0], origin[index + compact.length - 1][1]]);
  }
  ranges.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const merged = [];
  for (const range of ranges) {
    const last = merged[merged.length - 1];
    if (last && range[0] <= last[1]) last[1] = Math.max(last[1], range[1]);
    else merged.push([...range]);
  }
  return merged;
}

/**
 * Cut a text into plain and marked pieces.
 *
 * Parameters
 * ----------
 * text
 *     Any text.
 * ranges
 *     ``[start, end]`` ranges from :func:`markRanges`.
 *
 * Returns
 * -------
 * A list of ``{ text, mark }`` pieces that join back to ``text``.
 */
export function splitMarked(text, ranges) {
  const source = String(text ?? "");
  const pieces = [];
  let at = 0;
  for (const [start, end] of ranges || []) {
    if (start > at) pieces.push({ text: source.slice(at, start), mark: false });
    if (end > start) pieces.push({ text: source.slice(start, end), mark: true });
    at = Math.max(at, end);
  }
  if (at < source.length) pieces.push({ text: source.slice(at), mark: false });
  return pieces;
}

/**
 * The line of a row that says when the next thing happens.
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
 * Text such as ``Deadline 3 Mar 2027`` or ``Conference 1 – 5 Jun 2027``.
 */
export function whenText(edition, now) {
  const summary = dateSummary(edition, now);
  const dates = formatRange(edition.start, edition.end);
  if (summary.kind === "deadline") {
    const pad = (value) => String(value).padStart(2, "0");
    const at = summary.at;
    const day = `${at.getFullYear()}-${pad(at.getMonth() + 1)}-${pad(at.getDate())}`;
    return t("search.when_deadline", { date: formatDay(day) });
  }
  if (summary.kind === "upcoming") return t("search.when_conference", { dates });
  if (summary.kind === "past") return t("search.when_past", { dates });
  return t("search.when_none");
}

/**
 * Rows of the search panel.
 *
 * Parameters
 * ----------
 * results
 *     Result of ``search()``: ``{ editions, series, catalog }``.
 * options
 *     ``query``: the text typed. ``now``: the current moment.
 *     ``rankOf(edition)``: rank text to show, or ``null``.
 *     ``placeOf(edition)``: place text, or empty.
 *     ``sourceLabel(id)``: name of a ranking source.
 *     ``matchCount``: how many editions the calendar keeps for the query.
 *
 * Returns
 * -------
 * ``{ groups, rows, empty }``. ``groups`` is a list of
 * ``{ id, title, rows }``. A query with a year lists editions under
 * "Editions", else series under "Conferences". Catalog rows come last
 * under "Known conferences without dates" and cannot be chosen. ``rows``
 * lists the rows that can be chosen, in order, ending with the row that
 * shows all results in the calendar. ``empty`` is true when nothing
 * matched at all.
 */
export function resultView(results, options = {}) {
  const query = String(options.query ?? "").trim();
  const now = options.now || new Date();
  const rankOf = options.rankOf || (() => null);
  const placeOf = options.placeOf || (() => "");
  const sourceLabel = options.sourceLabel || ((id) => id);
  const groups = [];
  const rows = [];
  if (!query || !results) return { groups, rows, empty: false };

  const editionRow = (edition, kind, id, title, name) => ({
    id,
    kind,
    edition,
    title,
    titleMarks: markRanges(title, query),
    name,
    nameMarks: markRanges(name, query),
    when: whenText(edition, now),
    rank: rankOf(edition),
    place: placeOf(edition),
  });

  if (parseQuery(query).years.size) {
    const list = (results.editions || []).map(({ edition }) => editionRow(
      edition, "edition", `edition:${edition.id}`, shortName(edition), edition.name || "",
    ));
    if (list.length) groups.push({ id: "editions", title: t("search.group_editions"), rows: list });
  } else {
    const list = (results.series || []).map((series) => editionRow(
      series.nextEdition, "series", `series:${series.seriesId}`, series.acronym, series.name || "",
    ));
    if (list.length) groups.push({ id: "series", title: t("search.group_series"), rows: list });
  }
  for (const group of groups) rows.push(...group.rows);

  const catalog = (results.catalog || []).map((row, index) => {
    const title = row.acronym || row.name;
    const name = row.acronym ? row.name : "";
    return {
      id: `catalog:${index}:${title}`,
      kind: "catalog",
      disabled: true,
      title,
      titleMarks: markRanges(title, query),
      name,
      nameMarks: markRanges(name, query),
      rank: row.rank || null,
      source: row.source ? sourceLabel(row.source) : "",
      when: t("search.no_dates"),
    };
  });
  if (catalog.length) groups.push({ id: "catalog", title: t("search.group_catalog"), rows: catalog });

  const count = options.matchCount ?? rows.length;
  if (count > 0) {
    rows.push({
      id: "all",
      kind: "all",
      title: count === 1 ? t("search.show_all_one", { query }) : t("search.show_all", { query, count: count.toLocaleString("en") }),
      query,
    });
  }
  return { groups, rows, empty: !groups.length };
}

/**
 * Row to make active after a key press in the search field.
 *
 * Parameters
 * ----------
 * active
 *     Index of the active row in the rows that can be chosen, or -1 when the
 *     field itself is active.
 * count
 *     Number of rows that can be chosen.
 * key
 *     ``KeyboardEvent.key``.
 *
 * Returns
 * -------
 * The new index, or ``null`` when the key does not move. Down from the field
 * goes to the first row and stops at the last. Up from the first row goes
 * back to the field.
 */
export function moveActive(active, count, key) {
  if (!count) return key === "ArrowDown" || key === "ArrowUp" ? -1 : null;
  const current = Math.min(Math.max(active, -1), count - 1);
  if (key === "ArrowDown") return Math.min(current + 1, count - 1);
  if (key === "ArrowUp") return Math.max(current - 1, -1);
  if (key === "PageDown") return count - 1;
  if (key === "PageUp") return current < 0 ? -1 : 0;
  return null;
}

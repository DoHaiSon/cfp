/**
 * Filter state and view kept in the URL fragment, so a link can be shared.
 *
 * Example: ``#view=month&rank=ICORE2026:A*,A&topic=signal-processing&country=VN``.
 * Pure functions, no DOM.
 */

import { defaultFilters } from "./filters.js";

export const VIEWS = ["month", "week", "list", "table"];

const LIST_KEYS = {
  topic: "topics",
  country: "countries",
  continent: "continents",
  kind: "kinds",
  type: "types",
  publisher: "publishers",
};

function joinList(values) {
  return values.map((value) => encodeURIComponent(value)).join(",");
}

function splitList(text) {
  return String(text || "")
    .split(",")
    .map((part) => {
      try {
        return decodeURIComponent(part).trim();
      } catch {
        return part.trim();
      }
    })
    .filter(Boolean);
}

/**
 * Write a page state as a URL fragment.
 *
 * Parameters
 * ----------
 * page
 *     Object with ``view``, ``date`` (``YYYY-MM-DD`` or empty), ``edition``
 *     (id of the open detail or empty) and ``filters``.
 * defaultRankSource
 *     Rank source that needs no mention in the link.
 *
 * Returns
 * -------
 * The fragment without the leading ``#``. Values equal to the defaults are
 * left out.
 */
export function encodeState(page, defaultRankSource = null) {
  const parts = [];
  const filters = page.filters || defaultFilters(defaultRankSource);
  const add = (key, value) => parts.push(`${key}=${value}`);
  if (page.view && page.view !== "month") add("view", page.view);
  if (page.date) add("date", page.date);
  if (filters.q && filters.q.trim()) add("q", encodeURIComponent(filters.q.trim()));
  if (filters.ranks.length || (filters.rankSource && filters.rankSource !== defaultRankSource)) {
    add("rank", `${encodeURIComponent(filters.rankSource || "")}:${joinList(filters.ranks)}`);
  }
  for (const [key, field] of Object.entries(LIST_KEYS)) {
    if (filters[field].length) add(key, joinList(filters[field]));
  }
  if (filters.from) add("from", filters.from);
  if (filters.to) add("to", filters.to);
  if (filters.open) add("open", "1");
  if (filters.extended) add("extended", "1");
  if (!filters.hideFlagged) add("flagged", "1");
  if (page.edition) add("edition", encodeURIComponent(page.edition));
  return parts.join("&");
}

/**
 * Read a page state from a URL fragment.
 *
 * Parameters
 * ----------
 * fragment
 *     Text after ``#``, with or without the ``#``.
 * defaultRankSource
 *     Rank source used when the link names none.
 *
 * Returns
 * -------
 * An object with ``view``, ``date``, ``edition`` and ``filters``. Unknown or
 * broken parts are ignored.
 */
export function decodeState(fragment, defaultRankSource = null) {
  const filters = defaultFilters(defaultRankSource);
  const page = { view: "month", date: "", edition: "", filters };
  const text = String(fragment || "").replace(/^#/, "");
  for (const pair of text.split("&")) {
    if (!pair) continue;
    const at = pair.indexOf("=");
    const key = at < 0 ? pair : pair.slice(0, at);
    const raw = at < 0 ? "" : pair.slice(at + 1);
    let value = raw;
    if (key === "view") {
      if (VIEWS.includes(raw)) page.view = raw;
    } else if (key === "date") {
      if (/^\d{4}-\d{2}-\d{2}$/.test(raw)) page.date = raw;
    } else if (key === "edition") {
      try {
        value = decodeURIComponent(raw);
      } catch {
        value = raw;
      }
      page.edition = value;
    } else if (key === "q") {
      try {
        filters.q = decodeURIComponent(raw);
      } catch {
        filters.q = raw;
      }
    } else if (key === "rank") {
      const colon = raw.indexOf(":");
      const source = colon < 0 ? raw : raw.slice(0, colon);
      if (source) filters.rankSource = decodeURIComponent(source);
      filters.ranks = colon < 0 ? [] : splitList(raw.slice(colon + 1));
    } else if (LIST_KEYS[key]) {
      filters[LIST_KEYS[key]] = splitList(raw);
    } else if (key === "from" || key === "to") {
      if (/^\d{4}-\d{2}-\d{2}$/.test(raw)) filters[key] = raw;
    } else if (key === "open") {
      filters.open = raw === "1";
    } else if (key === "extended") {
      filters.extended = raw === "1";
    } else if (key === "flagged") {
      filters.hideFlagged = raw !== "1";
    }
  }
  return page;
}

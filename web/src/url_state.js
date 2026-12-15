/**
 * Filter state and view kept in the URL fragment, so a link can be shared.
 *
 * Example: ``#view=year&rank=ICORE2026:A*,A&topic=signal-processing&country=VN``.
 * Pure functions, no DOM.
 *
 * The page offers the search text, the rank, the topic, the country, the
 * "still accepting papers" switch, the "ranked only" switch (on unless the
 * link says ``ranked=0``) and the "all milestones" switch
 * (``milestones=all``). Keys that older links may still hold
 * (continent, kind, type, publisher, from, to, extended, flagged) are
 * ignored, since no control could show or undo them.
 */

import { shownView } from "./calendar_view.js";
import { UNKNOWN, UNRANKED, defaultFilters } from "./filters.js";

export { VIEWS } from "./calendar_view.js";

const LIST_KEYS = {
  topic: "topics",
  country: "countries",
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
  const view = shownView(page.view);
  if (view !== "month") add("view", view);
  if (page.date) add("date", page.date);
  if (filters.q && filters.q.trim()) add("q", encodeURIComponent(filters.q.trim()));
  if (filters.ranks.length || (filters.rankSource && filters.rankSource !== defaultRankSource)) {
    add("rank", `${encodeURIComponent(filters.rankSource || "")}:${joinList(filters.ranks)}`);
  }
  for (const [key, field] of Object.entries(LIST_KEYS)) {
    if (filters[field].length) add(key, joinList(filters[field]));
  }
  if (filters.open) add("open", "1");
  if (filters.rankedOnly === false) add("ranked", "0");
  if (filters.allMilestones) add("milestones", "all");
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
  let rankedSet = false;
  for (const pair of text.split("&")) {
    if (!pair) continue;
    const at = pair.indexOf("=");
    const key = at < 0 ? pair : pair.slice(0, at);
    const raw = at < 0 ? "" : pair.slice(at + 1);
    let value = raw;
    if (key === "view") {
      // Week, list and table views are gone, so such links open the month.
      page.view = shownView(raw);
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
    } else if (key === "open") {
      filters.open = raw === "1";
    } else if (key === "ranked") {
      filters.rankedOnly = raw !== "0";
      rankedSet = true;
    } else if (key === "milestones") {
      filters.allMilestones = raw === "all";
    }
  }
  // A link that asks for unranked editions by rank, from before the
  // "ranked only" switch, would else show nothing.
  if (!rankedSet && filters.ranks.some((rank) => rank === UNRANKED || rank === UNKNOWN)) filters.rankedOnly = false;
  return page;
}

/**
 * Loading of the published JSON files in ``data/``.
 */

export const DATA_BASE = "./data/";

const editionCache = new Map();

/**
 * Read one JSON file.
 *
 * Parameters
 * ----------
 * path
 *     Path relative to the site.
 * fetchImpl
 *     ``fetch`` or a stand in for tests.
 *
 * Returns
 * -------
 * A promise of the parsed JSON. Rejects on a network error or a bad status.
 */
export async function loadJson(path, fetchImpl = fetch) {
  const response = await fetchImpl(path, { cache: "no-cache" });
  if (!response.ok) throw new Error(`${path}: HTTP ${response.status}`);
  return response.json();
}

/**
 * Keep only editions that have the three required fields.
 *
 * Parameters
 * ----------
 * editions
 *     Editions as read from ``index.json``.
 *
 * Returns
 * -------
 * The usable editions. Others are reported in the console.
 */
export function usableEditions(editions) {
  const usable = [];
  for (const edition of Array.isArray(editions) ? editions : []) {
    if (edition && edition.id && edition.acronym && edition.year) usable.push(edition);
    else console.warn("Edition without id, acronym or year left out", edition);
  }
  return usable;
}

/**
 * Load the index, rankings and topics.
 *
 * Parameters
 * ----------
 * fetchImpl
 *     ``fetch`` or a stand in for tests.
 *
 * Returns
 * -------
 * A promise of an object with ``editions``, ``demo``, ``generatedAt``,
 * ``rankings`` (or ``null``) and ``topics`` (a list, maybe empty). Only a
 * missing index rejects. The other files are optional.
 */
export async function loadAll(fetchImpl = fetch) {
  const [index, rankings, topics] = await Promise.all([
    loadJson(`${DATA_BASE}index.json`, fetchImpl),
    loadJson(`${DATA_BASE}rankings.json`, fetchImpl).catch(() => null),
    loadJson(`${DATA_BASE}topics.json`, fetchImpl).catch(() => null),
  ]);
  return {
    editions: usableEditions(index.editions),
    demo: Boolean(index.demo),
    generatedAt: index.generated_at || null,
    rankings,
    topics: (topics && Array.isArray(topics.topics) && topics.topics) || [],
  };
}

/**
 * Load the full record of one edition, once.
 *
 * Parameters
 * ----------
 * id
 *     Edition id.
 * fetchImpl
 *     ``fetch`` or a stand in for tests.
 *
 * Returns
 * -------
 * A promise of the edition detail. Later calls reuse the first result.
 */
export function loadEdition(id, fetchImpl = fetch) {
  if (!editionCache.has(id)) {
    const promise = loadJson(`${DATA_BASE}editions/${encodeURIComponent(id)}.json`, fetchImpl);
    promise.catch(() => editionCache.delete(id));
    editionCache.set(id, promise);
  }
  return editionCache.get(id);
}

/**
 * Ranking sources to offer in the rank filter.
 *
 * Parameters
 * ----------
 * rankings
 *     Content of ``rankings.json``, or ``null``.
 *
 * Returns
 * -------
 * Loaded sources, newest first, each with ``id`` and ``label``.
 */
export function rankSources(rankings) {
  const sources = (rankings && Array.isArray(rankings.sources) ? rankings.sources : []).filter((source) => source.loaded !== false);
  return sources.slice().sort((a, b) => (b.family === "CORE") - (a.family === "CORE") || (b.year || 0) - (a.year || 0));
}

/**
 * Load the list of known conferences from the ranking tables, once.
 *
 * Parameters
 * ----------
 * fetchImpl
 *     ``fetch`` or a stand in for tests.
 *
 * Returns
 * -------
 * A promise of a list of ``{ acronym, name, rank, source }``. A missing or
 * broken file gives an empty list, since search works without it.
 */
let catalogPromise = null;
export function loadCatalog(fetchImpl = fetch) {
  if (!catalogPromise) {
    catalogPromise = loadJson("./catalog.json", fetchImpl)
      .then((rows) => (Array.isArray(rows) ? rows : []))
      .catch(() => []);
  }
  return catalogPromise;
}

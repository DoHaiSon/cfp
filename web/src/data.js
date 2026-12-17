/**
 * Loading of the published JSON files in ``data/``.
 */
import { decodeEdition } from "./data_codec.js";

export const DATA_BASE = "./data/";

const editionCache = new Map();
/** Edition records that have arrived, by id, to draw without waiting. */
const editionsLoaded = new Map();

/**
 * Time the published data last changed, for the "Updated" date.
 *
 * Parameters
 * ----------
 * source
 *     ``index.json`` or the split manifest.
 *
 * Returns
 * -------
 * ``data_updated_at``, which a run with no new data leaves as it was, or
 * ``generated_at`` (the time of the last run) for data written before that
 * field existed, or ``null``.
 */
export function dataUpdatedAt(source) {
  if (!source) return null;
  return source.data_updated_at || source.generated_at || null;
}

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
 * ``dataUpdatedAt`` (see :func:`dataUpdatedAt`),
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
    dataUpdatedAt: dataUpdatedAt(index),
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
    promise.then((full) => editionsLoaded.set(id, full), () => editionCache.delete(id));
    editionCache.set(id, promise);
  }
  return editionCache.get(id);
}

/**
 * The full record of an edition if it has already arrived.
 *
 * Parameters
 * ----------
 * id
 *     Edition id.
 *
 * Returns
 * -------
 * The record, or ``undefined`` while it is loading or was never asked for.
 */
export function loadedEdition(id) {
  return editionsLoaded.get(id);
}

/**
 * Ask for the full records of some editions ahead, so their details open at
 * once. Each record is asked for once, failures are ignored.
 *
 * Parameters
 * ----------
 * ids
 *     Edition ids.
 * fetchImpl
 *     ``fetch`` or a stand in for tests.
 */
export function prefetchEditions(ids, fetchImpl = fetch) {
  for (const id of ids) {
    if (id && !editionCache.has(id)) loadEdition(id, fetchImpl).catch(() => {});
  }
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

/** Folder of the split data that scripts/build_chunks.js writes. */
export const SPLIT_BASE = `${DATA_BASE}split/`;

/**
 * Load the manifest of the split data: counts, topics, ranks of ranked
 * series, filter values and the months that have editions.
 *
 * Parameters
 * ----------
 * fetchImpl
 *     ``fetch`` or a stand in for tests.
 *
 * Returns
 * -------
 * A promise of the manifest. Rejects when it cannot be read.
 */
export async function loadManifest(fetchImpl = fetch) {
  const manifest = await loadJson(`${SPLIT_BASE}manifest.json`, fetchImpl);
  return {
    ...manifest,
    months: manifest.months || {},
    years: manifest.years || {},
    topics: Array.isArray(manifest.topics) ? manifest.topics : [],
    rankings: manifest.rankings || null,
    facets: manifest.facets || { topics: [], countries: [], ranks: {} },
  };
}

/**
 * Editions of the site, loaded a part at a time.
 *
 * The month view needs the months it shows, the year view its year, search
 * every edition. Each part is fetched once, and an edition found in several
 * parts is kept once.
 *
 * Parameters
 * ----------
 * manifest
 *     Value of :func:`loadManifest`.
 * fetchImpl
 *     ``fetch`` or a stand in for tests.
 *
 * Returns
 * -------
 * An object with ``byId`` (a ``Map`` from id to summary that grows as parts
 * load), ``editions()`` (the loaded summaries), ``covers(need)``,
 * ``loadMonths(months)``, ``loadYear(year)``, ``loadSearch()``,
 * ``searchLoaded()`` and ``findEdition(id)``.
 */
export function createStore(manifest, fetchImpl = fetch) {
  const byId = new Map();
  const loadedMonths = new Set();
  const pending = new Map();
  let list = [];
  let changed = false;
  let complete = false;
  let searchPromise = null;
  const url = (path) => `${SPLIT_BASE}${path}${manifest.version ? `?v=${encodeURIComponent(manifest.version)}` : ""}`;

  const keep = (rows, replace = false) => {
    for (const row of Array.isArray(rows) ? rows : []) {
      const edition = row && typeof row === "object" ? decodeEdition(row) : null;
      if (!edition || !edition.id || !edition.acronym || !edition.year) continue;
      // Search rows carry the name, so they win over calendar rows.
      if (replace || !byId.has(edition.id)) {
        byId.set(edition.id, edition);
        changed = true;
      }
    }
  };

  /** Fetch one file once, and run ``done`` when it arrives. */
  const fetchOnce = (path, done) => {
    if (!pending.has(path)) {
      const promise = loadJson(url(path), fetchImpl).then((file) => done(file || {}));
      // A failed part can be asked for again later.
      promise.catch(() => pending.delete(path));
      pending.set(path, promise);
    }
    return pending.get(path);
  };

  const hasMonth = (month) => complete || !(month in manifest.months) || loadedMonths.has(month);
  const yearMonths = (year) => Object.keys(manifest.months).filter((month) => month.startsWith(`${year}-`));

  function loadMonths(months) {
    return Promise.all(months.filter((month) => !hasMonth(month)).map((month) => fetchOnce(`m/${month}.json`, (file) => {
      keep(file.editions);
      loadedMonths.add(month);
    })));
  }

  function loadYear(year) {
    const months = yearMonths(year);
    if (months.every(hasMonth)) return Promise.resolve();
    return fetchOnce(`y/${year}.json`, (file) => {
      keep(file.editions);
      for (const month of months) loadedMonths.add(month);
    });
  }

  function loadSearch() {
    if (!searchPromise) {
      searchPromise = fetchOnce("search.json", (file) => {
        keep(file.editions, true);
        complete = true;
      });
      searchPromise.catch(() => {
        searchPromise = null;
      });
    }
    return searchPromise;
  }

  return {
    byId,
    /** Loaded summaries, sorted by id so results do not depend on load order. */
    editions() {
      if (changed) {
        list = [...byId.values()].sort((a, b) => (a.id < b.id ? -1 : a.id > b.id ? 1 : 0));
        changed = false;
      }
      return list;
    },
    /**
     * Whether what a view needs is loaded.
     *
     * Parameters
     * ----------
     * need
     *     ``{ months: [...] }`` or ``{ year: "YYYY" }``.
     */
    covers(need) {
      if (need.year) return yearMonths(need.year).every(hasMonth);
      return (need.months || []).every(hasMonth);
    },
    loadMonths,
    loadYear,
    loadSearch,
    searchLoaded: () => complete,
    /**
     * Summary of one edition, loaded from its detail file when no part
     * holds it yet.
     *
     * Parameters
     * ----------
     * id
     *     Edition id.
     *
     * Returns
     * -------
     * A promise of the summary. Rejects when there is no such edition.
     */
    findEdition(id) {
      if (byId.has(id)) return Promise.resolve(byId.get(id));
      if (complete) return Promise.reject(new Error(`No edition ${id}`));
      return loadEdition(id, fetchImpl).then((full) => {
        if (!full || !full.id || !full.acronym || !full.year) throw new Error(`No edition ${id}`);
        if (!byId.has(id)) {
          byId.set(id, full);
          changed = true;
        }
        return byId.get(id);
      });
    },
  };
}

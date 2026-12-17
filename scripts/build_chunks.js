/**
 * Split the data in web/public/data into the small files the site loads.
 *
 * A first visit should not download every edition. This writes, under
 * web/public/data/split:
 *
 * - ``manifest.json``: counts, the topics, the ranks of ranked series, the
 *   values each filter offers with their counts, and the months and years
 *   that have editions,
 * - ``m/YYYY-MM.json``: the editions with a date in that month, in the short
 *   form of web/src/data_codec.js, without the fields only the detail panel
 *   and search show,
 * - ``y/YYYY.json``: the same for a whole year, for the year view,
 * - ``search.json``: every edition with its name, loaded when search is
 *   first used.
 *
 * The detail of an edition stays in ``editions/<id>.json``.
 *
 * Usage: node scripts/build_chunks.js [data folder]
 * scripts/prepare_data.js runs it after copying the data.
 */
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { CALENDAR_DROP, SEARCH_DROP, encodeEdition, monthsOf } from "../web/src/data_codec.js";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");

/**
 * Read a JSON file, or ``null`` when it is missing or broken.
 *
 * Parameters
 * ----------
 * file
 *     Path of the file.
 *
 * Returns
 * -------
 * The parsed content or ``null``.
 */
function readJson(file) {
  if (!existsSync(file)) return null;
  try {
    return JSON.parse(readFileSync(file, "utf8"));
  } catch {
    return null;
  }
}

/**
 * Ranks of the series that a loaded table matched, without the many
 * ``none`` entries.
 *
 * Parameters
 * ----------
 * rankings
 *     Content of ``rankings.json``, or ``null``.
 *
 * Returns
 * -------
 * ``{ sources, series }`` in the shape of ``rankings.json``. ``series``
 * keeps only ``ranks``, and only the entries with a match.
 */
export function compactRankings(rankings) {
  const sources = rankings && Array.isArray(rankings.sources) ? rankings.sources : [];
  const series = {};
  for (const [id, entry] of Object.entries((rankings && rankings.series) || {})) {
    const ranks = {};
    for (const [source, rank] of Object.entries((entry && entry.ranks) || {})) {
      if (!rank || rank.match === "none") continue;
      ranks[source] = { match: rank.match ?? null, rank: rank.rank ?? null };
    }
    if (Object.keys(ranks).length) series[id] = { ranks };
  }
  return { sources, series };
}

/**
 * Write the split files.
 *
 * Parameters
 * ----------
 * dataDir
 *     Folder with ``index.json``, ``rankings.json`` and ``topics.json``.
 * filters
 *     The module web/src/filters.js, for the counts of the filter values.
 * sources
 *     Function from ``rankings.json`` to the tables the site offers (the
 *     ``rankSources`` of web/src/data.js).
 *
 * Returns
 * -------
 * A summary with the number of editions, months and years written.
 */
export function buildChunks(dataDir, filters, sources) {
  const index = readJson(join(dataDir, "index.json")) || { editions: [] };
  const rankings = readJson(join(dataDir, "rankings.json"));
  const topicsFile = readJson(join(dataDir, "topics.json"));
  const editions = (Array.isArray(index.editions) ? index.editions : [])
    .filter((edition) => edition && edition.id && edition.acronym && edition.year)
    .sort((a, b) => (a.id < b.id ? -1 : a.id > b.id ? 1 : 0));
  const target = join(dataDir, "split");
  rmSync(target, { recursive: true, force: true });
  mkdirSync(join(target, "m"), { recursive: true });
  mkdirSync(join(target, "y"), { recursive: true });

  const byMonth = new Map();
  const byYear = new Map();
  const add = (map, key, row) => {
    if (!map.has(key)) map.set(key, []);
    map.get(key).push(row);
  };
  let undated = 0;
  for (const edition of editions) {
    const months = monthsOf(edition);
    if (!months.length) undated += 1;
    const row = encodeEdition(edition, CALENDAR_DROP);
    for (const month of months) add(byMonth, month, row);
    for (const year of new Set(months.map((month) => month.slice(0, 4)))) add(byYear, year, row);
  }
  const write = (name, value) => writeFileSync(join(target, name), JSON.stringify(value));
  for (const [month, rows] of byMonth) write(`m/${month}.json`, { editions: rows });
  for (const [year, rows] of byYear) write(`y/${year}.json`, { editions: rows });
  write("search.json", { editions: editions.map((edition) => encodeEdition(edition, SEARCH_DROP)) });

  // Field rating tables (MSAR) are not offered in the rank filter.
  const offered = filters.tierSources(sources(rankings));
  const counts = (keyOf) => [...filters.countValues(editions, keyOf)];
  const ranks = {};
  for (const source of offered) ranks[source.id] = filters.rankValues(editions, source.id, rankings);
  const sortedObject = (map) => Object.fromEntries([...map].sort(([a], [b]) => (a < b ? -1 : 1)).map(([key, rows]) => [key, rows.length]));
  const version = createHash("sha256")
    .update(readFileSync(join(dataDir, "index.json")))
    .update(rankings ? JSON.stringify(rankings) : "")
    .update(topicsFile ? JSON.stringify(topicsFile) : "")
    .digest("hex")
    .slice(0, 12);
  write("manifest.json", {
    schema_version: 1,
    version,
    generated_at: index.generated_at || null,
    data_updated_at: index.data_updated_at || null,
    demo: Boolean(index.demo),
    counts: { editions: editions.length, undated },
    topics: (topicsFile && Array.isArray(topicsFile.topics) && topicsFile.topics) || [],
    rankings: compactRankings(rankings),
    facets: {
      topics: counts(filters.topicsOf),
      countries: counts(filters.countryKeys),
      ranks,
    },
    months: sortedObject(byMonth),
    years: sortedObject(byYear),
  });
  return { editions: editions.length, months: byMonth.size, years: byYear.size };
}

/**
 * Load the site modules the counts need and write the split files.
 *
 * Parameters
 * ----------
 * dataDir
 *     Folder with the data, by default web/public/data.
 *
 * Returns
 * -------
 * A promise of the summary of :func:`buildChunks`.
 */
export async function run(dataDir = join(root, "web", "public", "data")) {
  const { register } = await import("node:module");
  register("./lib/json_hook.js", import.meta.url);
  const filters = await import("../web/src/filters.js");
  const { rankSources } = await import("../web/src/data.js");
  const summary = buildChunks(dataDir, filters, rankSources);
  console.log(`split: ${summary.editions} editions in ${summary.months} months and ${summary.years} years -> ${join(dataDir, "split")}`);
  return summary;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  await run(process.argv[2]);
}

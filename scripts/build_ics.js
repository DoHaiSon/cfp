/**
 * Write one .ics calendar per conference series into web/public/ics.
 *
 * Reads the data that scripts/prepare_data.js copied into web/public/data,
 * so run that first. The site address for links back comes from the
 * environment variable SITE_URL.
 *
 * Usage: node scripts/build_ics.js
 */
import { existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { isSafeSeriesId, seriesCalendars, typeLabelsFrom } from "../web/src/series_ics.js";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const dataDir = join(root, "web", "public", "data");
const target = join(root, "web", "public", "ics");
const DEFAULT_SITE_URL = "https://dohaison.github.io/cfp/";

/**
 * Country names in English, with the code itself as fallback.
 *
 * Returns
 * -------
 * A function from a country code to its name.
 */
function englishCountryName() {
  let names = null;
  try {
    names = new Intl.DisplayNames(["en"], { type: "region" });
  } catch {
    names = null;
  }
  return (code) => {
    try {
      return (names && names.of(code)) || code;
    } catch {
      return code;
    }
  };
}

function readJson(file) {
  return JSON.parse(readFileSync(file, "utf8"));
}

/**
 * Edition records to build from: the detail file of each edition listed in
 * the index, or its summary when there is no detail file.
 *
 * Parameters
 * ----------
 * index
 *     The parsed index.json.
 *
 * Returns
 * -------
 * A list of edition records.
 */
function loadEditions(index) {
  const editions = [];
  for (const summary of Array.isArray(index.editions) ? index.editions : []) {
    if (!summary || typeof summary.id !== "string") continue;
    const file = join(dataDir, "editions", `${summary.id}.json`);
    let record = summary;
    if (/^[a-z0-9][a-z0-9-]*$/.test(summary.id) && existsSync(file)) {
      try {
        record = { ...summary, ...readJson(file) };
      } catch (error) {
        console.warn(`ics: could not read ${file}: ${error.message}; using the index summary`);
      }
    }
    editions.push(record);
  }
  return editions;
}

function main() {
  const indexFile = join(dataDir, "index.json");
  if (!existsSync(indexFile)) {
    console.error(`ics: ${indexFile} is missing, run scripts/prepare_data.js first`);
    process.exit(1);
  }
  const index = readJson(indexFile);
  const labels = typeLabelsFrom(readJson(join(root, "web", "locales", "en.json")));
  const siteUrl = process.env.SITE_URL || DEFAULT_SITE_URL;
  let stamp = index.generated_at;
  if (!stamp || Number.isNaN(new Date(stamp).getTime())) {
    console.warn("ics: index.json has no generated_at, using the current time as DTSTAMP");
    stamp = new Date().toISOString();
  }

  const editions = loadEditions(index).filter((edition) => {
    if (edition.series_id === null || edition.series_id === undefined) return false;
    if (isSafeSeriesId(edition.series_id)) return true;
    console.warn(`ics: skipping ${edition.id}, series id ${JSON.stringify(edition.series_id)} is not safe as a file name`);
    return false;
  });
  const calendars = seriesCalendars(editions, { labels, siteUrl, stamp, countryName: englishCountryName(), locale: "en" });

  rmSync(target, { recursive: true, force: true });
  mkdirSync(target, { recursive: true });
  for (const [seriesId, text] of calendars) writeFileSync(join(target, `${seriesId}.ics`), text);
  console.log(`ics: wrote ${calendars.size} calendars to web/public/ics`);
}

main();

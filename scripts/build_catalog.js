/**
 * Write web/public/catalog.json, the list of conferences known from ranking
 * tables, so search can tell a user that a conference exists even when no
 * source has dates for it yet.
 *
 * Reads the CORE portal exports in data/raw/rankings (no header; columns are
 * id, title, acronym, source, rank and so on). data/public/rankings.json only
 * covers series that already have editions, so it gives the order of the
 * sources and not the rows. Each conference (by portal id) appears once,
 * taken from the newest source that lists it: ICORE2026, then CORE2023, and
 * so on down to ERA2010.
 *
 * Output rows are ``{ "acronym", "name", "rank", "source" }``, sorted by
 * acronym. ``rank`` is ``null`` when the table gives none.
 *
 * Usage: node scripts/build_catalog.js
 */
import { existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import { basename, dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const rankingsDir = join(root, "data", "raw", "rankings");
const rankingsJson = join(root, "data", "public", "rankings.json");
const target = join(root, "web", "public", "catalog.json");

/**
 * Parse CSV text with quoted fields.
 *
 * Parameters
 * ----------
 * text
 *     CSV content.
 *
 * Returns
 * -------
 * A list of rows, each a list of cells.
 */
export function parseCsv(text) {
  const rows = [];
  let row = [];
  let cell = "";
  let quoted = false;
  const source = text.replace(/^﻿/, "");
  for (let i = 0; i < source.length; i += 1) {
    const char = source[i];
    if (quoted) {
      if (char === '"' && source[i + 1] === '"') {
        cell += '"';
        i += 1;
      } else if (char === '"') {
        quoted = false;
      } else {
        cell += char;
      }
    } else if (char === '"') {
      quoted = true;
    } else if (char === ",") {
      row.push(cell);
      cell = "";
    } else if (char === "\n" || char === "\r") {
      if (char === "\r" && source[i + 1] === "\n") i += 1;
      row.push(cell);
      if (row.length > 1 || row[0] !== "") rows.push(row);
      row = [];
      cell = "";
    } else {
      cell += char;
    }
  }
  if (cell !== "" || row.length) {
    row.push(cell);
    rows.push(row);
  }
  return rows;
}

/**
 * Source ids from newest to oldest.
 *
 * The order of ``sources`` in rankings.json is used when it exists. Without
 * it, CORE tables come first, newest first, then the others.
 *
 * Parameters
 * ----------
 * available
 *     Source ids that have a CSV file.
 *
 * Returns
 * -------
 * The ids in order.
 */
function sourceOrder(available) {
  let listed = [];
  if (existsSync(rankingsJson)) {
    try {
      const rankings = JSON.parse(readFileSync(rankingsJson, "utf8"));
      listed = (rankings.sources || []).map((source) => source.id).filter((id) => available.includes(id));
    } catch {
      listed = [];
    }
  }
  const year = (id) => Number((id.match(/(\d{4})$/) || [0, 0])[1]);
  const core = (id) => /CORE/i.test(id);
  const rest = available
    .filter((id) => !listed.includes(id))
    .sort((a, b) => Number(core(b)) - Number(core(a)) || year(b) - year(a) || a.localeCompare(b));
  return [...listed, ...rest];
}

const clean = (text) => String(text ?? "").replace(/\s+/g, " ").trim();

/**
 * Build the catalog rows.
 *
 * Returns
 * -------
 * The list of rows, sorted by acronym then name.
 */
export function buildCatalog() {
  if (!existsSync(rankingsDir)) return [];
  const files = readdirSync(rankingsDir).filter((name) => name.toLowerCase().endsWith(".csv"));
  const available = files.map((name) => basename(name, ".csv"));
  const seenIds = new Set();
  const seenNames = new Set();
  const rows = [];
  for (const source of sourceOrder(available)) {
    const text = readFileSync(join(rankingsDir, `${source}.csv`), "utf8");
    for (const cells of parseCsv(text)) {
      if (cells.length < 5) continue;
      const id = clean(cells[0]);
      const name = clean(cells[1]);
      const acronym = clean(cells[2]);
      if (!name || id.toLowerCase() === "id") continue;
      const nameKey = `${acronym.toLowerCase()}|${name.toLowerCase()}`;
      if ((id && seenIds.has(id)) || seenNames.has(nameKey)) continue;
      if (id) seenIds.add(id);
      seenNames.add(nameKey);
      rows.push({ acronym, name, rank: clean(cells[4]) || null, source });
    }
  }
  rows.sort((a, b) => a.acronym.localeCompare(b.acronym, "en", { sensitivity: "base" })
    || a.name.localeCompare(b.name, "en", { sensitivity: "base" }));
  return rows;
}

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  const rows = buildCatalog();
  mkdirSync(dirname(target), { recursive: true });
  writeFileSync(target, `${JSON.stringify(rows)}\n`);
  console.log(`catalog: ${rows.length} conferences -> web/public/catalog.json`);
}

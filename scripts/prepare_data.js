/**
 * Copy the data the site serves into web/public/data.
 *
 * Real data from data/public is used when its index has editions. Otherwise
 * the sample data in web/fixtures is copied and marked as demo data, so the
 * site shows its "sample data" banner.
 *
 * Usage: node scripts/prepare_data.js [--fixtures]
 */
import { cpSync, existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const target = join(root, "web", "public", "data");

/**
 * Whether a folder holds a usable index.json with at least one edition.
 *
 * Parameters
 * ----------
 * folder
 *     Folder to check.
 *
 * Returns
 * -------
 * True when the index exists and lists editions.
 */
function hasEditions(folder) {
  const file = join(folder, "index.json");
  if (!existsSync(file)) return false;
  try {
    const index = JSON.parse(readFileSync(file, "utf8"));
    return Array.isArray(index.editions) && index.editions.length > 0;
  } catch {
    return false;
  }
}

const forceFixtures = process.argv.includes("--fixtures");
const realData = join(root, "data", "public");
const useReal = !forceFixtures && hasEditions(realData);
const source = useReal ? realData : join(root, "web", "fixtures");

rmSync(target, { recursive: true, force: true });
mkdirSync(dirname(target), { recursive: true });
cpSync(source, target, { recursive: true });
if (!useReal) {
  const indexFile = join(target, "index.json");
  const index = JSON.parse(readFileSync(indexFile, "utf8"));
  index.demo = true;
  writeFileSync(indexFile, JSON.stringify(index));
}
console.log(`data: ${useReal ? "data/public" : "web/fixtures (sample)"} -> web/public/data`);

// The small files a first visit loads, made from the data just copied.
const { run } = await import("./build_chunks.js");
await run(target);

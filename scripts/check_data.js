/**
 * Check the published data in data/public against the JSON Schemas.
 *
 * Validates index.json, rankings.json, topics.json and every file in
 * editions/ with the schema of the same kind in schemas/. Prints a short
 * summary and exits with code 1 when any file is missing, unreadable or
 * invalid. When data/public has no index or no editions yet, it prints a
 * notice and exits with code 0, because the site then uses sample data.
 *
 * Usage: node scripts/check_data.js [folder]
 */
import Ajv from "ajv/dist/2020.js";
import addFormats from "ajv-formats";
import { existsSync, readFileSync, readdirSync } from "node:fs";
import { dirname, join, relative, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const schemaDir = join(root, "schemas");
const dataDir = process.argv[2] ? resolve(process.argv[2]) : join(root, "data", "public");

/** Errors shown per file before the rest is only counted. */
const ERRORS_PER_FILE = 5;

/**
 * Read and parse a JSON file.
 *
 * Parameters
 * ----------
 * file
 *     Path of the file.
 *
 * Returns
 * -------
 * An object with ``value`` on success or ``error`` (a message) on failure.
 */
function readJson(file) {
  try {
    return { value: JSON.parse(readFileSync(file, "utf8")) };
  } catch (error) {
    return { error: error.message };
  }
}

/**
 * Load every schema in schemas/ into one validator, so that schemas can
 * refer to each other by ``$id``.
 *
 * Returns
 * -------
 * An object with ``ajv`` and ``validators``, a ``Map`` from file name
 * (for example ``index.schema.json``) to its compiled function.
 */
function loadSchemas() {
  const ajv = new Ajv({ allErrors: true, strict: false });
  addFormats(ajv);
  const schemas = [];
  for (const name of readdirSync(schemaDir).filter((file) => file.endsWith(".schema.json")).sort()) {
    const schema = JSON.parse(readFileSync(join(schemaDir, name), "utf8"));
    ajv.addSchema(schema, name);
    schemas.push(name);
  }
  const validators = new Map(schemas.map((name) => [name, ajv.getSchema(name)]));
  return { ajv, validators };
}

/**
 * Format the errors of one validation.
 *
 * Parameters
 * ----------
 * errors
 *     Ajv's error list.
 *
 * Returns
 * -------
 * Lines of text, at most ``ERRORS_PER_FILE`` plus a count of the rest.
 */
function formatErrors(errors) {
  const lines = (errors || []).slice(0, ERRORS_PER_FILE).map((error) => {
    const where = error.instancePath || "(root)";
    const extra = error.params && error.params.additionalProperty ? ` (${error.params.additionalProperty})` : "";
    return `    ${where} ${error.message}${extra}`;
  });
  const rest = (errors || []).length - ERRORS_PER_FILE;
  if (rest > 0) lines.push(`    and ${rest} more`);
  return lines;
}

/**
 * Whether the index lists at least one edition.
 *
 * Parameters
 * ----------
 * index
 *     Parsed index.json, or undefined.
 *
 * Returns
 * -------
 * True when ``editions`` is a list that is not empty.
 */
function hasEditions(index) {
  return Boolean(index && Array.isArray(index.editions) && index.editions.length > 0);
}

/**
 * Run the check and set the exit code.
 */
function main() {
  const indexFile = join(dataDir, "index.json");
  const editionDir = join(dataDir, "editions");
  const shown = relative(root, dataDir) || ".";

  if (!existsSync(indexFile)) {
    console.log(`check:data: ${shown}/index.json does not exist yet, nothing to check (the site uses sample data).`);
    return 0;
  }
  const index = readJson(indexFile);
  const editionFiles = existsSync(editionDir)
    ? readdirSync(editionDir).filter((file) => file.endsWith(".json")).sort()
    : [];
  if (!index.error && !hasEditions(index.value) && editionFiles.length === 0) {
    console.log(`check:data: ${shown} has no editions yet, nothing to check (the site uses sample data).`);
    return 0;
  }

  const { validators } = loadSchemas();
  const checks = [
    ["index.schema.json", "index.json"],
    ["rankings.schema.json", "rankings.json"],
    ["topics.schema.json", "topics.json"],
    ...editionFiles.map((file) => ["edition.schema.json", `editions/${file}`]),
  ];

  const failures = [];
  const counts = new Map();
  for (const [schemaName, name] of checks) {
    const validate = validators.get(schemaName);
    if (!validate) {
      failures.push([name, [`    schema ${schemaName} is missing`]]);
      continue;
    }
    const file = join(dataDir, name);
    if (!existsSync(file)) {
      failures.push([name, ["    file is missing"]]);
      continue;
    }
    const parsed = name === "index.json" ? index : readJson(file);
    if (parsed.error) {
      failures.push([name, [`    not valid JSON: ${parsed.error}`]]);
      continue;
    }
    counts.set(schemaName, (counts.get(schemaName) || 0) + 1);
    if (!validate(parsed.value)) failures.push([name, formatErrors(validate.errors)]);
  }

  // Every edition in the index should have its detail file.
  if (!index.error && hasEditions(index.value)) {
    const present = new Set(editionFiles.map((file) => file.replace(/\.json$/, "")));
    const missing = index.value.editions.map((edition) => edition && edition.id).filter((id) => id && !present.has(id));
    if (missing.length) {
      const sample = missing.slice(0, ERRORS_PER_FILE).join(", ");
      const rest = missing.length > ERRORS_PER_FILE ? ` and ${missing.length - ERRORS_PER_FILE} more` : "";
      failures.push(["editions/", [`    ${missing.length} editions of the index have no detail file: ${sample}${rest}`]]);
    }
  }

  const editionsInIndex = !index.error && hasEditions(index.value) ? index.value.editions.length : 0;
  console.log(`check:data: ${shown}`);
  console.log(`  index.json editions: ${editionsInIndex}`);
  console.log(`  edition files: ${editionFiles.length}`);
  console.log(`  files checked: ${checks.length}, failed: ${failures.length}`);
  for (const [name, lines] of failures) {
    console.error(`  FAIL ${name}`);
    for (const line of lines) console.error(line);
  }
  if (failures.length) {
    console.error("check:data: the data does not match the schemas.");
    return 1;
  }
  console.log("check:data: all files match the schemas.");
  return 0;
}

process.exitCode = main();

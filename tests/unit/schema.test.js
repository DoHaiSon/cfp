import Ajv from "ajv/dist/2020.js";
import addFormats from "ajv-formats";
import { readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";

const root = join(import.meta.dirname, "../..");
const schema = (name) => JSON.parse(readFileSync(join(root, "schemas", name), "utf8"));
const json = (path) => JSON.parse(readFileSync(path, "utf8"));

describe("sample data", () => {
  const ajv = new Ajv({ allErrors: true, strict: false });
  addFormats(ajv);
  const fixtures = join(root, "web", "fixtures");

  it("matches the published schemas", () => {
    const checks = [
      ["index.schema.json", join(fixtures, "index.json")],
      ["rankings.schema.json", join(fixtures, "rankings.json")],
      ["topics.schema.json", join(fixtures, "topics.json")],
    ];
    for (const name of readdirSync(join(fixtures, "editions"))) checks.push(["edition.schema.json", join(fixtures, "editions", name)]);
    const validators = new Map();
    for (const [schemaName, file] of checks) {
      if (!validators.has(schemaName)) validators.set(schemaName, ajv.compile(schema(schemaName)));
      const validate = validators.get(schemaName);
      const ok = validate(json(file));
      expect(ok, `${file}: ${ajv.errorsText(validate.errors)}`).toBe(true);
    }
  });
});

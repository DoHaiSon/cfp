/**
 * The "Updated" date in the footer: the time the data last changed, not the
 * time of the last run.
 */
import Ajv from "ajv/dist/2020.js";
import { cpSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { afterAll, beforeAll, describe, expect, it } from "vitest";
import { buildChunks } from "../../scripts/build_chunks.js";
import { dataUpdatedAt, loadAll, loadManifest, rankSources } from "../../web/src/data.js";
import * as filters from "../../web/src/filters.js";

const root = join(import.meta.dirname, "../..");
const json = (path) => JSON.parse(readFileSync(path, "utf8"));

describe("dataUpdatedAt", () => {
  it("reads the time the data changed over the run time", () => {
    expect(dataUpdatedAt({ generated_at: "2026-12-24T03:00:00Z", data_updated_at: "2026-12-17T03:00:00Z" }))
      .toBe("2026-12-17T03:00:00Z");
  });

  it("falls back to the run time for data written before the field", () => {
    expect(dataUpdatedAt({ generated_at: "2026-12-17T03:00:00Z" })).toBe("2026-12-17T03:00:00Z");
    expect(dataUpdatedAt({ generated_at: "2026-12-17T03:00:00Z", data_updated_at: null })).toBe("2026-12-17T03:00:00Z");
  });

  it("gives null with neither", () => {
    expect(dataUpdatedAt({})).toBeNull();
    expect(dataUpdatedAt(null)).toBeNull();
  });
});

describe("the date in the built files", () => {
  let dir;
  const index = json(join(root, "web", "fixtures", "index.json"));
  const fakeFetch = async (path) => {
    const file = join(dir, path.replace(/^\.\/data\//, "").replace(/\?.*$/, ""));
    try {
      return { ok: true, status: 200, json: async () => json(file) };
    } catch {
      return { ok: false, status: 404, json: async () => null };
    }
  };

  beforeAll(() => {
    dir = mkdtempSync(join(tmpdir(), "cfp-updated-"));
    cpSync(join(root, "web", "fixtures"), dir, { recursive: true });
    writeFileSync(join(dir, "index.json"), JSON.stringify({
      ...index, generated_at: "2026-12-24T03:00:00Z", data_updated_at: "2026-12-17T03:00:00Z",
    }));
    buildChunks(dir, filters, rankSources);
  });
  afterAll(() => rmSync(dir, { recursive: true, force: true }));

  it("carries data_updated_at into the manifest, which the schema accepts", async () => {
    const manifest = json(join(dir, "split", "manifest.json"));
    expect(manifest.data_updated_at).toBe("2026-12-17T03:00:00Z");
    expect(manifest.generated_at).toBe("2026-12-24T03:00:00Z");
    const ajv = new Ajv({ allErrors: true, strict: false });
    const valid = ajv.compile(json(join(root, "schemas", "split_manifest.schema.json")));
    expect(valid(manifest), ajv.errorsText(valid.errors)).toBe(true);
    expect(dataUpdatedAt(await loadManifest(fakeFetch))).toBe("2026-12-17T03:00:00Z");
  });

  it("gives the index loader the same date", async () => {
    const data = await loadAll(fakeFetch);
    expect(data.dataUpdatedAt).toBe("2026-12-17T03:00:00Z");
    expect(data.generatedAt).toBe("2026-12-24T03:00:00Z");
  });

  it("is in the index schema", () => {
    const ajv = new Ajv({ allErrors: true, strict: false });
    const valid = ajv.compile(json(join(root, "schemas", "index.schema.json")));
    expect(valid(json(join(dir, "index.json"))), ajv.errorsText(valid.errors)).toBe(true);
  });
});

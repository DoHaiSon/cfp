/**
 * The split data: the short edition form, the files the build writes and
 * the store that loads them a part at a time.
 */
import Ajv from "ajv/dist/2020.js";
import { cpSync, existsSync, mkdtempSync, readFileSync, readdirSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { afterAll, beforeAll, describe, expect, it } from "vitest";
import { buildChunks } from "../../scripts/build_chunks.js";
import { createStore, loadManifest, rankSources } from "../../web/src/data.js";
import { CALENDAR_DROP, addMonths, decodeEdition, encodeEdition, monthRange, monthsOf } from "../../web/src/data_codec.js";
import * as filters from "../../web/src/filters.js";
import { edition } from "./helpers.js";

const root = join(import.meta.dirname, "../..");
const json = (path) => JSON.parse(readFileSync(path, "utf8"));

/**
 * What decoding should give back: the summary without the dropped and
 * ``null`` fields, every milestone with a track and an extension count.
 */
function expected(summary, drop = []) {
  const result = {};
  for (const [key, value] of Object.entries(summary)) {
    if (drop.includes(key) || value === null || value === undefined) continue;
    result[key] = key === "milestones"
      ? value.filter(Boolean).map((milestone) => ({ at: null, type: null, status: null, track: "main", extended_count: 0, ...milestone }))
      : value;
  }
  return result;
}

describe("short edition form", () => {
  const sets = [json(join(root, "web", "fixtures", "index.json")).editions];
  const real = join(root, "data", "public", "index.json");
  if (existsSync(real)) sets.push(json(real).editions);

  it("gives back every field of the sample and real editions", () => {
    for (const editions of sets) {
      for (const summary of editions) {
        expect(decodeEdition(encodeEdition(summary))).toEqual(expected(summary));
        expect(decodeEdition(encodeEdition(summary, CALENDAR_DROP))).toEqual(expected(summary, CALENDAR_DROP));
      }
    }
  });

  it("keeps plain values and unknown fields as they are", () => {
    const summary = edition({ kind: "workshop", topics: ["ai"], country: "VN", extra: { a: 1 } });
    expect(decodeEdition(encodeEdition(summary))).toEqual(expected(summary));
  });
});

describe("months of an edition", () => {
  it("lists the months of milestones and of the event days", () => {
    const summary = edition({
      start: "2027-06-29",
      end: "2027-07-02",
      milestones: [{ type: "submission", at: "2027-02-15T23:59:00-12:00" }, { type: "notification", at: null }],
    });
    expect(monthsOf(summary)).toEqual(["2027-02", "2027-06", "2027-07"]);
  });

  it("gives nothing for an edition without dates", () => {
    expect(monthsOf(edition({ start: null, end: null, milestones: [] }))).toEqual([]);
  });

  it("counts months across a year end", () => {
    expect(addMonths("2026-12", 1)).toBe("2027-01");
    expect(addMonths("2027-01", -1)).toBe("2026-12");
    expect(monthRange("2026-11", "2027-02")).toEqual(["2026-11", "2026-12", "2027-01", "2027-02"]);
  });
});

describe("split files and the store", () => {
  let dir;
  let summary;
  const source = join(root, "web", "fixtures");
  const editions = json(join(source, "index.json")).editions;
  const rankings = json(join(source, "rankings.json"));

  beforeAll(() => {
    dir = mkdtempSync(join(tmpdir(), "cfp-split-"));
    cpSync(source, dir, { recursive: true });
    summary = buildChunks(dir, filters, rankSources);
  });
  afterAll(() => rmSync(dir, { recursive: true, force: true }));

  /** A fetch that serves the built folder as ``./data/``. */
  const fetched = [];
  const fakeFetch = async (path) => {
    const file = join(dir, path.replace(/^\.\/data\//, "").replace(/\?.*$/, ""));
    fetched.push(path);
    if (!existsSync(file)) return { ok: false, status: 404, json: async () => null };
    return { ok: true, status: 200, json: async () => json(file) };
  };

  it("matches the schemas", () => {
    const ajv = new Ajv({ allErrors: true, strict: false });
    const manifest = ajv.compile(json(join(root, "schemas", "split_manifest.schema.json")));
    const chunk = ajv.compile(json(join(root, "schemas", "split_chunk.schema.json")));
    expect(manifest(json(join(dir, "split", "manifest.json"))), ajv.errorsText(manifest.errors)).toBe(true);
    const parts = [
      "search.json",
      ...readdirSync(join(dir, "split", "m")).map((name) => `m/${name}`),
      ...readdirSync(join(dir, "split", "y")).map((name) => `y/${name}`),
    ];
    for (const name of parts) expect(chunk(json(join(dir, "split", name))), `${name}: ${ajv.errorsText(chunk.errors)}`).toBe(true);
  });

  it("puts each edition in every month it has a date in", () => {
    expect(summary.editions).toBe(editions.length);
    const manifest = json(join(dir, "split", "manifest.json"));
    for (const one of editions) {
      for (const month of monthsOf(one)) {
        const ids = json(join(dir, "split", "m", `${month}.json`)).editions.map((row) => row.i);
        expect(ids).toContain(one.id);
        expect(manifest.months[month]).toBe(ids.length);
      }
    }
  });

  it("counts the filter values over every edition", () => {
    const manifest = json(join(dir, "split", "manifest.json"));
    expect(new Map(manifest.facets.topics)).toEqual(filters.countValues(editions, filters.topicsOf));
    expect(new Map(manifest.facets.countries)).toEqual(filters.countValues(editions, filters.countryKeys));
    for (const rank of rankSources(rankings)) {
      if (filters.isRatingFamily(rank.family)) {
        expect(manifest.facets.ranks[rank.id]).toBeUndefined();
        continue;
      }
      expect(manifest.facets.ranks[rank.id]).toEqual(filters.rankValues(editions, rank.id, rankings));
    }
  });

  it("filters loaded months as the whole data would", async () => {
    const manifest = await loadManifest(fakeFetch);
    const store = createStore(manifest, fakeFetch);
    const month = Object.keys(manifest.months).sort((a, b) => manifest.months[b] - manifest.months[a])[0];
    expect(store.covers({ months: [month] })).toBe(false);
    await store.loadMonths([month]);
    expect(store.covers({ months: [month] })).toBe(true);
    const state = filters.defaultFilters(rankSources(rankings)[0].id);
    const context = { rankings, rankSource: state.rankSource, now: new Date("2026-12-17T00:00:00Z") };
    const inMonth = (list) => list.filter((one) => monthsOf(one).includes(month)).map((one) => one.id).sort();
    const loaded = filters.applyFilters(store.editions(), state, { ...context, rankings: manifest.rankings });
    expect(inMonth(loaded)).toEqual(inMonth(filters.applyFilters(editions, state, context)));
  });

  it("loads a year, search and single editions once", async () => {
    const manifest = await loadManifest(fakeFetch);
    const store = createStore(manifest, fakeFetch);
    const year = Object.keys(manifest.years)[0];
    fetched.length = 0;
    await Promise.all([store.loadYear(year), store.loadYear(year)]);
    expect(fetched.filter((path) => path.includes(`/y/${year}.json`))).toHaveLength(1);
    expect(store.covers({ year })).toBe(true);
    expect(store.covers({ months: [`${year}-01`] })).toBe(true);

    const outside = editions.find((one) => !monthsOf(one).some((month) => month.startsWith(year)));
    if (outside) {
      const found = await store.findEdition(outside.id);
      expect(found.id).toBe(outside.id);
    }
    await store.loadSearch();
    expect(store.searchLoaded()).toBe(true);
    expect(store.editions()).toHaveLength(editions.length);
    expect(store.byId.get(editions[0].id).name).toBe(editions[0].name);
    await expect(store.findEdition("no-such-edition")).rejects.toThrow();
  });
});

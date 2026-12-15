import { describe, expect, it } from "vitest";
import {
  UNKNOWN, UNRANKED, activeFilterCount, applyFilters, countValues, countryKey, defaultFilters, foldText, rankBucket, rankIn,
} from "../../web/src/filters.js";
import { edition } from "./helpers.js";

const now = new Date("2027-01-15T00:00:00Z");
const run = (editions, changes, context = {}) => applyFilters(editions, { ...defaultFilters("ICORE2026"), ...changes }, { now, ...context });

describe("search", () => {
  it("ignores case and accents", () => {
    expect(foldText("Hội Nghị ĐHQG")).toBe("hoi nghi dhqg");
    const list = [edition({ name: "Hội nghị Khoa học Đà Nẵng" })];
    expect(run(list, { q: "da nang" })).toHaveLength(1);
    expect(run(list, { q: "HOI NGHI" })).toHaveLength(1);
    expect(run(list, { q: "hue" })).toHaveLength(0);
  });

  it("needs every word, in any field", () => {
    const list = [edition()];
    expect(run(list, { q: "test hanoi" })).toHaveLength(1);
    expect(run(list, { q: "test paris" })).toHaveLength(0);
  });
});

describe("rank", () => {
  it("sorts ranks into buckets", () => {
    expect(rankBucket("A*")).toBe("A*");
    expect(rankBucket(" b ")).toBe("B");
    expect(rankBucket("National: Iran")).toBe(UNRANKED);
    expect(rankBucket(null)).toBe(UNKNOWN);
  });

  it("reads other sources from rankings.json", () => {
    const rankings = { series: { test: { ranks: { CORE2023: { rank: "B", match: "exact_acronym" } } } } };
    expect(rankIn(edition(), "ICORE2026", rankings)).toBe("A");
    expect(rankIn(edition(), "CORE2023", rankings)).toBe("B");
    expect(rankIn(edition(), "CORE2021", rankings)).toBe(null);
    const list = [edition()];
    expect(run(list, { rankSource: "CORE2023", ranks: ["B"] }, { rankings })).toHaveLength(1);
    expect(run(list, { rankSource: "CORE2023", ranks: ["A"] }, { rankings })).toHaveLength(0);
    expect(run(list, { rankSource: "CORE2021", ranks: [UNKNOWN] }, { rankings })).toHaveLength(1);
  });
});

describe("topic, place, kind and publisher", () => {
  const list = [
    edition({ id: "a" }),
    edition({ id: "b", topics: { value: [], status: "unknown" }, country: { value: null, status: "unknown" }, kind: "workshop", publisher: null }),
    edition({ id: "c", country: { value: "ONLINE", status: "resolved" }, topics: { value: ["networking"], status: "resolved" } }),
  ];
  const ids = (result) => result.map((item) => item.id);

  it("filters topics, with unknown", () => {
    expect(ids(run(list, { topics: ["signal-processing"] }))).toEqual(["a"]);
    expect(ids(run(list, { topics: [UNKNOWN, "networking"] }))).toEqual(["b", "c"]);
  });

  it("filters countries and continents, with online and unknown", () => {
    expect(countryKey(list[1])).toBe(UNKNOWN);
    expect(ids(run(list, { countries: ["VN"] }))).toEqual(["a"]);
    expect(ids(run(list, { countries: ["ONLINE", UNKNOWN] }))).toEqual(["b", "c"]);
    expect(ids(run(list, { continents: ["AS"] }))).toEqual(["a"]);
    expect(ids(run(list, { continents: ["EU"] }))).toEqual([]);
  });

  it("filters kind and publisher", () => {
    expect(ids(run(list, { kinds: ["workshop"] }))).toEqual(["b"]);
    expect(ids(run(list, { publishers: [UNKNOWN] }))).toEqual(["b"]);
    expect(countValues(list, (item) => item.publisher || UNKNOWN).get("IEEE")).toBe(2);
  });
});

describe("dates and status", () => {
  const list = [
    edition({ id: "past", milestones: [{ type: "submission", at: "2026-12-01T23:59:00Z", status: "confirmed", extended_count: 0 }] }),
    edition({ id: "open", milestones: [{ type: "submission", at: "2027-03-01T23:59:00Z", status: "confirmed", extended_count: 2 }] }),
    edition({ id: "tbd", milestones: [{ type: "submission", at: null, status: "tbd", extended_count: 0 }] }),
  ];
  const ids = (result) => result.map((item) => item.id);

  it("keeps only open calls", () => {
    expect(ids(run(list, { open: true }))).toEqual(["open"]);
  });

  it("filters by deadline period", () => {
    expect(ids(run(list, { from: "2027-02-01", to: "2027-03-31" }))).toEqual(["open"]);
    expect(ids(run(list, { to: "2026-12-31" }))).toEqual(["past"]);
  });

  it("keeps extended calls", () => {
    expect(ids(run(list, { extended: true }))).toEqual(["open"]);
  });

  it("hides flagged listings unless asked", () => {
    const flagged = [edition({ id: "j", flags: ["journal"] }), edition({ id: "ok", flags: ["deadline_after_event"] })];
    expect(ids(run(flagged, {}))).toEqual(["ok"]);
    expect(ids(run(flagged, { hideFlagged: false }))).toEqual(["j", "ok"]);
  });
});

describe("counts and speed", () => {
  it("counts active filters", () => {
    expect(activeFilterCount(defaultFilters("ICORE2026"))).toBe(0);
    expect(activeFilterCount({ ...defaultFilters(), q: "x", ranks: ["A"], from: "2027-01-01", to: "2027-02-01", hideFlagged: false })).toBe(4);
  });

  it("filters 5000 editions in under 100 ms", () => {
    const topics = ["signal-processing", "networking", "machine-learning", "security"];
    const countries = ["VN", "US", "FR", "JP", "AU", null];
    const list = Array.from({ length: 5000 }, (_, index) => edition({
      id: `e${index}`,
      acronym: `CONF${index}`,
      name: `International Conference number ${index} on Things`,
      topics: { value: [topics[index % 4]], status: "resolved" },
      country: countries[index % 6] ? { value: countries[index % 6], status: "resolved" } : { value: null, status: "unknown" },
      rank_latest: { source: "ICORE2026", rank: ["A*", "A", "B", "C", null][index % 5], match: "exact_acronym" },
    }));
    const state = {
      ...defaultFilters("ICORE2026"), q: "conference things", ranks: ["A", "B"], topics: ["networking", "security"],
      continents: ["AS", "EU"], from: "2027-01-01", to: "2027-12-31",
    };
    applyFilters(list, state, { now });
    const started = performance.now();
    const result = applyFilters(list, state, { now });
    const took = performance.now() - started;
    expect(result.length).toBeGreaterThan(0);
    expect(took).toBeLessThan(100);
  });
});

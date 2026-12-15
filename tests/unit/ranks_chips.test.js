import { describe, expect, it } from "vitest";
import { FILTER_CHIPS, chipSummary, clearChip, toggleType } from "../../web/src/filter_chips.js";
import {
  UNKNOWN, UNRANKED, applyFilters, compareRanks, defaultFilters, rankBucket, rankFamily, rankValues, usesLetterScale,
} from "../../web/src/filters.js";
import { MILESTONE_TYPES } from "../../web/src/model.js";
import { dateSummary, daysUntil, jumpTarget, upcomingDeadlines } from "../../web/src/upcoming.js";
import { localDay } from "../../web/src/events.js";
import { edition } from "./helpers.js";

const rankings = {
  sources: [
    { id: "ICORE2026", label: "ICORE 2026", family: "CORE", year: 2026, latest: true, loaded: true },
    { id: "ERA2010", label: "ERA 2010", family: "ERA", year: 2010, latest: true, loaded: true },
    { id: "Qualis2012", label: "Qualis 2012", family: "Qualis", year: 2012, latest: true, loaded: true },
    { id: "MSAR2014", label: "MSAR 2014", family: "MSAR", year: 2014, latest: true, loaded: true },
  ],
  series: {
    a: { ranks: { ICORE2026: { match: "exact_acronym", rank: "A*" }, Qualis2012: { match: "exact_acronym", rank: "B1" } } },
    b: { ranks: { ICORE2026: { match: "exact_acronym", rank: "B" }, Qualis2012: { match: "exact_acronym", rank: "A2" } } },
    c: { ranks: { ICORE2026: { match: "exact_acronym", rank: "National: France" }, Qualis2012: { match: "exact_acronym", rank: "A1" } } },
    d: { ranks: { ICORE2026: { match: "none", rank: null }, Qualis2012: { match: "exact_acronym", rank: "B1" } } },
  },
};
const editions = ["a", "b", "c", "d"].map((id) => edition({ id: `${id}-2027`, series_id: id, acronym: id.toUpperCase(), rank_latest: null }));

describe("rank families", () => {
  it("reads the family of a source, with a guess for CORE-like ids", () => {
    expect(rankFamily("ICORE2026", rankings)).toBe("CORE");
    expect(rankFamily("Qualis2012", rankings)).toBe("Qualis");
    expect(rankFamily("CORE2018", null)).toBe("CORE");
    expect(rankFamily("Something", null)).toBeNull();
    expect(usesLetterScale("CORE")).toBe(true);
    expect(usesLetterScale("era")).toBe(true);
    expect(usesLetterScale(null)).toBe(true);
    expect(usesLetterScale("Qualis")).toBe(false);
  });

  it("keeps the ranks of other scales as they are", () => {
    expect(rankBucket("a1", "Qualis")).toBe("A1");
    expect(rankBucket(" B5 ", "Qualis")).toBe("B5");
    expect(rankBucket("A1", "CORE")).toBe(UNRANKED);
    expect(rankBucket("Unranked", "Qualis")).toBe(UNRANKED);
    expect(rankBucket("National: Brazil", "Qualis")).toBe(UNRANKED);
    expect(rankBucket(null, "Qualis")).toBe(UNKNOWN);
  });

  it("orders letters for CORE, natural order for others, then unranked and unknown", () => {
    const core = ["C", UNKNOWN, "A", UNRANKED, "A*", "B"].sort((a, b) => compareRanks(a, b, "CORE"));
    expect(core).toEqual(["A*", "A", "B", "C", UNRANKED, UNKNOWN]);
    const qualis = ["B10", UNKNOWN, "B2", "A1", UNRANKED, "C", "B1"].sort((a, b) => compareRanks(a, b, "Qualis"));
    expect(qualis).toEqual(["A1", "B1", "B2", "B10", "C", UNRANKED, UNKNOWN]);
  });
});

describe("rankValues", () => {
  it("always offers A* to C for a CORE table", () => {
    expect(rankValues(editions, "ICORE2026", rankings)).toEqual([
      { value: "A*", count: 1 },
      { value: "A", count: 0 },
      { value: "B", count: 1 },
      { value: "C", count: 0 },
      { value: UNRANKED, count: 1 },
      { value: UNKNOWN, count: 1 },
    ]);
  });

  it("offers only the ranks present for another scale", () => {
    expect(rankValues(editions, "Qualis2012", rankings)).toEqual([
      { value: "A1", count: 1 },
      { value: "A2", count: 1 },
      { value: "B1", count: 2 },
      { value: UNRANKED, count: 0 },
      { value: UNKNOWN, count: 0 },
    ]);
    expect(rankValues(editions, "MSAR2014", rankings).map((item) => item.value)).toEqual([UNRANKED, UNKNOWN]);
  });

  it("filters by a rank of another scale", () => {
    const state = { ...defaultFilters("Qualis2012"), ranks: ["B1"] };
    const kept = applyFilters(editions, state, { rankings, now: new Date("2027-01-01T00:00:00Z") });
    expect(kept.map((item) => item.series_id).sort()).toEqual(["a", "d"]);
  });
});

describe("filter chips", () => {
  const labelOf = (key, value) => `${key}:${value}`;

  it("names the chip alone when nothing is chosen", () => {
    expect(chipSummary("topic", defaultFilters("ICORE2026"), labelOf)).toEqual({ label: "Topic", active: false, count: 0 });
    expect(chipSummary("status", defaultFilters("ICORE2026"), labelOf).active).toBe(false);
  });

  it("lists up to two values, then counts them", () => {
    const state = { ...defaultFilters("ICORE2026"), ranks: ["A*", "A"] };
    expect(chipSummary("rank", state, labelOf).label).toBe("Rank: ranks:A*, ranks:A");
    const place = { ...defaultFilters("ICORE2026"), continents: ["EU"], countries: ["VN", "JP"] };
    expect(chipSummary("place", place, labelOf)).toEqual({ label: "Place · 3", active: true, count: 3 });
  });

  it("describes the status switches", () => {
    const state = { ...defaultFilters("ICORE2026"), open: true, hideFlagged: false, from: "2027-01-01" };
    expect(chipSummary("status", state, labelOf).label).toBe("Status · 3");
    expect(chipSummary("status", { ...defaultFilters(null), open: true }, labelOf).label).toBe("Status: Open");
  });

  it("clears only the keys of one chip and keeps the ranking table", () => {
    const state = { ...defaultFilters("Qualis2012"), ranks: ["A1"], topics: ["ml"], open: true, from: "2027-01-01" };
    expect(clearChip("rank", state)).toEqual({ ...state, ranks: [] });
    expect(clearChip("status", state)).toEqual({ ...state, open: false, from: "" });
    expect(clearChip("nope", state)).toBe(state);
    expect(FILTER_CHIPS.map((chip) => chip.id)).toEqual(["rank", "topic", "place", "kind", "status", "types"]);
  });

  it("toggles milestone types, with an empty list meaning all", () => {
    const all = MILESTONE_TYPES;
    const without = toggleType([], all, "rebuttal", false);
    expect(without).toEqual(all.filter((type) => type !== "rebuttal"));
    expect(toggleType(without, all, "rebuttal", true)).toEqual([]);
    expect(toggleType(["submission"], all, "submission", false)).toEqual(["submission"]);
    expect(toggleType(["submission"], all, "conference", true)).toEqual(all.filter((type) => ["submission", "conference"].includes(type)));
  });
});

describe("upcoming dates", () => {
  const item = edition();

  it("jumps to the next date that is not over", () => {
    // A deadline shows on its day in the reader's time zone, as on the calendar.
    expect(jumpTarget(item, new Date("2027-01-15T00:00:00Z"))).toEqual({ day: localDay(item.milestones[0].at), type: "submission" });
    expect(jumpTarget(item, new Date("2027-04-01T00:00:00Z"))).toEqual({ day: "2027-06-01", type: "conference" });
    // Past everything: the conference itself.
    expect(jumpTarget(item, new Date("2028-01-01T00:00:00Z"))).toEqual({ day: "2027-06-01", type: "conference" });
    expect(jumpTarget(edition({ start: null, end: null, milestones: [] }), new Date())).toBeNull();
  });

  it("sums up the dates of an edition", () => {
    expect(dateSummary(item, new Date("2027-01-15T00:00:00Z")).kind).toBe("deadline");
    expect(dateSummary(item, new Date("2027-05-01T00:00:00Z"))).toEqual({ kind: "upcoming" });
    expect(dateSummary(item, new Date("2027-07-01T00:00:00Z"))).toEqual({ kind: "past" });
  });

  it("lists the next deadline of each edition, soonest first", () => {
    const later = edition({
      id: "later-2027",
      acronym: "LATER",
      milestones: [
        { type: "abstract", at: "2027-03-01T23:59:00Z", status: "confirmed", track: "main", extended_count: 0 },
        { type: "submission", at: "2027-03-08T23:59:00Z", status: "confirmed", track: "main", extended_count: 0 },
      ],
    });
    const rows = upcomingDeadlines([later, item], new Date("2027-01-15T00:00:00Z"));
    expect(rows.map((row) => [row.edition.id, row.type])).toEqual([["test-2027", "submission"], ["later-2027", "abstract"]]);
    expect(rows[1].day).toBe(localDay("2027-03-01T23:59:00Z"));
    expect(upcomingDeadlines([later, item], new Date("2027-01-15T00:00:00Z"), 1)).toHaveLength(1);
    expect(upcomingDeadlines([item], new Date("2027-03-01T00:00:00Z"))).toEqual([]);
  });

  it("counts calendar days", () => {
    const now = new Date(2027, 0, 15, 22, 0);
    expect(daysUntil(new Date(2027, 0, 15, 23, 0), now)).toBe(0);
    expect(daysUntil(new Date(2027, 0, 16, 1, 0), now)).toBe(1);
    expect(daysUntil(new Date(2027, 1, 1, 0, 0), now)).toBe(17);
  });
});

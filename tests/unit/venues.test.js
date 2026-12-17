import { describe, expect, it } from "vitest";
import { applyFilters, countValues, countryKeys, defaultFilters } from "../../web/src/filters.js";
import { calendarItems, placeText } from "../../web/src/calendar_items.js";
import { decodeEdition, encodeEdition } from "../../web/src/data_codec.js";
import { venuesOf } from "../../web/src/model.js";
import { buildSearchIndex, search } from "../../web/src/search.js";
import { edition } from "./helpers.js";

const now = new Date("2027-01-15T00:00:00Z");
const run = (editions, changes) => applyFilters(editions, { ...defaultFilters("ICORE2026"), ...changes }, { now });
const names = { AU: "Australia", US: "United States", FR: "France", VN: "Vietnam" };
const countryName = (code) => names[code] || code;

const neurips = edition({
  id: "neurips-2026",
  acronym: "NeurIPS",
  city: "Sydney",
  country: { value: "AU", status: "resolved", method: "text_country" },
  venues: [
    { city: "Sydney", country: "AU", start: "2026-12-06", end: "2026-12-12", role: "main" },
    { city: "Atlanta", country: "US", start: "2026-12-09", end: "2026-12-13", role: "satellite" },
    { city: "Paris", country: "FR", start: "2026-12-09", end: "2026-12-13", role: "satellite" },
  ],
});
const single = edition({ id: "icml-2026" });

describe("venues", () => {
  it("are read only when there are two or more", () => {
    expect(venuesOf(neurips)).toHaveLength(3);
    expect(venuesOf(single)).toEqual([]);
    expect(venuesOf(edition({ venues: [{ city: "Paris", country: "FR" }] }))).toEqual([]);
  });

  it("put every venue country in the country filter", () => {
    expect(countryKeys(neurips)).toEqual(["AU", "US", "FR"]);
    expect(countryKeys(single)).toEqual(["VN"]);
    const list = [neurips, single];
    expect(run(list, { countries: ["FR"] }).map((item) => item.id)).toEqual(["neurips-2026"]);
    expect(run(list, { countries: ["US", "VN"] }).map((item) => item.id)).toEqual(["neurips-2026", "icml-2026"]);
    expect(run(list, { continents: ["EU"] }).map((item) => item.id)).toEqual(["neurips-2026"]);
    expect(run(list, { countries: ["JP"] })).toEqual([]);
  });

  it("count once for each country in the filter list", () => {
    const counts = countValues([neurips, single], countryKeys);
    expect(counts.get("FR")).toBe(1);
    expect(counts.get("AU")).toBe(1);
    expect(counts.get("VN")).toBe(1);
  });

  it("show the main venue and the number of others on one line", () => {
    expect(placeText(neurips, countryName)).toBe("Sydney, Australia +2");
    expect(placeText(neurips, countryName, true)).toBe("Sydney, Australia · Atlanta, United States · Paris, France");
    expect(placeText(single, countryName)).toBe("Hanoi, Vietnam");
  });

  it("name every venue in calendar files", () => {
    const [item] = calendarItems(neurips, [{ type: "conference" }], { countryName });
    expect(item.location).toBe("Sydney, Australia · Atlanta, United States · Paris, France");
  });

  it("keep their list through the compact data form", () => {
    const row = encodeEdition(neurips);
    expect(row.v).toHaveLength(3);
    expect(decodeEdition(row).venues).toEqual(neurips.venues);
  });

  it("can be found by any of their cities", () => {
    const hits = search(buildSearchIndex([neurips, single]), "atlanta").editions.map((hit) => hit.edition.id);
    expect(hits).toContain("neurips-2026");
    expect(hits).not.toContain("icml-2026");
  });
});

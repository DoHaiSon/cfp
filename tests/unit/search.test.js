import { describe, expect, it } from "vitest";
import { applyFilters, defaultFilters } from "../../web/src/filters.js";
import { acronymKey, buildSearchIndex, editDistance, parseQuery, search, seriesName } from "../../web/src/search.js";
import { parseCsv } from "../../scripts/build_catalog.js";
import { edition } from "./helpers.js";

const now = new Date("2026-06-01T00:00:00Z");

const submission = (at) => [{ type: "submission", at, status: "confirmed", track: "main", extended_count: 0 }];

const icassp27 = edition({
  id: "icassp-2027",
  series_id: "icassp",
  acronym: "IEEE ICASSP",
  year: 2027,
  name: "2027 IEEE International Conference on Acoustics, Speech and Signal Processing (ICASSP)",
  city: "Hà Nội",
  country: { value: "VN", status: "resolved", method: "text_country" },
  start: "2027-05-10",
  end: "2027-05-14",
  milestones: submission("2026-10-01T23:59:00-12:00"),
});
const icassp26 = edition({
  id: "icassp-2026",
  series_id: "icassp",
  acronym: "ICASSP 2026",
  year: 2026,
  name: "2026 IEEE International Conference on Acoustics, Speech and Signal Processing",
  city: "Barcelona",
  country: { value: "ES", status: "resolved", method: "text_country" },
  start: "2026-05-04",
  end: "2026-05-08",
  milestones: submission("2025-10-01T23:59:00-12:00"),
});
const icc27 = edition({
  id: "icc-2027", series_id: "icc", acronym: "IEEE ICC", year: 2027,
  name: "IEEE International Conference on Communications", city: "Montreal",
  country: { value: "CA", status: "resolved", method: "text_country" }, start: "2027-06-07",
});
const iccc27 = edition({
  id: "iccc-2027", series_id: "iccc", acronym: "ICCC", year: 2027,
  name: "International Conference on Computer and Communications", city: "Chengdu",
  country: { value: "CN", status: "resolved", method: "text_country" }, start: "2027-12-10",
});
const infocom27 = edition({
  id: "infocom-2027", series_id: "infocom", acronym: "INFOCOM", year: 2027,
  name: "IEEE Conference on Computer Communications", city: "Ha Noi",
  country: { value: "VN", status: "resolved", method: "text_country" }, start: "2027-05-17",
});
const confirm27 = edition({
  id: "confirm-2027", series_id: "confirm", acronym: "Conf-IRM", year: 2027,
  name: "International Conference on Information Resources Management", city: "Lisbon",
  country: { value: "PT", status: "resolved", method: "text_country" }, start: "2027-05-20",
});
const sigcommPosters = edition({
  id: "sigcomm-posters-2027", series_id: "sigcomm", acronym: "SIGCOMM 2027 Posters", year: 2027,
  name: "SIGCOMM Posters and Demos", city: "Sydney",
  country: { value: "AU", status: "resolved", method: "text_country" }, start: "2027-08-20",
});

const catalog = [
  { acronym: "ICASSP", name: "IEEE International Conference on Acoustics, Speech and Signal Processing", rank: "A", source: "ICORE2026" },
  { acronym: "ICC", name: "IEEE International Conference on Communications", rank: "B", source: "CORE2018" },
  { acronym: "SIGCOMM", name: "ACM Conference on Data Communication", rank: "A*", source: "ICORE2026" },
  { acronym: "ISIT", name: "IEEE International Symposium on Information Theory", rank: "B", source: "ICORE2026" },
];

const all = [icassp27, icassp26, icc27, iccc27, infocom27, confirm27, sigcommPosters];
const withAll = buildSearchIndex(all, catalog);
const ids = (result) => result.editions.map((row) => row.edition.id);

describe("search: editions and catalog", () => {
  it("finds an ICASSP edition when one exists", () => {
    const result = search(withAll, "icassp", { now });
    expect(ids(result)).toEqual(["icassp-2027", "icassp-2026"]);
    expect(result.editions[0].field).toBe("acronym");
    expect(result.catalog).toEqual([]);
  });

  it("returns a catalog row when no ICASSP edition exists", () => {
    const index = buildSearchIndex([icc27, iccc27], catalog);
    const result = search(index, "icassp", { now });
    expect(result.editions).toEqual([]);
    expect(result.series).toEqual([]);
    expect(result.catalog).toHaveLength(1);
    expect(result.catalog[0]).toMatchObject({ acronym: "ICASSP", rank: "A", source: "ICORE2026" });
    expect(result.catalog[0].score).toBeGreaterThan(0);
  });

  it("works without a catalog", () => {
    expect(search(buildSearchIndex([icc27], []), "icassp").catalog).toEqual([]);
    expect(search(buildSearchIndex([icc27]), "icc").editions).toHaveLength(1);
  });

  it("leaves out catalog rows whose acronym or series has an edition", () => {
    expect(search(withAll, "icc", { now }).catalog).toEqual([]);
    expect(search(withAll, "sigcomm", { now }).catalog).toEqual([]);
    expect(search(withAll, "isit", { now }).catalog.map((row) => row.acronym)).toEqual(["ISIT"]);
  });

  it("filters by a year in the query", () => {
    expect(ids(search(withAll, "ICASSP 2027", { now }))).toEqual(["icassp-2027"]);
    expect(ids(search(withAll, "2026 icassp", { now }))).toEqual(["icassp-2026"]);
    expect(ids(search(withAll, "icassp 2031", { now }))).toEqual([]);
  });

  it("matches words of the name", () => {
    const result = search(withAll, "acoustics speech", { now });
    expect(ids(result)).toEqual(["icassp-2027", "icassp-2026"]);
    expect(result.editions[0].field).toBe("name");
    expect(search(withAll, "acoustics paris", { now }).editions).toEqual([]);
  });

  it("allows one typo in words of 4 letters or more", () => {
    expect(ids(search(withAll, "icasp", { now }))[0]).toBe("icassp-2027");
    expect(ids(search(withAll, "infocomm", { now }))[0]).toBe("infocom-2027");
    expect(ids(search(withAll, "speach", { now }))).toContain("icassp-2027");
    expect(search(withAll, "icx", { now }).editions).toEqual([]);
    expect(search(buildSearchIndex([], catalog), "sigcom", { now }).catalog[0].acronym).toBe("SIGCOMM");
    expect(search(buildSearchIndex([], catalog), "icasssp", { now }).catalog[0].acronym).toBe("ICASSP");
  });

  it("ignores case and accents", () => {
    const plain = search(withAll, "ha noi", { now });
    expect(ids(plain)).toEqual(expect.arrayContaining(["icassp-2027", "infocom-2027"]));
    const accented = search(withAll, "HÀ NỘI", { now });
    expect(ids(accented).sort()).toEqual(ids(plain).sort());
    const decomposed = search(withAll, "Hà Nội".normalize("NFD"), { now });
    expect(ids(decomposed).sort()).toEqual(ids(plain).sort());
  });

  it("drops IEEE and similar words, so IEEE ICC ranks ICC first", () => {
    const result = search(withAll, "IEEE ICC", { now });
    expect(ids(result)[0]).toBe("icc-2027");
    expect(ids(result)).toContain("iccc-2027");
    expect(result.editions[0].score).toBeGreaterThan(result.editions[1].score);
    const words = ids(search(withAll, "the international conference on communications", { now }));
    expect(words.sort()).toEqual(["icc-2027", "iccc-2027", "infocom-2027"]);
    expect(ids(search(withAll, "2027 8th ICC", { now }))[0]).toBe("icc-2027");
  });

  it("matches an acronym typed with spaces or dashes", () => {
    const result = search(withAll, "conf irm", { now });
    expect(ids(result)[0]).toBe("confirm-2027");
    expect(result.editions[0].highlight).toEqual([[0, 4], [5, 8]]);
  });

  it("returns nothing for a query that is only a year or an ordinal", () => {
    for (const query of ["2027", " 2027 ", "2027 8th", "", "  ", "--"]) {
      expect(search(withAll, query, { now })).toEqual({ editions: [], series: [], catalog: [] });
    }
  });

  it("keeps at most limit rows per group", () => {
    expect(search(withAll, "c", { now }).editions.length).toBeLessThanOrEqual(8);
    expect(search(withAll, "c", { now, limit: 2 }).editions).toHaveLength(2);
    expect(search(withAll, "c", { now, limit: 2 }).series).toHaveLength(2);
  });
});

describe("search: series", () => {
  it("groups editions of a series and picks the next one", () => {
    const result = search(withAll, "icassp", { now });
    expect(result.series).toHaveLength(1);
    expect(result.series[0]).toMatchObject({ seriesId: "icassp", acronym: "IEEE ICASSP" });
    expect(result.series[0].nextEdition.id).toBe("icassp-2027");
    expect(result.series[0].name).toBe("IEEE International Conference on Acoustics, Speech and Signal Processing (ICASSP)");
    expect(result.series[0].score).toBe(result.editions[0].score);
  });

  it("picks the soonest upcoming edition, else the latest", () => {
    const early = search(withAll, "icassp", { now: new Date("2025-01-01T00:00:00Z") });
    expect(early.series[0].nextEdition.id).toBe("icassp-2026");
    const late = search(withAll, "icassp", { now: new Date("2030-01-01T00:00:00Z") });
    expect(late.series[0].nextEdition.id).toBe("icassp-2027");
  });

  it("cleans the year and number from a series name", () => {
    expect(seriesName("2027 8th Arab Conference on Satellites (ACS 2027)")).toBe("Arab Conference on Satellites (ACS)");
    expect(seriesName("The 41-st Conference on Networks 2027")).toBe("Conference on Networks");
  });
});

describe("search: highlight", () => {
  it("marks name words in the original text", () => {
    const row = search(withAll, "acoustics speech", { now }).editions[0];
    const name = icassp27.name;
    const at = name.indexOf("Acoustics");
    const speech = name.indexOf("Speech");
    expect(row.highlight).toEqual([[at, at + 9], [speech, speech + 6]]);
    expect(row.text).toBe(name);
  });

  it("marks word prefixes only as far as typed", () => {
    const row = search(withAll, "acou", { now }).editions[0];
    const at = icassp27.name.indexOf("Acoustics");
    expect(row.highlight).toEqual([[at, at + 4]]);
  });

  it("maps folded positions back to accented text", () => {
    const row = search(withAll, "ha noi", { now }).editions.find((item) => item.edition.id === "icassp-2027");
    expect(row.field).toBe("city");
    expect(row.text).toBe("Hà Nội");
    expect(row.highlight).toEqual([[0, 2], [3, 6]]);
  });

  it("marks the acronym after a dropped IEEE", () => {
    const row = search(withAll, "ieee icc", { now }).editions[0];
    expect(row.field).toBe("acronym");
    expect(row.text).toBe("IEEE ICC");
    expect(row.highlight).toEqual([[5, 8]]);
  });

  it("reports country matches with the English name", () => {
    const row = search(withAll, "canada", { now }).editions[0];
    expect(row).toMatchObject({ field: "country", text: "Canada", highlight: [[0, 6]] });
  });
});

describe("search: helpers", () => {
  it("splits queries into words and years", () => {
    expect(parseQuery("IEEE ICASSP 2027")).toMatchObject({ tokens: ["icassp"], years: new Set([2027]) });
    expect(parseQuery("2027 8th the conference").tokens).toEqual(["the", "conference"]);
  });

  it("builds acronym keys", () => {
    expect(acronymKey("IEEE ICC 2027 Workshops")).toBe("iccworkshops");
    expect(acronymKey("Conf-IRM")).toBe("confirm");
    expect(acronymKey("IEEE")).toBe("ieee");
  });

  it("measures Damerau distance with a bound", () => {
    expect(editDistance("icasp", "icassp", 1)).toBe(1);
    expect(editDistance("icsasp", "icassp", 1)).toBe(1);
    expect(editDistance("infocomm", "infocom", 2)).toBe(1);
    expect(editDistance("abcd", "wxyz", 1)).toBe(2);
  });

  it("reads quoted CSV cells", () => {
    expect(parseCsv('1,"A, B",AB,ICORE2026,A\n2," C ",C,ICORE2026,B\n')).toEqual([
      ["1", "A, B", "AB", "ICORE2026", "A"],
      ["2", " C ", "C", "ICORE2026", "B"],
    ]);
  });
});

describe("search and the calendar filter agree", () => {
  it("keeps exactly the editions search returns", () => {
    const queries = ["icassp", "icasp", "ICASSP 2027", "acoustics speech", "ha noi", "IEEE ICC", "conf irm", "c", "comm", "2027", "speach"];
    for (const q of queries) {
      const filtered = applyFilters(all, { ...defaultFilters("ICORE2026"), q }, { now }).map((item) => item.id).sort();
      const found = ids(search(withAll, q, { now, limit: Infinity })).sort();
      expect(filtered, q).toEqual(found);
    }
  });
});

describe("search speed", () => {
  it("answers in a few milliseconds on 5,000 editions and 2,500 catalog rows", () => {
    let seed = 11;
    const random = () => {
      seed = (seed * 1103515245 + 12345) % 2147483648;
      return seed / 2147483648;
    };
    const letters = "abcdefghijklmnopqrstuvwxyz";
    const word = (length) => Array.from({ length }, () => letters[Math.floor(random() * 26)]).join("");
    const pick = (list) => list[Math.floor(random() * list.length)];
    const pool = Array.from({ length: 3000 }, () => word(4 + Math.floor(random() * 8)));
    const cities = Array.from({ length: 300 }, () => word(6));
    const editions = Array.from({ length: 5000 }, (_, i) => edition({
      id: `e${i}`,
      series_id: `s${i % 1500}`,
      acronym: word(3 + (i % 4)).toUpperCase(),
      year: 2026 + (i % 2),
      name: `International Conference on ${pick(pool)} ${pick(pool)} and ${pick(pool)}`,
      city: pick(cities),
    }));
    const rows = Array.from({ length: 2500 }, () => ({
      acronym: word(4).toUpperCase(), name: `Symposium on ${pick(pool)} ${pick(pool)}`, rank: "B", source: "ICORE2026",
    }));
    const index = buildSearchIndex([...editions, icassp27], rows);
    const queries = ["i", "ic", "ica", "icas", "icass", "icassp", "icasp", "acoustics speech", "ieee icc 2027", "hanoi", "conference", pool[3], `${pool[7].slice(0, 4)} ${pool[8]}`];
    for (const q of queries) search(index, q, { now });
    // The median of 7 runs of each query, so one pause of a busy CI machine
    // does not decide the result. A keystroke stays well under a frame.
    const median = (q) => {
      const times = Array.from({ length: 7 }, () => {
        const started = performance.now();
        search(index, q, { now });
        return performance.now() - started;
      }).sort((a, b) => a - b);
      return times[3];
    };
    const worst = Math.max(...queries.map(median));
    expect(worst).toBeLessThan(20);
    expect(ids(search(index, "icassp", { now }))).toEqual(["icassp-2027"]);
  });
});

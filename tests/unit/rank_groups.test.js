import { describe, expect, it } from "vitest";
import { familyOf, groupRanks, rankRuns, runsText, yearOf } from "../../web/src/rank_groups.js";

const source = (id, family, year) => ({ id, label: id, family, year });

describe("rank groups", () => {
  it("takes the family and year from the table, or from its id", () => {
    expect(familyOf(source("ICORE2026", "CORE", 2026))).toBe("CORE");
    expect(familyOf({ id: "Qualis2012" })).toBe("Qualis");
    expect(yearOf({ id: "MSAR2014" })).toBe(2014);
    expect(yearOf(source("ERA2010", "ERA", 2010))).toBe(2010);
  });

  it("joins runs of the same rank, newest first", () => {
    const runs = rankRuns([
      { rank: "A*", year: 2023 },
      { rank: "A*", year: 2014 },
      { rank: "A*", year: 2013 },
      { rank: "A", year: 2008 },
    ]);
    expect(runsText(runs)).toBe("A* 2023–2013, A 2008");
  });

  it("puts every year of a family in one group with the newest rank first", () => {
    const listed = [
      { source: source("ICORE2026", "CORE", 2026), rank: "A*", match: "exact_acronym" },
      { source: source("CORE2023", "CORE", 2023), rank: "A*", match: "exact_acronym" },
      { source: source("CORE2018", "CORE", 2018), rank: "A*", match: "exact_acronym" },
      { source: source("CORE2008", "CORE", 2008), rank: "A", match: "fuzzy_title" },
      { source: source("ERA2010", "ERA", 2010), rank: "A", match: "exact_acronym" },
    ];
    const groups = groupRanks(listed);
    expect(groups.map((group) => group.family)).toEqual(["CORE", "ERA"]);
    expect(groups[0].latest.rank).toBe("A*");
    expect(groups[0].latest.source.id).toBe("ICORE2026");
    expect(runsText(groups[0].runs)).toBe("A* 2023–2018, A ≈ 2008");
    expect(groups[1].runs).toEqual([]);
  });

  it("skips entries with no rank", () => {
    expect(groupRanks([{ source: source("CORE2021", "CORE", 2021), rank: null }])).toEqual([]);
  });
});

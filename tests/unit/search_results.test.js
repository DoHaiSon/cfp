import { describe, expect, it } from "vitest";
import { buildSearchIndex, search } from "../../web/src/search.js";
import { markRanges, moveActive, resultView, splitMarked, whenText } from "../../web/src/search_results.js";
import { edition } from "./helpers.js";

const now = new Date("2027-01-15T00:00:00Z");

const icassp = edition({
  id: "icassp-2027",
  series_id: "icassp",
  acronym: "ICASSP",
  year: 2027,
  name: "IEEE International Conference on Acoustics, Speech and Signal Processing",
  city: "Hanoi",
});

describe("markRanges", () => {
  it("marks the start of words", () => {
    const text = "International Conference on Acoustics";
    const ranges = markRanges(text, "acou conf");
    expect(splitMarked(text, ranges).filter((piece) => piece.mark).map((piece) => piece.text)).toEqual(["Conf", "Acou"]);
  });

  it("marks a longer token inside a word, ignoring case and accents", () => {
    expect(markRanges("Hội nghị Đà Nẵng", "nang")).toEqual([[12, 16]]);
    expect(markRanges("IEEE ICASSP", "cass")).toEqual([[6, 10]]);
  });

  it("does not mark short tokens in the middle of words", () => {
    expect(markRanges("ICASSP", "as")).toEqual([]);
  });

  it("merges overlapping ranges and handles empty input", () => {
    expect(markRanges("ICASSP", "ica icas")).toEqual([[0, 4]]);
    expect(markRanges("", "icassp")).toEqual([]);
    expect(markRanges("ICASSP", "")).toEqual([]);
  });
});

describe("splitMarked", () => {
  it("splits text into marked and plain pieces", () => {
    expect(splitMarked("abcdef", [[1, 3]])).toEqual([
      { text: "a", mark: false },
      { text: "bc", mark: true },
      { text: "def", mark: false },
    ]);
    expect(splitMarked("abc", [])).toEqual([{ text: "abc", mark: false }]);
    expect(splitMarked("abc", [[0, 3]])).toEqual([{ text: "abc", mark: true }]);
  });
});

describe("whenText", () => {
  it("names the next deadline, the conference or the last one", () => {
    expect(whenText(icassp, now)).toMatch(/^Deadline /);
    expect(whenText(icassp, new Date("2027-04-01T00:00:00Z"))).toMatch(/^Conference /);
    expect(whenText(icassp, new Date("2028-01-01T00:00:00Z"))).toMatch(/^Last held /);
    expect(whenText(edition({ start: null, end: null, milestones: [] }), now)).toBe("No dates yet");
  });
});

describe("resultView", () => {
  const index = buildSearchIndex([icassp], [
    { acronym: "ICASSPW", name: "ICASSP Workshops", rank: "B", source: "CORE2023" },
  ]);

  it("groups series, then known conferences without dates", () => {
    const results = search(index, "icassp", { now });
    const view = resultView(results, {
      query: "icassp",
      now,
      rankOf: () => "A",
      placeOf: () => "Hanoi, Vietnam",
      sourceLabel: (id) => `Label ${id}`,
      matchCount: 1,
    });
    expect(view.empty).toBe(false);
    expect(view.groups.map((group) => group.title)).toEqual(["Conferences", "Known conferences without dates"]);
    const [series] = view.groups[0].rows;
    expect(series).toMatchObject({ kind: "series", title: "ICASSP", rank: "A", place: "Hanoi, Vietnam" });
    expect(series.edition.id).toBe("icassp-2027");
    expect(series.titleMarks).toEqual([[0, 6]]);
    const [known] = view.groups[1].rows;
    expect(known).toMatchObject({ kind: "catalog", disabled: true, title: "ICASSPW", rank: "B", source: "Label CORE2023" });
    expect(known.when).toBe("No dates in our sources yet");
    // Rows that can be chosen: the series, then "show all"; never a catalog row.
    expect(view.rows.map((row) => row.kind)).toEqual(["series", "all"]);
    expect(view.rows[1].title).toBe("Show the result for “icassp” on the calendar");
    expect(view.rows[1].query).toBe("icassp");
  });

  it("lists editions when the query names a year", () => {
    const view = resultView(search(index, "icassp 2027", { now }), { query: "icassp 2027", now, matchCount: 3 });
    expect(view.groups[0].title).toBe("Editions");
    expect(view.groups[0].rows[0]).toMatchObject({ kind: "edition", id: "edition:icassp-2027" });
    expect(view.rows.at(-1).title).toBe("Show all 3 results for “icassp 2027” on the calendar");
  });

  it("is empty when nothing matches, with no row to choose", () => {
    const view = resultView(search(index, "zzqx", { now }), { query: "zzqx", now, matchCount: 0 });
    expect(view.empty).toBe(true);
    expect(view.groups).toEqual([]);
    expect(view.rows).toEqual([]);
  });

  it("shows nothing for an empty query", () => {
    expect(resultView(search(index, "", { now }), { query: "  " })).toEqual({ groups: [], rows: [], empty: false });
  });
});

describe("moveActive", () => {
  it("moves down from the field and stops at the last row", () => {
    expect(moveActive(-1, 3, "ArrowDown")).toBe(0);
    expect(moveActive(1, 3, "ArrowDown")).toBe(2);
    expect(moveActive(2, 3, "ArrowDown")).toBe(2);
  });

  it("moves up back to the field", () => {
    expect(moveActive(2, 3, "ArrowUp")).toBe(1);
    expect(moveActive(0, 3, "ArrowUp")).toBe(-1);
    expect(moveActive(-1, 3, "ArrowUp")).toBe(-1);
  });

  it("jumps with Page keys and ignores other keys", () => {
    expect(moveActive(0, 3, "PageDown")).toBe(2);
    expect(moveActive(2, 3, "PageUp")).toBe(0);
    expect(moveActive(-1, 3, "PageUp")).toBe(-1);
    expect(moveActive(0, 3, "a")).toBeNull();
    expect(moveActive(0, 3, "Enter")).toBeNull();
  });

  it("keeps the field active when there is no row", () => {
    expect(moveActive(-1, 0, "ArrowDown")).toBe(-1);
    expect(moveActive(-1, 0, "Home")).toBeNull();
    // A list that got shorter keeps the index inside it.
    expect(moveActive(7, 3, "ArrowUp")).toBe(1);
  });
});

describe("markRanges with words typed apart", () => {
  it("marks an acronym typed in pieces", () => {
    expect(markRanges("ICASSP", "ica ssp")).toEqual([[0, 6]]);
    expect(markRanges("IEEE ICASSP 2027", "icassp")).toEqual([[5, 11]]);
  });
});

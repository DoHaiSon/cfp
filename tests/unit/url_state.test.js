import { describe, expect, it } from "vitest";
import { defaultFilters } from "../../web/src/filters.js";
import { decodeState, encodeState } from "../../web/src/url_state.js";

describe("URL state", () => {
  it("reads the example from the plan", () => {
    const page = decodeState("#view=year&rank=ICORE2026:A*,A&topic=signal-processing&country=VN", "ICORE2026");
    expect(page.view).toBe("year");
    expect(page.filters.rankSource).toBe("ICORE2026");
    expect(page.filters.ranks).toEqual(["A*", "A"]);
    expect(page.filters.topics).toEqual(["signal-processing"]);
    expect(page.filters.countries).toEqual(["VN"]);
    expect(page.filters.hideFlagged).toBe(true);
  });

  it("round trips every field the page offers", () => {
    const filters = {
      ...defaultFilters("ICORE2026"), q: "hội nghị & co", rankSource: "CORE2023", ranks: ["B"], topics: ["a", "b"],
      countries: ["ONLINE"], open: true,
    };
    const page = { view: "year", date: "2027-05-01", edition: "icassp-2027", filters };
    const back = decodeState(encodeState(page, "ICORE2026"), "ICORE2026");
    expect(back).toEqual(page);
  });

  it("opens the month for the views that are gone and for unknown ones", () => {
    for (const view of ["week", "list", "table", "nope", ""]) {
      expect(decodeState(`view=${view}`, "ICORE2026").view).toBe("month");
    }
    expect(decodeState("view=month", "ICORE2026").view).toBe("month");
    expect(encodeState({ view: "table", date: "", edition: "", filters: defaultFilters("ICORE2026") }, "ICORE2026")).toBe("");
    expect(encodeState({ view: "year", date: "", edition: "", filters: defaultFilters("ICORE2026") }, "ICORE2026")).toBe("view=year");
  });

  it("ignores the filters the page no longer offers", () => {
    const page = decodeState("continent=EU&kind=workshop&type=submission&publisher=IEEE&from=2027-01-01&to=2027-02-01&extended=1&flagged=1", "ICORE2026");
    expect(page.filters).toEqual(defaultFilters("ICORE2026"));
  });

  it("leaves defaults out and ignores broken parts", () => {
    expect(encodeState({ view: "month", date: "", edition: "", filters: defaultFilters("ICORE2026") }, "ICORE2026")).toBe("");
    const page = decodeState("view=nope&date=2027-99&q=%E0%A4%A", "ICORE2026");
    expect(page.view).toBe("month");
    expect(page.date).toBe("");
    expect(page.filters.q).toBe("%E0%A4%A");
  });
});

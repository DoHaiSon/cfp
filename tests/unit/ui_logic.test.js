import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it, vi } from "vitest";
import en from "../../web/locales/en.json";
import { calendarItems, exportMilestones } from "../../web/src/calendar_items.js";
import { fcViewFor, mainParts, pressedView, shownView } from "../../web/src/calendar_view.js";
import { defaultFilters, withKnownRankSource } from "../../web/src/filters.js";
import { MILESTONE_TYPES, sourceName } from "../../web/src/model.js";
import { edition } from "./helpers.js";

describe("view switch", () => {
  it("shows the month by default on every screen size", () => {
    for (const width of [320, 390, 768, 1024, 1440]) {
      expect(shownView("month", width)).toBe("month");
      expect(fcViewFor("month", width)).toBe("dayGridMonth");
      expect(shownView("nope", width)).toBe("month");
    }
  });

  it("keeps list and table on a phone and shows the week as a month there", () => {
    expect(pressedView("week", 1200)).toBe("week");
    expect(pressedView("week", 768)).toBe("month");
    expect(pressedView("list", 390)).toBe("list");
    expect(pressedView("table", 390)).toBe("table");
    expect(fcViewFor("week", 390)).toBe("dayGridMonth");
    expect(fcViewFor("week", 1200)).toBe("dayGridWeek");
    expect(fcViewFor("list", 390)).toBe("listMonth");
    expect(fcViewFor("table", 1200)).toBe("dayGridMonth");
  });

  it("puts the phone month grid in place of the calendar only on phones", () => {
    expect(mainParts("month", 390)).toEqual({ calendar: false, phoneMonth: true, table: false });
    expect(mainParts("month", 769)).toEqual({ calendar: true, phoneMonth: false, table: false });
    expect(mainParts("list", 390)).toEqual({ calendar: true, phoneMonth: false, table: false });
    expect(mainParts("table", 390)).toEqual({ calendar: false, phoneMonth: false, table: true });
    expect(mainParts("week", 390)).toEqual({ calendar: false, phoneMonth: true, table: false });
  });
});

describe("rank source from a link", () => {
  it("falls back to the default when the link names a ranking that is not loaded", () => {
    const state = { ...defaultFilters("ICORE2026"), rankSource: "NOPE", ranks: ["A"] };
    const fixed = withKnownRankSource(state, ["ICORE2026", "CORE2023"], "ICORE2026");
    expect(fixed.rankSource).toBe("ICORE2026");
    expect(fixed.ranks).toEqual(["A"]);
    expect(state.rankSource).toBe("NOPE");
  });

  it("keeps a loaded source, and any source when none is loaded", () => {
    const state = { ...defaultFilters("ICORE2026"), rankSource: "CORE2023" };
    expect(withKnownRankSource(state, ["ICORE2026", "CORE2023"], "ICORE2026")).toBe(state);
    expect(withKnownRankSource(state, [], null)).toBe(state);
  });
});

describe("export of the filtered results", () => {
  const warn = vi.spyOn(console, "warn").mockImplementation(() => {});

  it("takes submissions and event days by default", () => {
    const chosen = exportMilestones(edition(), []);
    expect(chosen.map((milestone) => milestone.type)).toEqual(["submission", "conference"]);
  });

  it("counts unknown types as other, as the calendar does", () => {
    const item = edition({ milestones: [{ type: "keynote_signup", at: "2027-02-01T23:59:00Z" }, null] });
    expect(exportMilestones(item, ["other"]).map((milestone) => milestone.type)).toEqual(["keynote_signup"]);
    expect(exportMilestones(edition({ milestones: null }), ["submission"])).toEqual([]);
    warn.mockClear();
  });

  it("adds the event days once even when a milestone is of type conference", () => {
    const item = edition({ milestones: [{ type: "conference", at: "2027-06-01T09:00:00Z" }] });
    const chosen = exportMilestones(item, ["conference"]);
    expect(chosen).toEqual([{ type: "conference" }]);
    const items = calendarItems(item, chosen, { labels: {} });
    expect(new Set(items.map((entry) => entry.uid)).size).toBe(items.length);
  });
});

describe("source names", () => {
  it("uses the name, then the host, then nothing", () => {
    expect(sourceName({ source: "EDAS", url: "https://edas.info/x" })).toBe("EDAS");
    expect(sourceName({ source: null, url: "https://www.wikicfp.com/cfp/x" })).toBe("www.wikicfp.com");
    expect(sourceName({ source: null, url: null })).toBe(null);
    expect(sourceName(null)).toBe(null);
  });
});

describe("text for every value in the data contract", () => {
  const schema = JSON.parse(readFileSync(join(import.meta.dirname, "../../schemas/edition.schema.json"), "utf8"));
  const props = schema.properties;
  const milestone = props.tracks.items.properties.milestones.items.properties;

  it("names every flag, status, change kind and rank match", () => {
    const keys = [
      ...props.flags.items.enum.map((flag) => `flag.${flag}`),
      ...milestone.status.enum.map((status) => `status.${status}`),
      ...milestone.history.items.properties.kind.enum.map((kind) => `detail.history.${kind}`),
      ...props.rank_latest.properties.match.enum
        .filter((match) => match && match !== "none" && match !== "ambiguous")
        .map((match) => `detail.rank_match.${match}`),
      ...MILESTONE_TYPES.map((type) => `type.${type}`),
    ];
    expect(keys.filter((key) => !(key in en))).toEqual([]);
  });
});

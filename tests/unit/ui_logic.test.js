import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it, vi } from "vitest";
import en from "../../web/locales/en.json";
import { calendarItems, exportMilestones } from "../../web/src/calendar_items.js";
import { pressedView } from "../../web/src/calendar_view.js";
import { defaultFilters, withKnownRankSource } from "../../web/src/filters.js";
import { MILESTONE_TYPES, sourceName } from "../../web/src/model.js";
import { edition } from "./helpers.js";

describe("view switch", () => {
  it("presses the list button when a narrow screen shows the month or week as a list", () => {
    expect(pressedView("month", 1200)).toBe("month");
    expect(pressedView("week", 1200)).toBe("week");
    expect(pressedView("month", 400)).toBe("list");
    expect(pressedView("week", 400)).toBe("list");
    expect(pressedView("list", 400)).toBe("list");
    expect(pressedView("table", 400)).toBe("table");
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

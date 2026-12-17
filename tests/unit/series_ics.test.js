import ICAL from "ical.js";
import { readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import {
  editionMilestones, isSafeSeriesId, seriesCalendars, typeLabelsFrom, uniqueUids,
} from "../../web/src/series_ics.js";
import { edition } from "./helpers.js";

const root = join(import.meta.dirname, "../..");
const fixtures = join(root, "web", "fixtures");
const json = (path) => JSON.parse(readFileSync(path, "utf8"));

const index = json(join(fixtures, "index.json"));
const details = readdirSync(join(fixtures, "editions")).map((name) => json(join(fixtures, "editions", name)));
const labels = typeLabelsFrom(json(join(root, "web", "locales", "en.json")));
const options = { labels, siteUrl: "https://dohaison.github.io/cfp/", stamp: index.generated_at };

function parse(text) {
  const component = new ICAL.Component(ICAL.parse(text));
  return { component, events: component.getAllSubcomponents("vevent").map((item) => new ICAL.Event(item)) };
}

describe("series calendars", () => {
  const calendars = seriesCalendars(details, options);

  it("makes one file per series", () => {
    const series = new Set(details.map((item) => item.series_id).filter(Boolean));
    expect(series.size).toBeGreaterThan(10);
    expect([...calendars.keys()].sort()).toEqual([...series].sort());
    for (const id of calendars.keys()) expect(isSafeSeriesId(id)).toBe(true);
  });

  it("gives files that parse with ical.js, with unique UIDs", () => {
    for (const [id, text] of calendars) {
      const { component, events } = parse(text);
      expect(component.getFirstPropertyValue("x-wr-calname")).toMatch(/ · Calls For Papers Tracker$/);
      const uids = events.map((event) => event.uid);
      expect(new Set(uids).size, id).toBe(uids.length);
      for (const line of text.split("\r\n")) expect(new TextEncoder().encode(line).length).toBeLessThanOrEqual(75);
    }
  });

  it("holds every dated milestone and the event days, and leaves out tbd", () => {
    const icassp = details.find((item) => item.id === "icassp-2027");
    const { component, events } = parse(calendars.get("icassp"));
    expect(component.getFirstPropertyValue("x-wr-calname")).toBe("ICASSP · Calls For Papers Tracker");
    const uids = events.map((event) => event.uid);
    expect(uids).toContain("icassp-2027-main-conference@cfp-tracker");
    const dated = editionMilestones(icassp).filter((milestone) => milestone.at && milestone.status !== "tbd");
    for (const milestone of dated) expect(uids).toContain(`icassp-2027-${milestone.track}-${milestone.type}@cfp-tracker`);
    expect(uids).not.toContain("icassp-2027-main-registration@cfp-tracker");
    expect(events).toHaveLength(dated.length + 1);
    const conference = events.find((event) => event.uid.endsWith("-conference@cfp-tracker"));
    expect(conference.startDate.isDate).toBe(true);
    expect(conference.description).toContain("https://dohaison.github.io/cfp/#edition=icassp-2027");
    for (const event of events) expect(event.component.getFirstPropertyValue("dtstamp").toString()).toBe("2026-12-15T03:00:00Z");
    expect(calendars.get("nulls")).not.toContain("BEGIN:VEVENT");
  });

  it("gives the same text on every run and keeps UIDs when data changes", () => {
    const again = seriesCalendars(details.slice().reverse(), options);
    expect([...again]).toEqual([...calendars]);
    const moved = details.map((item) => (item.id === "icassp-2027"
      ? { ...item, tracks: item.tracks.map((track) => ({ ...track, milestones: track.milestones.map((m) => (m.type === "submission" ? { ...m, at: "2026-11-25T23:59:00-12:00" } : m)) })) }
      : item));
    const uids = (map) => parse(map.get("icassp")).events.map((event) => event.uid).sort();
    expect(uids(seriesCalendars(moved, options))).toEqual(uids(calendars));
  });

  it("puts every edition of a series in one calendar", () => {
    const older = edition({ id: "test-2026", year: 2026, start: "2026-06-01", end: "2026-06-03", milestones: [{ type: "submission", at: "2026-02-01T23:59:00-12:00", status: "confirmed", track: "main" }] });
    const text = seriesCalendars([edition(), older], options).get("test");
    const uids = parse(text).events.map((event) => event.uid);
    expect(uids).toEqual([
      "test-2026-main-submission@cfp-tracker",
      "test-2026-main-conference@cfp-tracker",
      "test-2027-main-submission@cfp-tracker",
      "test-2027-main-notification@cfp-tracker",
      "test-2027-main-conference@cfp-tracker",
    ]);
  });

  it("uses the flat milestones when there are no tracks", () => {
    const flat = edition({ tracks: [] });
    expect(editionMilestones(flat)).toHaveLength(2);
    const detail = edition({ tracks: [{ id: "industry", milestones: [{ type: "submission", at: "2027-02-10T23:59:00-12:00", status: "confirmed" }] }] });
    expect(editionMilestones(detail)).toEqual([{ type: "submission", at: "2027-02-10T23:59:00-12:00", status: "confirmed", track: "industry" }]);
  });

  it("numbers repeated UIDs", () => {
    const items = uniqueUids([{ uid: "a-main-other@x" }, { uid: "a-main-other@x" }, { uid: "b@x" }]);
    expect(items.map((item) => item.uid)).toEqual(["a-main-other@x", "a-main-other-2@x", "b@x"]);
  });

  it("accepts only series ids that are safe as file names", () => {
    expect(isSafeSeriesId("spawc-ws-ai")).toBe(true);
    for (const bad of ["", "../x", "a/b", ".hidden", "a b", null, 3]) expect(isSafeSeriesId(bad)).toBe(false);
  });
});

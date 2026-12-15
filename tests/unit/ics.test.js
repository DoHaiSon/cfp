import ICAL from "ical.js";
import { describe, expect, it } from "vitest";
import { calendarItems } from "../../web/src/calendar_items.js";
import { buildIcs, escapeText, foldLine } from "../../web/src/ics.js";
import { edition } from "./helpers.js";

const labels = { submission: "Submission", conference: "Conference", deadline: "Deadline" };

describe(".ics files", () => {
  const conference = edition({ name: "Hội nghị Quốc gia về Điện tử, Truyền thông và Công nghệ Thông tin; lần thứ 30, rất dài để phải gấp dòng", city: "Đà Nẵng" });
  const items = calendarItems(conference, [
    { type: "submission", track: "main", at: "2027-02-01T23:59:00-12:00" },
    { type: "conference" },
  ], { labels, siteUrl: "https://dohaison.github.io/cfp/" });
  const text = buildIcs(items, { name: "CFP Tracker", stamp: "2026-12-15T00:00:00Z", refreshHours: 12 });

  it("parses with ical.js", () => {
    const component = new ICAL.Component(ICAL.parse(text));
    const events = component.getAllSubcomponents("vevent").map((item) => new ICAL.Event(item));
    expect(events).toHaveLength(2);
    expect(events[0].uid).toBe("test-2027-main-submission@cfp-tracker");
    expect(events[0].startDate.toJSDate().toISOString()).toBe("2027-02-02T11:29:00.000Z");
    expect(events[0].description).toContain("Hội nghị Quốc gia");
    expect(events[1].startDate.isDate).toBe(true);
    expect(events[1].startDate.toString()).toBe("2027-06-01");
    expect(events[1].endDate.toString()).toBe("2027-06-04");
    expect(events[1].location).toBe("Đà Nẵng, VN");
  });

  it("uses CRLF and folds long lines without breaking characters", () => {
    expect(text.endsWith("\r\n")).toBe(true);
    for (const line of text.split("\r\n")) expect(new TextEncoder().encode(line).length).toBeLessThanOrEqual(75);
    const folded = foldLine(`DESCRIPTION:${"Điện ".repeat(40)}`);
    expect(folded.replace(/\r\n /g, "")).toBe(`DESCRIPTION:${"Điện ".repeat(40)}`);
  });

  it("escapes special characters", () => {
    expect(escapeText("a, b; c\\d\ne")).toBe("a\\, b\\; c\\\\d\\ne");
  });

  it("keeps the same UID across builds", () => {
    const again = buildIcs(calendarItems(conference, [{ type: "submission", track: "main", at: "2027-02-08T23:59:00-12:00" }], { labels }));
    expect(again).toContain("UID:test-2027-main-submission@cfp-tracker");
  });
});

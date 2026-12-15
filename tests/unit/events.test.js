import { describe, expect, it } from "vitest";
import { eventTitle, localDay, nextDay, toEvents, typeOrder } from "../../web/src/events.js";
import { edition } from "./helpers.js";

const labels = { submission: "Submission", notification: "Notification", conference: "Conference", abstract: "Abstract" };

describe("calendar events", () => {
  it("names events by acronym, year and type", () => {
    expect(eventTitle(edition({ acronym: "ICASSP" }), "submission", labels)).toBe("ICASSP 2027 · Submission");
    expect(eventTitle(edition({ acronym: "ISPR 2027" }), "submission", labels, "industry")).toBe("ISPR 2027 · Submission (industry)");
  });

  it("makes the event days one span, with the end day not included", () => {
    const [span] = toEvents([edition()], { labels, types: ["conference"] });
    expect(span.start).toBe("2027-06-01");
    expect(span.end).toBe("2027-06-04");
    expect(span.allDay).toBe(true);
    expect(nextDay("2027-12-31")).toBe("2028-01-01");
  });

  it("skips milestones to be announced and marks uncertain ones", () => {
    const events = toEvents([edition({
      kind: "workshop",
      milestones: [
        { type: "submission", at: null, status: "tbd", track: "main", extended_count: 0 },
        { type: "abstract", at: "2027-01-10T23:59:00Z", status: "predicted", track: "main", extended_count: 0 },
        { type: "notification", at: "2027-02-10T23:59:00Z", status: "confirmed", track: "main", extended_count: 3 },
      ],
    })], { labels });
    const kinds = events.map((event) => event.extendedProps.type);
    expect(kinds).toEqual(["conference", "abstract", "notification"]);
    expect(events[1].classNames).toContain("ev-uncertain");
    expect(events[1].classNames).toContain("ev-workshop");
    expect(events[2].extendedProps.extended).toBe(3);
  });

  it("lists deadlines first, then the event days, then other dates", () => {
    expect(typeOrder("submission")).toBe(0);
    expect(typeOrder("abstract")).toBe(0);
    expect(typeOrder("conference")).toBe(1);
    expect(typeOrder("camera_ready")).toBe(2);
    const [span, deadline] = toEvents([edition()], { labels, types: ["conference", "submission"] });
    expect(span.extendedProps).toMatchObject({ order: 1, name: "TEST 2027", label: "Conference" });
    expect(deadline.extendedProps).toMatchObject({ order: 0, name: "TEST 2027", label: "Submission" });
  });

  it("shows only the chosen types", () => {
    const events = toEvents([edition()], { labels, types: ["notification"] });
    expect(events.map((event) => event.extendedProps.type)).toEqual(["notification"]);
  });

  it("places a deadline on the viewer's local day", () => {
    const at = "2027-02-01T23:59:00-12:00";
    const date = new Date(at);
    const pad = (value) => String(value).padStart(2, "0");
    expect(localDay(at)).toBe(`${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`);
  });
});

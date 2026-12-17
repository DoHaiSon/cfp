import { describe, expect, it } from "vitest";
import { eventsByDay, moveDay } from "../../web/src/month_math.js";
import { DOT_ORDER, MAX_DOTS, addYears, dayDigest, monthsToRedraw, stayInYear, yearDigest, yearMonths, yearOf } from "../../web/src/year_math.js";

/**
 * A calendar event as ``toEvents`` makes it.
 *
 * Parameters
 * ----------
 * type
 *     Milestone type.
 * start
 *     First day.
 * end
 *     Day after the last, or empty for one day.
 *
 * Returns
 * -------
 * The event.
 */
function event(type, start, end = "") {
  return { start, end: end || undefined, title: `${type} ${start}`, extendedProps: { type } };
}

describe("year arithmetic", () => {
  it("lists the first day of each month of the year", () => {
    const months = yearMonths("2027-06-15");
    expect(months).toHaveLength(12);
    expect(months[0]).toBe("2027-01-01");
    expect(months[11]).toBe("2027-12-01");
    expect(new Set(months).size).toBe(12);
  });

  it("moves by whole years and keeps the day in its month", () => {
    expect(addYears("2027-03-09", 1)).toBe("2028-03-09");
    expect(addYears("2027-03-09", -2)).toBe("2025-03-09");
    expect(addYears("2028-02-29", 1)).toBe("2029-02-28");
    expect(yearOf("2027-12-31")).toBe(2027);
  });

  it("keeps the arrow keys inside the year", () => {
    expect(stayInYear("2027-12-31", moveDay("2027-12-31", "ArrowRight"))).toBe(null);
    expect(stayInYear("2027-01-01", moveDay("2027-01-01", "ArrowUp"))).toBe(null);
    expect(stayInYear("2027-03-31", moveDay("2027-03-31", "ArrowRight"))).toBe("2027-04-01");
    expect(stayInYear("2027-11-15", moveDay("2027-11-15", "PageDown"))).toBe("2027-12-15");
    expect(stayInYear("nope", "2027-01-01")).toBe(null);
  });
});

describe("what a day of the year shows", () => {
  it("draws one dot per deadline type, most pressing first", () => {
    const digest = dayDigest([event("notification", "2027-03-09"), event("submission", "2027-03-09"), event("submission", "2027-03-09")]);
    expect(digest).toEqual({ count: 3, conference: false, types: ["submission", "notification"], more: 0 });
  });

  it("marks conference days apart from the dots", () => {
    const digest = dayDigest([event("conference", "2027-03-09"), event("abstract", "2027-03-09")]);
    expect(digest.conference).toBe(true);
    expect(digest.types).toEqual(["abstract"]);
    expect(dayDigest([event("conference", "2027-03-09")]).types).toEqual([]);
  });

  it("caps the dots and counts unknown types as other", () => {
    const list = [...DOT_ORDER, "keynote"].map((type) => event(type, "2027-03-09"));
    const digest = dayDigest(list);
    expect(digest.types).toEqual(DOT_ORDER.slice(0, MAX_DOTS));
    expect(digest.more).toBe(DOT_ORDER.length - MAX_DOTS);
    expect(dayDigest([event("keynote", "2027-03-09")]).types).toEqual(["other"]);
    expect(dayDigest(null)).toEqual({ count: 0, conference: false, types: [], more: 0 });
  });

  it("digests only the days of the year asked for", () => {
    const byDay = eventsByDay([
      event("submission", "2026-12-31"),
      event("conference", "2027-12-30", "2028-01-03"),
      event("abstract", "2027-05-04"),
    ]);
    const digest = yearDigest(byDay, "2027-08-01");
    expect([...digest.keys()].sort()).toEqual(["2027-05-04", "2027-12-30", "2027-12-31"]);
    expect(digest.get("2027-12-31").conference).toBe(true);
    expect(yearDigest(new Map(), "2027-01-01").size).toBe(0);
  });

  it("digests a year of thousands of events quickly", () => {
    const events = [];
    for (let index = 0; index < 2600; index += 1) {
      const month = String((index % 12) + 1).padStart(2, "0");
      const day = String((index % 28) + 1).padStart(2, "0");
      events.push(event(DOT_ORDER[index % DOT_ORDER.length], `2027-${month}-${day}`));
      events.push(event("conference", `2027-${month}-${day}`, `2027-${month}-${String(Math.min(28, (index % 28) + 4)).padStart(2, "0")}`));
    }
    const byDay = eventsByDay(events);
    const started = performance.now();
    const digest = yearDigest(byDay, "2027-01-01");
    expect(performance.now() - started).toBeLessThan(200);
    expect(digest.size).toBeGreaterThan(200);
  });
});

describe("drawing the year again", () => {
  const months = (year, marks = {}) => ({
    year,
    months: Array.from({ length: 12 }, (_, index) => `<section>${year}-${index}${marks[index] || ""}</section>`),
  });

  it("keeps every month when nothing in the year changed", () => {
    expect(monthsToRedraw(months(2027), months(2027))).toEqual([]);
  });

  it("draws again only the months that changed", () => {
    expect(monthsToRedraw(months(2027), months(2027, { 2: " dot", 11: " band" }))).toEqual([2, 11]);
  });

  it("draws all the months of another year or of a grid not drawn yet", () => {
    expect(monthsToRedraw(months(2027), months(2028))).toBe(null);
    expect(monthsToRedraw({ year: 0, months: [] }, months(2027))).toBe(null);
    expect(monthsToRedraw(null, months(2027))).toBe(null);
  });
});

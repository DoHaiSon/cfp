import { describe, expect, it } from "vitest";
import { SHEET, SWIPE, sheetRelease, swipeDecision } from "../../web/src/gestures.js";
import {
  MAX_SPAN_DAYS, addDays, addMonths, dayMarks, daysInMonth, eventDays, eventsByDay, isDay, localToday, monthMatrix,
  monthStart, moveDay, nextSelection, sameMonth, weekStart, weekday,
} from "../../web/src/month_math.js";
import { PHONE_WIDTH, SIDEBAR_KEY, isPhone, saveSidebar, sidebarLayout, storedSidebar } from "../../web/src/sidebar_state.js";

/**
 * A ``localStorage`` stand in.
 *
 * Parameters
 * ----------
 * values
 *     Starting content.
 *
 * Returns
 * -------
 * An object with ``getItem``, ``setItem``, ``removeItem`` and ``values``.
 */
function memoryStorage(values = {}) {
  const store = { ...values };
  return {
    values: store,
    getItem: (key) => (key in store ? store[key] : null),
    setItem: (key, value) => { store[key] = String(value); },
    removeItem: (key) => { delete store[key]; },
  };
}

/**
 * A calendar event as ``toEvents`` makes it.
 *
 * Parameters
 * ----------
 * start
 *     First day.
 * fields
 *     Fields to set or replace.
 *
 * Returns
 * -------
 * The event.
 */
function event(start, fields = {}) {
  return { id: `${start}-${fields.title || "x"}`, title: "X", start, allDay: true, extendedProps: { type: "submission" }, ...fields };
}

describe("day arithmetic", () => {
  it("adds days across months, years and summer time", () => {
    expect(addDays("2027-01-31", 1)).toBe("2027-02-01");
    expect(addDays("2027-01-01", -1)).toBe("2026-12-31");
    expect(addDays("2027-03-27", 2)).toBe("2027-03-29");
    expect(addDays("2028-02-28", 1)).toBe("2028-02-29");
  });

  it("adds months and keeps the day inside the target month", () => {
    expect(addMonths("2027-01-31", 1)).toBe("2027-02-28");
    expect(addMonths("2028-01-31", 1)).toBe("2028-02-29");
    expect(addMonths("2027-03-15", -3)).toBe("2026-12-15");
    expect(addMonths("2027-12-05", 1)).toBe("2028-01-05");
  });

  it("knows month starts, lengths, weekdays and week starts", () => {
    expect(monthStart("2027-03-19")).toBe("2027-03-01");
    expect(daysInMonth("2027-02-10")).toBe(28);
    expect(daysInMonth("2027-12-01")).toBe(31);
    expect(weekday("2027-03-01")).toBe(1);
    expect(weekStart("2027-03-07", 1)).toBe("2027-03-01");
    expect(weekStart("2027-03-07", 0)).toBe("2027-03-07");
    expect(sameMonth("2027-03-01", "2027-03-31")).toBe(true);
    expect(sameMonth("2027-03-01", "2026-03-01")).toBe(false);
    expect(isDay("2027-03-01")).toBe(true);
    expect(isDay("2027-3-1")).toBe(false);
    expect(localToday(new Date(2027, 2, 5, 23, 30))).toBe("2027-03-05");
  });
});

describe("month matrix", () => {
  it("draws six full weeks starting on Monday", () => {
    const weeks = monthMatrix("2027-03-19");
    expect(weeks).toHaveLength(6);
    expect(weeks.every((week) => week.length === 7)).toBe(true);
    expect(weeks[0][0]).toEqual({ day: "2027-03-01", inMonth: true });
    expect(weeks[4][2]).toEqual({ day: "2027-03-31", inMonth: true });
    expect(weeks[5][6]).toEqual({ day: "2027-04-11", inMonth: false });
  });

  it("draws only the weeks of the month when asked", () => {
    const weeks = monthMatrix("2027-03-01", { weeks: "auto" });
    expect(weeks).toHaveLength(5);
    expect(weeks[4][6]).toEqual({ day: "2027-04-04", inMonth: false });
    expect(monthMatrix("2027-02-01", { weeks: "auto" })).toHaveLength(4);
  });

  it("can start the week on Sunday", () => {
    const weeks = monthMatrix("2027-03-01", { firstDay: 0, weeks: "auto" });
    expect(weeks[0][0]).toEqual({ day: "2027-02-28", inMonth: false });
    expect(weeks[0][1]).toEqual({ day: "2027-03-01", inMonth: true });
  });
});

describe("keyboard in a month grid", () => {
  it("moves by day, week, week end and month", () => {
    expect(moveDay("2027-03-10", "ArrowLeft")).toBe("2027-03-09");
    expect(moveDay("2027-03-10", "ArrowRight")).toBe("2027-03-11");
    expect(moveDay("2027-03-10", "ArrowUp")).toBe("2027-03-03");
    expect(moveDay("2027-03-31", "ArrowDown")).toBe("2027-04-07");
    expect(moveDay("2027-03-10", "Home")).toBe("2027-03-08");
    expect(moveDay("2027-03-10", "End")).toBe("2027-03-14");
    expect(moveDay("2027-03-31", "PageUp")).toBe("2027-02-28");
    expect(moveDay("2027-03-10", "PageDown")).toBe("2027-04-10");
    expect(moveDay("2027-03-10", "Enter")).toBe(null);
  });
});

describe("selected day", () => {
  it("keeps the selection inside the shown month, else today, else the first", () => {
    expect(nextSelection("2027-03-09", "2027-03-01", "2026-12-15")).toBe("2027-03-09");
    expect(nextSelection("2027-03-09", "2027-04-01", "2026-12-15")).toBe("2027-04-01");
    expect(nextSelection("2027-03-09", "2026-12-01", "2026-12-15")).toBe("2026-12-15");
    expect(nextSelection("", "2026-12-20", "2026-12-15")).toBe("2026-12-15");
  });
});

describe("events of each day", () => {
  it("spreads an event over the days it covers, end not included", () => {
    expect(eventDays({ start: "2027-03-14", end: "2027-03-19" })).toEqual([
      "2027-03-14", "2027-03-15", "2027-03-16", "2027-03-17", "2027-03-18",
    ]);
    expect(eventDays({ start: "2027-03-14" })).toEqual(["2027-03-14"]);
    expect(eventDays({ start: "2027-03-14", end: "2027-03-10" })).toEqual(["2027-03-14"]);
    expect(eventDays({ start: "nope" })).toEqual([]);
    expect(eventDays({ start: "2027-01-01", end: "2029-01-01" })).toHaveLength(MAX_SPAN_DAYS);
  });

  it("indexes events by day in calendar order", () => {
    const conference = event("2027-03-08", { title: "B", end: "2027-03-10", extendedProps: { type: "conference" } });
    const late = event("2027-03-09", { title: "C" });
    const early = event("2027-03-09", { title: "A" });
    const byDay = eventsByDay([late, conference, early]);
    expect(byDay.get("2027-03-08")).toEqual([conference]);
    expect(byDay.get("2027-03-09").map((item) => item.title)).toEqual(["B", "A", "C"]);
    expect(byDay.has("2027-03-10")).toBe(false);
    expect(eventsByDay(null).size).toBe(0);
  });

  it("gives at most a few marks per day and counts the rest", () => {
    const list = ["a", "b", "c", "d", "e"].map((title, index) => event("2027-03-09", {
      title, extendedProps: { type: index === 0 ? "conference" : "submission" },
    }));
    expect(dayMarks(list, 3)).toEqual({ types: ["conference", "submission", "submission"], more: 2 });
    expect(dayMarks([], 3)).toEqual({ types: [], more: 0 });
    expect(dayMarks([{ start: "2027-03-09" }])).toEqual({ types: ["other"], more: 0 });
  });
});

describe("swipe on the month grid", () => {
  it("goes to the next month on a swipe to the left and back on one to the right", () => {
    expect(swipeDecision({ dx: -120, dy: 10, dt: 200 })).toBe("next");
    expect(swipeDecision({ dx: 120, dy: -10, dt: 200 })).toBe("prev");
  });

  it("ignores short, slow and mostly vertical moves", () => {
    expect(swipeDecision({ dx: -(SWIPE.minDistance - 1), dy: 0, dt: 100 })).toBe(null);
    expect(swipeDecision({ dx: -200, dy: 0, dt: SWIPE.maxTime + 1 })).toBe(null);
    expect(swipeDecision({ dx: -100, dy: 80, dt: 200 })).toBe(null);
    expect(swipeDecision({ dx: 20, dy: 300, dt: 200 })).toBe(null);
    expect(swipeDecision(null)).toBe(null);
  });

  it("takes other thresholds", () => {
    expect(swipeDecision({ dx: -30, dy: 0, dt: 100 }, { minDistance: 20 })).toBe("next");
  });
});

describe("drag on the bottom sheet", () => {
  it("closes when dragged far enough or flicked down", () => {
    expect(sheetRelease({ dy: 200, dt: 900, height: 600 })).toBe(true);
    expect(sheetRelease({ dy: 170, dt: 900, height: 600 })).toBe(true);
    expect(sheetRelease({ dy: 60, dt: 60, height: 600 })).toBe(true);
  });

  it("springs back on a short or slow drag and on a drag up", () => {
    expect(sheetRelease({ dy: 60, dt: 600, height: 600 })).toBe(false);
    expect(sheetRelease({ dy: SHEET.minDistance - 1, dt: 10, height: 600 })).toBe(false);
    expect(sheetRelease({ dy: -200, dt: 100, height: 600 })).toBe(false);
    expect(sheetRelease({ dy: 50, dt: 900, height: 160 })).toBe(true);
  });
});

describe("sidebar state", () => {
  it("is open unless closed was stored", () => {
    expect(storedSidebar(memoryStorage())).toBe("open");
    expect(storedSidebar(memoryStorage({ [SIDEBAR_KEY]: "closed" }))).toBe("closed");
    expect(storedSidebar(memoryStorage({ [SIDEBAR_KEY]: "nonsense" }))).toBe("open");
    expect(storedSidebar({ getItem() { throw new Error("blocked"); } })).toBe("open");
    expect(storedSidebar(null)).toBe("open");
  });

  it("stores only the closed choice", () => {
    const storage = memoryStorage();
    saveSidebar(storage, "closed");
    expect(storage.values).toEqual({ [SIDEBAR_KEY]: "closed" });
    saveSidebar(storage, "open");
    expect(storage.values).toEqual({});
    expect(() => saveSidebar({ setItem() { throw new Error("blocked"); } }, "closed")).not.toThrow();
  });

  it("docks beside the calendar on wide screens and is a sheet on phones", () => {
    expect(isPhone(PHONE_WIDTH)).toBe(true);
    expect(isPhone(PHONE_WIDTH + 1)).toBe(false);
    expect(sidebarLayout(1280, "open", false)).toEqual({ mode: "docked", visible: true });
    expect(sidebarLayout(1280, "closed", true)).toEqual({ mode: "docked", visible: false });
    expect(sidebarLayout(390, "open", false)).toEqual({ mode: "sheet", visible: false });
    expect(sidebarLayout(390, "closed", true)).toEqual({ mode: "sheet", visible: true });
  });
});

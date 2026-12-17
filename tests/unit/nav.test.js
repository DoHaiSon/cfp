import { afterEach, describe, expect, it, vi } from "vitest";
import { flashDay, goToDate, setDateHandler } from "../../web/src/nav.js";
import { localDay } from "../../web/src/events.js";
import { searchTarget } from "../../web/src/upcoming.js";
import { edition } from "./helpers.js";

describe("search target", () => {
  const item = edition();

  it("is the first day of the event when it has one", () => {
    expect(searchTarget(item, new Date("2027-01-15T00:00:00Z"))).toBe("2027-06-01");
    expect(searchTarget(item, new Date("2028-01-01T00:00:00Z"))).toBe("2027-06-01");
  });

  it("is the next deadline without event dates", () => {
    const undated = edition({ start: null, end: null });
    expect(searchTarget(undated, new Date("2027-01-15T00:00:00Z"))).toBe(localDay(item.milestones[0].at));
  });

  it("is empty without any date", () => {
    expect(searchTarget(edition({ start: null, end: null, milestones: [] }))).toBe("");
    expect(searchTarget(null)).toBe("");
  });
});

describe("go to date", () => {
  afterEach(() => setDateHandler(null));

  it("calls the handler with the day", async () => {
    const job = vi.fn();
    setDateHandler(job);
    await expect(goToDate("2027-01-10T09:00:00Z")).resolves.toBe(true);
    expect(job).toHaveBeenCalledWith("2027-01-10");
  });

  it("does nothing for a bad day or without a handler", async () => {
    await expect(goToDate("2027-01-10")).resolves.toBe(false);
    const job = vi.fn();
    setDateHandler(job);
    await expect(goToDate("")).resolves.toBe(false);
    await expect(goToDate("soon")).resolves.toBe(false);
    expect(job).not.toHaveBeenCalled();
  });

  it("marks the cells of the day for a moment", () => {
    vi.useFakeTimers();
    const cell = () => {
      const names = new Set();
      return { offsetWidth: 1, classList: { add: (name) => names.add(name), remove: (name) => names.delete(name), has: (name) => names.has(name) } };
    };
    const cells = [cell(), cell()];
    const root = { querySelectorAll: vi.fn(() => cells) };
    flashDay(root, "2027-01-10");
    expect(root.querySelectorAll).toHaveBeenCalledWith('[data-date="2027-01-10"], [data-day="2027-01-10"]');
    expect(cells.every((item) => item.classList.has("day-flash"))).toBe(true);
    vi.runAllTimers();
    expect(cells.some((item) => item.classList.has("day-flash"))).toBe(false);
    vi.useRealTimers();
  });
});

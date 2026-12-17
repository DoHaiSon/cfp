import { describe, expect, it, vi } from "vitest";
import { pageKey, pageStep, zoomTransform } from "../../web/src/calendar_view.js";
import { createWheelPull, dragAxis, dragOffset, SETTLE, swipeSettle, WHEEL, wheelDelta } from "../../web/src/gestures.js";
import { afterMotion, isMoving, slideOnChange, whenIdle, zoomView } from "../../web/src/transitions.js";

describe("pages of the calendar", () => {
  it("keys a month page by its month and a year page by its year", () => {
    expect(pageKey("month", "2027-03-09")).toBe("2027-03");
    expect(pageKey("year", "2027-03-09")).toBe("2027");
    expect(pageKey("week", "2027-03-09")).toBe("2027-03");
  });

  it("slides forward to a later page and back to an earlier one", () => {
    expect(pageStep({ view: "month", key: "2027-03" }, { view: "month", key: "2027-04" })).toBe("next");
    expect(pageStep({ view: "month", key: "2027-01" }, { view: "month", key: "2026-12" })).toBe("prev");
    expect(pageStep({ view: "year", key: "2027" }, { view: "year", key: "2028" })).toBe("next");
  });

  it("does not slide for the first page, the same page or a change of view", () => {
    expect(pageStep(null, { view: "month", key: "2027-03" })).toBe(null);
    expect(pageStep({ view: "month", key: "2027-03" }, { view: "month", key: "2027-03" })).toBe(null);
    expect(pageStep({ view: "month", key: "2027-03" }, { view: "year", key: "2027" })).toBe(null);
  });

  it("remembers the page drawn last", () => {
    expect(slideOnChange("month", "2030-01")).toBe(null);
    expect(slideOnChange("month", "2030-02")).toBe("next");
    expect(slideOnChange("month", "2030-02")).toBe(null);
    expect(slideOnChange("year", "2030")).toBe(null);
    expect(slideOnChange("year", "2029")).toBe("prev");
  });
});

describe("zoom between the year and a month", () => {
  it("maps the month view onto the tile it grows from", () => {
    const tile = { left: 100, top: 50, width: 200, height: 160 };
    const month = { left: 0, top: 0, width: 1000, height: 800 };
    expect(zoomTransform(tile, month)).toBe("translate(100px, 50px) scale(0.2, 0.2)");
    expect(zoomTransform(month, tile)).toBe("translate(-100px, -50px) scale(5, 5)");
  });

  it("does nothing for an empty rectangle", () => {
    expect(zoomTransform({ left: 0, top: 0, width: 0, height: 0 }, { left: 0, top: 0, width: 10, height: 10 })).toBe("none");
    expect(zoomTransform(null, { left: 0, top: 0, width: 10, height: 10 })).toBe("none");
  });

  it("still switches the view where nothing can move", () => {
    const update = vi.fn();
    zoomView("year", "month", "2027-03", update);
    expect(update).toHaveBeenCalledTimes(1);
  });
});

describe("dragging the grid sideways", () => {
  const width = 400;

  it("turns the page past a quarter of the width, even slowly", () => {
    expect(swipeSettle({ dx: -width * SETTLE.share, dy: 5, dt: 2000, width })).toBe("next");
    expect(swipeSettle({ dx: width * 0.4, dy: -10, dt: 1500, width })).toBe("prev");
  });

  it("turns the page on a quick flick over a short distance", () => {
    expect(swipeSettle({ dx: -40, dy: 0, dt: 60, width })).toBe("next");
  });

  it("springs back on a short slow drag or a vertical move", () => {
    expect(swipeSettle({ dx: -60, dy: 0, dt: 900, width })).toBe(null);
    expect(swipeSettle({ dx: -150, dy: 200, dt: 200, width })).toBe(null);
    expect(swipeSettle(null)).toBe(null);
  });

  it("follows the finger and slows down past the width", () => {
    expect(dragOffset(-120, width)).toBe(-120);
    expect(Math.abs(dragOffset(-800, width))).toBeLessThan(width + 400 / 3 + 1);
    expect(Math.abs(dragOffset(-800, width))).toBeGreaterThan(width);
  });

  it("locks the axis once the move is long enough", () => {
    expect(dragAxis(3, 2)).toBe("");
    expect(dragAxis(-20, 4)).toBe("x");
    expect(dragAxis(5, 30)).toBe("y");
  });
});

describe("work that waits for the motion", () => {
  it("runs at once when nothing moves", () => {
    const job = vi.fn();
    expect(isMoving()).toBe(false);
    afterMotion(job);
    expect(job).toHaveBeenCalledTimes(1);
  });

  it("waits for an idle moment, 300 ms where the browser has no idle callback", () => {
    vi.useFakeTimers();
    try {
      const job = vi.fn();
      whenIdle(job);
      vi.advanceTimersByTime(299);
      expect(job).not.toHaveBeenCalled();
      vi.advanceTimersByTime(1);
      expect(job).toHaveBeenCalledTimes(1);
    } finally {
      vi.useRealTimers();
    }
  });
});


describe("wheel that turns pages", () => {
  it("counts lines and pages in pixels and turns Shift into a sideways move", () => {
    expect(wheelDelta({ deltaX: 0, deltaY: 100, deltaMode: 0 })).toEqual({ dx: 0, dy: 100 });
    expect(wheelDelta({ deltaX: 0, deltaY: 3, deltaMode: 1 })).toEqual({ dx: 0, dy: 3 * WHEEL.line });
    expect(wheelDelta({ deltaX: 0, deltaY: -1, deltaMode: 2 })).toEqual({ dx: 0, dy: -WHEEL.page });
    expect(wheelDelta({ deltaX: 0, deltaY: 40, deltaMode: 0, shiftKey: true })).toEqual({ dx: 40, dy: 0 });
    expect(wheelDelta({ deltaX: 30, deltaY: 0, deltaMode: 0, shiftKey: true })).toEqual({ dx: 30, dy: 0 });
  });

  it("follows a short pull and springs back when the wheel goes still", () => {
    const wheel = createWheelPull();
    expect(wheel.feed(20, 0)).toEqual({ pull: 20, turn: null });
    expect(wheel.feed(20, 16)).toEqual({ pull: 40, turn: null });
    expect(wheel.pulling()).toBe(true);
    expect(wheel.settle(200)).toBe(null);
    expect(wheel.pulling()).toBe(false);
  });

  it("turns once the wheel goes still after a long enough pull", () => {
    const wheel = createWheelPull();
    expect(wheel.feed(-100, 0)).toEqual({ pull: -100, turn: null });
    expect(wheel.settle(200)).toBe("prev");
  });

  it("turns at once past the commit, down for the next", () => {
    const wheel = createWheelPull();
    expect(wheel.feed(100, 0).turn).toBe(null);
    expect(wheel.feed(100, 16)).toEqual({ pull: 200, turn: "next" });
  });

  it("turns a single page for a whole flick and its glide", () => {
    const wheel = createWheelPull();
    const turns = [];
    for (let time = 0; time < 1200; time += 16) turns.push(wheel.feed(120 - time / 12, time).turn);
    expect(turns.filter(Boolean)).toEqual(["next"]);
    expect(wheel.settle(1300)).toBe(null);
    expect(wheel.feed(200, 1200 + WHEEL.quiet + 1).turn).toBe("next");
  });

  it("turns nothing while the slide runs, even after a pause", () => {
    const wheel = createWheelPull();
    expect(wheel.feed(200, 0).turn).toBe("next");
    expect(wheel.feed(200, WHEEL.quiet + 10).turn).toBe(null);
    expect(wheel.feed(200, 2 * WHEEL.quiet + 20).turn).toBe(null);
    expect(wheel.feed(200, 2000).turn).toBe("next");
  });

  it("ends at rest when the pull is taken back past its start", () => {
    const wheel = createWheelPull();
    wheel.feed(50, 0);
    expect(wheel.feed(-80, 10)).toEqual({ pull: 0, turn: null });
    expect(wheel.settle(200)).toBe(null);
  });

  /** Moves of one trackpad swipe and its glide, 16 ms apart from ``time``. */
  function swipe(wheel, time, sign = 1) {
    const moves = [4, 12, 30, 45, 40];
    for (let size = 36; size >= 1; size *= 0.88) moves.push(Math.round(size * 10) / 10);
    const turns = [];
    moves.forEach((move, index) => turns.push(wheel.feed(sign * move, time + index * 16).turn));
    return { turns: turns.filter(Boolean), end: time + moves.length * 16 };
  }

  it("turns a page for each trackpad swipe, though each starts during the glide of the last", () => {
    const wheel = createWheelPull();
    let time = 0;
    const turns = [];
    for (let count = 0; count < 6; count += 1) {
      const result = swipe(wheel, time);
      turns.push(...result.turns);
      // The next swipe starts with no pause, while the glide still fades.
      time = result.end;
    }
    expect(turns).toEqual(["next", "next", "next", "next", "next", "next"]);
  });

  it("turns back at once for a swipe the other way during the glide", () => {
    const wheel = createWheelPull();
    const first = swipe(wheel, 0);
    expect(first.turns).toEqual(["next"]);
    expect(swipe(wheel, first.end, -1).turns).toEqual(["prev"]);
  });

  it("takes no wobble of a glide for a new swipe", () => {
    const wheel = createWheelPull();
    expect(wheel.feed(200, 0).turn).toBe("next");
    const turns = [];
    // A glide of 1.2 s that fades with a jitter, long past the slide.
    for (let index = 0; index < 75; index += 1) {
      const move = 20 * 0.97 ** index + (index % 2 ? 1.5 : -1.5);
      turns.push(wheel.feed(move, 16 + index * 16).turn);
    }
    expect(turns.filter(Boolean)).toEqual([]);
  });

  it("takes no moves sent together by a busy browser for a new swipe", () => {
    const wheel = createWheelPull();
    expect(wheel.feed(200, 0).turn).toBe("next");
    const turns = [];
    let time = 0;
    let size = 40;
    for (let index = 0; index < 60; index += 1) {
      // Every fifth time, three frames of the glide come as one move.
      const frames = index % 5 === 4 ? 3 : 1;
      let move = 0;
      for (let frame = 0; frame < frames; frame += 1) {
        size *= 0.95;
        move += size;
      }
      time += 16 * frames;
      turns.push(wheel.feed(move, time).turn);
    }
    expect(turns.filter(Boolean)).toEqual([]);
  });

  it("keeps to the scroll a swipe that reaches the end of what it scrolls", () => {
    const wheel = createWheelPull();
    // The swipe grows while it scrolls a list, then the list ends.
    [3, 8, 16, 28].forEach((move, index) => wheel.hold(index * 16, move));
    const turns = [40, 44, 40, 30, 22].map((move, index) => wheel.feed(move, 64 + index * 16).turn);
    expect(turns.filter(Boolean)).toEqual([]);
  });

  it("ignores the rest of a gesture spent scrolling something else", () => {
    const wheel = createWheelPull();
    wheel.hold(0);
    expect(wheel.feed(300, 50)).toEqual({ pull: 0, turn: null });
    expect(wheel.feed(300, 100 + WHEEL.quiet + 1).turn).toBe("next");
  });
});

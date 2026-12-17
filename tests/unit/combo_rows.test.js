import { describe, expect, it } from "vitest";
import { ALL, LIST_MAX, LIST_MIN, comboRows, listRoom, pickRow } from "../../web/src/combo_rows.js";

const options = [
  { value: "signal-processing", label: "Signal processing", count: 12 },
  { value: "networking", label: "Networking", count: 30 },
  { value: "security", label: "Security", count: 7 },
];

describe("combo box rows", () => {
  it("lists All and then every option when nothing is typed", () => {
    const rows = comboRows(options, [], "", "All");
    expect(rows.map((row) => row.value)).toEqual([ALL, "signal-processing", "networking", "security"]);
    expect(rows[0]).toMatchObject({ label: "All", selected: true });
    expect(rows.slice(1).every((row) => !row.selected)).toBe(true);
    expect(rows[2].count).toBe(30);
  });

  it("does not filter by the word the field reads", () => {
    expect(comboRows(options, [], "All", "All")).toHaveLength(options.length + 1);
    expect(comboRows(options, [], "  all ", "All")).toHaveLength(options.length + 1);
  });

  it("ticks the chosen options and leaves All unticked", () => {
    const rows = comboRows(options, ["networking"], "", "All");
    expect(rows[0].selected).toBe(false);
    expect(rows.find((row) => row.value === "networking").selected).toBe(true);
    expect(rows).toHaveLength(options.length + 1);
  });

  it("narrows the list as the user types, without All", () => {
    expect(comboRows(options, [], "sig", "All").map((row) => row.value)).toEqual(["signal-processing"]);
    expect(comboRows(options, [], "SECU", "All").map((row) => row.value)).toEqual(["security"]);
    expect(comboRows(options, [], "zzz", "All")).toEqual([]);
  });

  it("matches the value too and ignores accents", () => {
    const places = [{ value: "VN", label: "Việt Nam", count: 2 }];
    expect(comboRows(places, [], "viet", "All")).toHaveLength(1);
    expect(comboRows(places, [], "vn", "All")).toHaveLength(1);
  });
});

describe("picking a row", () => {
  it("clears the filter with All", () => {
    expect(pickRow(["a", "b"], ALL)).toEqual([]);
  });

  it("adds an option that is not chosen and drops one that is", () => {
    expect(pickRow(["a"], "b")).toEqual(["a", "b"]);
    expect(pickRow(["a", "b"], "a")).toEqual(["b"]);
  });
});

describe("room for the list", () => {
  it("keeps the whole list when it fits under the field", () => {
    expect(listRoom({ fieldTop: 100, fieldBottom: 140, top: 60, bottom: 700, wanted: 200 })).toEqual({ scroll: 0, height: 200 });
  });

  it("never grows past the most it may be", () => {
    expect(listRoom({ fieldTop: 100, fieldBottom: 140, top: 60, bottom: 900, wanted: 4000 }).height).toBe(LIST_MAX);
  });

  it("scrolls the panel up so the list shows above the keyboard", () => {
    // An iPhone with the keyboard up: 330 px of screen above the keys.
    const room = listRoom({ fieldTop: 280, fieldBottom: 324, top: 60, bottom: 330, wanted: 2000 });
    expect(room.height).toBeLessThanOrEqual(LIST_MAX);
    expect(room.height).toBeGreaterThanOrEqual(LIST_MIN);
    // After the scroll the list ends above the keyboard.
    expect(324 - room.scroll + 6 + room.height).toBeLessThanOrEqual(330);
    // And the field stays under the title.
    expect(280 - room.scroll).toBeGreaterThanOrEqual(60);
  });

  it("does not scroll the field under the title of the panel", () => {
    const room = listRoom({ fieldTop: 70, fieldBottom: 110, top: 60, bottom: 200, wanted: 2000 });
    expect(room.scroll).toBeLessThanOrEqual(10);
    expect(room.height).toBe(LIST_MIN);
  });
});

import { readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import en from "../../web/locales/en.json";
import { fcViewFor } from "../../web/src/calendar_view.js";
import { continentOf } from "../../web/src/continents.js";
import { THEME_KEY, applyTheme, isDark, nextTheme, storedTheme } from "../../web/src/theme.js";
import { countdown, formatOriginal, offsetName } from "../../web/src/timefmt.js";
import { sortEditions } from "../../web/src/table_sort.js";
import { edition } from "./helpers.js";

function fakeStorage(start = {}) {
  const values = { ...start };
  return {
    getItem: (key) => (key in values ? values[key] : null),
    setItem: (key, value) => { values[key] = String(value); },
    removeItem: (key) => { delete values[key]; },
    values,
  };
}

function fakeRoot() {
  const attributes = {};
  return {
    setAttribute: (key, value) => { attributes[key] = value; },
    removeAttribute: (key) => { delete attributes[key]; },
    attributes,
  };
}

describe("theme", () => {
  it("cycles system, light, dark and remembers the choice", () => {
    expect(nextTheme("system")).toBe("light");
    expect(nextTheme("dark")).toBe("system");
    const storage = fakeStorage({ [THEME_KEY]: "weird" });
    expect(storedTheme(storage)).toBe("system");
    const root = fakeRoot();
    applyTheme("dark", root, storage);
    expect(root.attributes["data-theme"]).toBe("dark");
    expect(storage.values[THEME_KEY]).toBe("dark");
    applyTheme("system", root, storage);
    expect(root.attributes["data-theme"]).toBeUndefined();
    expect(storage.values[THEME_KEY]).toBeUndefined();
    expect(isDark("system", true)).toBe(true);
    expect(isDark("light", true)).toBe(false);
  });
});

describe("time", () => {
  it("names AoE and shows the original zone", () => {
    expect(offsetName(-720)).toBe("AoE");
    const text = formatOriginal("2026-09-23T23:59:00-12:00");
    expect(text).toMatch(/23/);
    expect(text).toMatch(/2026/);
    expect(text.endsWith("23:59 AoE")).toBe(true);
    expect(formatOriginal("2026-09-23T23:59:00+07:00").endsWith("23:59 UTC+7")).toBe(true);
  });

  it("counts down only in the last 14 days", () => {
    const now = new Date("2027-01-01T00:00:00Z");
    expect(countdown("2027-01-03T06:30:00Z", now)).toEqual({ days: 2, hours: 6, minutes: 30 });
    expect(countdown("2027-02-01T00:00:00Z", now)).toBeNull();
    expect(countdown("2026-12-31T00:00:00Z", now)).toBeNull();
  });
});

describe("views and places", () => {
  it("keeps the month grid on narrow screens", () => {
    expect(fcViewFor("month", 1200)).toBe("dayGridMonth");
    expect(fcViewFor("week", 1200)).toBe("dayGridWeek");
    expect(fcViewFor("month", 400)).toBe("dayGridMonth");
    expect(fcViewFor("list", 400)).toBe("listMonth");
  });

  it("knows continents", () => {
    expect(continentOf("VN")).toBe("AS");
    expect(continentOf("BR")).toBe("SA");
    expect(continentOf("ZZ")).toBe(null);
  });
});

describe("table sorting", () => {
  it("sorts by rank with missing ranks last", () => {
    const list = [
      edition({ id: "c", rank_latest: { source: "ICORE2026", rank: "C", match: "exact_acronym" } }),
      edition({ id: "none", rank_latest: null }),
      edition({ id: "astar", rank_latest: { source: "ICORE2026", rank: "A*", match: "exact_acronym" } }),
    ];
    const context = { rankSource: "ICORE2026", rankings: null, now: new Date("2027-01-01T00:00:00Z") };
    expect(sortEditions(list, "rank", "asc", context).map((item) => item.id)).toEqual(["astar", "c", "none"]);
    expect(sortEditions(list, "rank", "desc", context).map((item) => item.id)).toEqual(["c", "astar", "none"]);
  });
});

describe("interface strings", () => {
  it("has every key the code and page use", () => {
    const folder = join(import.meta.dirname, "../../web/src");
    const sources = readdirSync(folder).filter((name) => name.endsWith(".js")).map((name) => readFileSync(join(folder, name), "utf8"));
    sources.push(readFileSync(join(import.meta.dirname, "../../web/index.html"), "utf8"));
    const used = new Set();
    for (const text of sources) {
      for (const match of text.matchAll(/\bt\(\s*["']([\w.]+)["']/g)) used.add(match[1]);
      for (const match of text.matchAll(/data-i18n(?:-label)?="([\w.]+)"/g)) used.add(match[1]);
    }
    const missing = [...used].filter((key) => !(key in en));
    expect(missing).toEqual([]);
  });

  it("has no semicolons in visible text", () => {
    const withSemicolon = Object.entries(en).filter(([, value]) => value.includes(";"));
    expect(withSemicolon).toEqual([]);
  });
});

describe("extraLabel", () => {
  it("hides a label that only repeats the type", async () => {
    const { extraLabel } = await import("../../web/src/model.js");
    expect(extraLabel("submission", "Submission")).toBe(false);
    expect(extraLabel("Camera-ready", "Camera ready")).toBe(false);
    expect(extraLabel(null, "Submission")).toBe(false);
    expect(extraLabel("Full papers", "Submission")).toBe(true);
  });
});

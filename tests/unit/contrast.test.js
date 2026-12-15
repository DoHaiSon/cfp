import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { MILESTONE_TYPES } from "../../web/src/model.js";

const css = readFileSync(join(import.meta.dirname, "../../web/src/styles/main.css"), "utf8");

/**
 * Custom properties declared in the first rule with a given selector.
 *
 * Parameters
 * ----------
 * text
 *     CSS text to search.
 * selector
 *     The exact selector, such as ``:root``.
 *
 * Returns
 * -------
 * An object from property name, without the dashes, to its value.
 */
function variables(text, selector) {
  const at = text.indexOf(`${selector} {`);
  if (at < 0) throw new Error(`No rule for ${selector}`);
  const body = text.slice(text.indexOf("{", at) + 1, text.indexOf("}", at));
  const values = {};
  for (const match of body.matchAll(/--([\w-]+)\s*:\s*([^;]+);/g)) values[match[1]] = match[2].trim();
  return values;
}

/**
 * Read a hex or rgb(a) color.
 *
 * Parameters
 * ----------
 * value
 *     Color text such as ``#0060df`` or ``rgba(255, 255, 255, 0.78)``.
 *
 * Returns
 * -------
 * A list ``[r, g, b, a]`` with channels from 0 to 255 and alpha from 0 to 1.
 */
function parseColor(value) {
  const text = value.trim();
  if (text.startsWith("#")) {
    let digits = text.slice(1);
    if (digits.length === 3) digits = [...digits].map((digit) => digit + digit).join("");
    return [0, 2, 4].map((at) => parseInt(digits.slice(at, at + 2), 16)).concat(1);
  }
  const match = /^rgba?\(([^)]+)\)$/.exec(text);
  if (!match) throw new Error(`Cannot read color ${value}`);
  const parts = match[1].split(/[\s,/]+/).filter(Boolean).map(Number);
  return [parts[0], parts[1], parts[2], parts[3] ?? 1];
}

/**
 * Paint a color over an opaque backdrop.
 *
 * Parameters
 * ----------
 * front
 *     Color ``[r, g, b, a]``.
 * back
 *     Opaque color ``[r, g, b, 1]``.
 *
 * Returns
 * -------
 * The opaque result.
 */
function over(front, back) {
  const alpha = front[3];
  return [0, 1, 2].map((at) => front[at] * alpha + back[at] * (1 - alpha)).concat(1);
}

/**
 * WCAG 2.1 relative luminance.
 *
 * Parameters
 * ----------
 * color
 *     Opaque color ``[r, g, b, 1]``.
 *
 * Returns
 * -------
 * The luminance from 0 to 1.
 */
function luminance(color) {
  const linear = (channel) => {
    const value = channel / 255;
    return value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4;
  };
  return 0.2126 * linear(color[0]) + 0.7152 * linear(color[1]) + 0.0722 * linear(color[2]);
}

/**
 * WCAG 2.1 contrast ratio of two opaque colors.
 *
 * Parameters
 * ----------
 * one
 *     First color.
 * two
 *     Second color.
 *
 * Returns
 * -------
 * The ratio, from 1 to 21.
 */
function contrast(one, two) {
  const [high, low] = [luminance(one), luminance(two)].sort((a, b) => b - a);
  return (high + 0.05) / (low + 0.05);
}

const light = variables(css, ":root");
const dark = variables(css, ':root[data-theme="dark"]');
const mediaAt = css.indexOf("@media (prefers-color-scheme: dark)");
const systemDark = variables(css.slice(mediaAt), ':root:not([data-theme="light"])');

/**
 * Every pair of a theme that must reach a contrast of 4.5.
 *
 * Parameters
 * ----------
 * vars
 *     Custom properties of the theme.
 *
 * Returns
 * -------
 * A list of ``{name, ratio}``.
 */
function pairs(vars) {
  const color = (name) => parseColor(vars[name]);
  const bg = color("bg");
  const surfaceStrong = over(color("surface-strong"), bg);
  const surface = over(color("surface"), bg);
  const tint = parseFloat(vars["event-tint"]) / 100;
  const result = [];
  const check = (name, front, back) => result.push({ name, ratio: contrast(front, back) });
  for (const name of ["text", "muted", "subtle"]) {
    check(`${name} on bg`, color(name), bg);
    check(`${name} on surface-strong`, color(name), surfaceStrong);
  }
  check("accent-text on accent", color("accent-text"), color("accent"));
  check("accent on surface-strong", color("accent"), surfaceStrong);
  check("accent on bg", color("accent"), bg);
  check("danger on surface-strong", color("danger"), surfaceStrong);
  // The conference bar is filled with its color, with its own text color.
  check("on-conference on c-conference", color("on-conference"), color("c-conference"));
  // Popovers, the search panel and the detail card.
  const pop = over(color("surface-pop"), bg);
  for (const name of ["text", "muted", "subtle", "accent"]) check(`${name} on surface-pop`, color(name), pop);
  // A selected search row (a quiet gray fill), whose matching letters are
  // in the accent color.
  const selectedRow = over(color("surface-2"), pop);
  check("text on selected search row", color("text"), selectedRow);
  check("accent on selected search row", color("accent"), selectedRow);
  // An active filter chip on the main card.
  check("text on active chip", color("text"), over(color("accent-soft"), surfaceStrong));
  // Rank tiles and other quiet fills.
  check("muted on surface-2 over surface-pop", color("muted"), over(color("surface-2"), pop));
  for (const type of MILESTONE_TYPES) {
    const event = color(`c-${type}`);
    check(`c-${type} on surface-strong`, event, surfaceStrong);
    const withAlpha = (alpha) => [event[0], event[1], event[2], alpha];
    check(`text on ${type} tint over surface-strong`, color("text"), over(withAlpha(tint), surfaceStrong));
    check(`text on ${type} tint over surface`, color("text"), over(withAlpha(tint), surface));
    check(`text on ${type} hover tint over surface`, color("text"), over(withAlpha(tint + 0.1), surface));
  }
  return result;
}

describe("color contrast", () => {
  it("reads the colors of both themes", () => {
    for (const vars of [light, dark]) {
      for (const name of ["bg", "surface", "surface-strong", "text", "muted", "subtle", "accent", "accent-text"]) {
        expect(() => parseColor(vars[name])).not.toThrow();
      }
    }
    expect(contrast([0, 0, 0, 1], [255, 255, 255, 1])).toBeCloseTo(21, 5);
  });

  it("gives the system dark theme the same colors as the dark theme", () => {
    expect(systemDark).toEqual(dark);
  });

  for (const [theme, vars] of [["light", light], ["dark", dark]]) {
    it(`reaches 4.5 to 1 in the ${theme} theme`, () => {
      const failing = pairs(vars)
        .filter((pair) => pair.ratio < 4.5)
        .map((pair) => `${pair.name}: ${pair.ratio.toFixed(2)}`);
      expect(failing).toEqual([]);
    });
  }
});

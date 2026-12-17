/**
 * The rows of the topic and country combo boxes, and how tall their list
 * may be. Pure functions, no DOM, so they are tested on their own. The combo
 * box itself is in filters_ui.js.
 */
import { foldText } from "./filters.js";

/** Value of the "All" row, which clears the filter. */
export const ALL = "\u0000all";

/** Tallest the list grows, in CSS pixels. */
export const LIST_MAX = 264;

/** Shortest the list gets, even when the screen has less room. */
export const LIST_MIN = 132;

/**
 * Rows to show in the list of a combo box.
 *
 * With nothing typed, or only the word that the field reads while nothing
 * is chosen, the list holds "All" and then every option, so a tap on the
 * field shows each choice. Typing narrows the options to those that have
 * every typed word in their name or value, and leaves "All" out.
 *
 * Parameters
 * ----------
 * options
 *     List of ``{ value, label, count }`` in the order to show.
 * selected
 *     Values chosen now.
 * query
 *     Text in the field.
 * allLabel
 *     Name of the "All" row.
 *
 * Returns
 * -------
 * List of ``{ value, label, count, selected }``. The "All" row has the
 * value ``ALL`` and is selected while nothing else is.
 */
export function comboRows(options, selected, query, allLabel) {
  const chosen = new Set(selected);
  const folded = foldText(query || "").trim();
  const words = folded === foldText(allLabel) ? [] : folded.split(/\s+/).filter(Boolean);
  const rows = [];
  if (!words.length) rows.push({ value: ALL, label: allLabel, count: undefined, selected: chosen.size === 0 });
  for (const option of options) {
    if (words.length) {
      const text = foldText(`${option.label} ${option.value}`);
      if (!words.every((word) => text.includes(word))) continue;
    }
    rows.push({ value: option.value, label: option.label, count: option.count, selected: chosen.has(option.value) });
  }
  return rows;
}

/**
 * Values chosen after a row is picked.
 *
 * Parameters
 * ----------
 * selected
 *     Values chosen now.
 * value
 *     Value of the picked row.
 *
 * Returns
 * -------
 * The new list: empty for "All", without the value if it was chosen,
 * with it added at the end if not.
 */
export function pickRow(selected, value) {
  if (value === ALL) return [];
  return selected.includes(value) ? selected.filter((item) => item !== value) : [...selected, value];
}

/**
 * How tall the list may be and how far the panel should scroll so that the
 * field and its list are both on screen, above the keyboard on a phone.
 *
 * Parameters
 * ----------
 * room
 *     ``{ fieldTop, fieldBottom, top, bottom, wanted }``: the top and
 *     bottom of the field, the top and bottom of the part of the panel that
 *     can be seen (under its title, above its foot and the keyboard), and
 *     the height the whole list needs, all in CSS pixels on screen.
 *
 * Returns
 * -------
 * ``{ scroll, height }``: pixels to scroll the panel down (never less than
 * zero, and never so far that the field goes under the title), and the
 * height to give the list.
 */
export function listRoom({ fieldTop, fieldBottom, top, bottom, wanted }) {
  const gap = 6;
  const fits = bottom - top - (fieldBottom - fieldTop) - gap;
  const height = Math.round(Math.min(Math.max(wanted, 0), LIST_MAX, Math.max(LIST_MIN, fits)));
  const scroll = Math.round(Math.max(0, Math.min(fieldBottom + gap + height - bottom, fieldTop - top)));
  return { scroll, height };
}

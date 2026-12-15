/**
 * The chips of the filter bar: which filter keys each one holds, what its
 * label says and how it is cleared. Pure functions, no DOM.
 */
import { defaultFilters } from "./filters.js";
import { t } from "./i18n.js";

/** Chips in the order of the bar, with the filter keys each one sets. */
export const FILTER_CHIPS = [
  { id: "rank", keys: ["ranks"] },
  { id: "topic", keys: ["topics"] },
  { id: "place", keys: ["continents", "countries"] },
  { id: "kind", keys: ["kinds", "publishers"] },
  { id: "status", keys: ["open", "extended", "hideFlagged", "from", "to"] },
  { id: "types", keys: ["types"] },
];

/**
 * Values a chip has chosen, as short labels.
 *
 * Parameters
 * ----------
 * id
 *     Chip id from ``FILTER_CHIPS``.
 * state
 *     Filter state.
 * labelOf
 *     Function ``(key, value)`` that names one value of a list filter.
 *
 * Returns
 * -------
 * A list of labels, empty when the chip filters nothing.
 */
export function chipValues(id, state, labelOf = (key, value) => value) {
  const chip = FILTER_CHIPS.find((item) => item.id === id);
  if (!chip) return [];
  if (id === "status") {
    const values = [];
    if (state.open) values.push(t("chip.status_open"));
    if (state.extended) values.push(t("chip.status_extended"));
    if (!state.hideFlagged) values.push(t("chip.status_flagged"));
    if (state.from || state.to) values.push(t("chip.status_period"));
    return values;
  }
  const values = [];
  for (const key of chip.keys) for (const value of state[key] || []) values.push(labelOf(key, value));
  return values;
}

/**
 * Text of a chip.
 *
 * Parameters
 * ----------
 * id
 *     Chip id.
 * state
 *     Filter state.
 * labelOf
 *     As for :func:`chipValues`.
 *
 * Returns
 * -------
 * ``{ label, active, count }``. The label is the chip name alone when
 * nothing is chosen, "Rank: A*, A" for one or two values and "Place · 3"
 * for more.
 */
export function chipSummary(id, state, labelOf) {
  const name = t(`chip.${id}`);
  const values = chipValues(id, state, labelOf);
  if (!values.length) return { label: name, active: false, count: 0 };
  const label = values.length <= 2 ? `${name}: ${values.join(", ")}` : `${name} · ${values.length}`;
  return { label, active: true, count: values.length };
}

/**
 * Filter state with one chip set back to its default.
 *
 * Parameters
 * ----------
 * id
 *     Chip id.
 * state
 *     Filter state.
 *
 * Returns
 * -------
 * A new state. The ranking source is kept.
 */
export function clearChip(id, state) {
  const chip = FILTER_CHIPS.find((item) => item.id === id);
  if (!chip) return state;
  const defaults = defaultFilters(state.rankSource);
  const next = { ...state };
  for (const key of chip.keys) next[key] = Array.isArray(defaults[key]) ? [] : defaults[key];
  return next;
}

/**
 * New list of milestone types to show after one is switched.
 *
 * An empty list shows every type, so switching one off from there keeps all
 * the others, and switching the last one back on empties the list again.
 *
 * Parameters
 * ----------
 * types
 *     Types shown now, empty for all.
 * all
 *     Every type.
 * type
 *     Type switched.
 * shown
 *     Whether it should be shown.
 *
 * Returns
 * -------
 * The new list. The last shown type stays shown.
 */
export function toggleType(types, all, type, shown) {
  const set = new Set(types && types.length ? types : all);
  if (shown) set.add(type);
  else set.delete(type);
  // Something must stay on the calendar, so the last type cannot go.
  if (!set.size) return [type];
  if (all.every((item) => set.has(item))) return [];
  return all.filter((item) => set.has(item));
}

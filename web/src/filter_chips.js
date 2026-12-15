/**
 * The filters the page offers and the removable chips that show the active
 * ones: which filter keys each holds, what its chip says and how it is
 * cleared. Pure functions, no DOM.
 */
import { defaultFilters } from "./filters.js";
import { t } from "./i18n.js";

/** Filters in the order of the filter panel, with the keys each one sets. */
export const FILTER_CHIPS = [
  { id: "ranked", keys: ["rankedOnly"] },
  { id: "milestones", keys: ["allMilestones"] },
  { id: "open", keys: ["open"] },
  { id: "rank", keys: ["ranks"] },
  { id: "topic", keys: ["topics"] },
  { id: "country", keys: ["countries"] },
];

/** Filters that are one switch, whose chip reads as its own short name. */
const SWITCHES = { ranked: "rankedOnly", milestones: "allMilestones", open: "open" };

/**
 * Values a filter has chosen, as short labels.
 *
 * Parameters
 * ----------
 * id
 *     Filter id from ``FILTER_CHIPS``.
 * state
 *     Filter state.
 * labelOf
 *     Function ``(key, value)`` that names one value of a list filter.
 *
 * Returns
 * -------
 * A list of labels, empty when the filter is off.
 */
export function chipValues(id, state, labelOf = (key, value) => value) {
  const chip = FILTER_CHIPS.find((item) => item.id === id);
  if (!chip) return [];
  if (SWITCHES[id]) return state[SWITCHES[id]] ? [t(`chip.${id}`)] : [];
  const values = [];
  for (const key of chip.keys) for (const value of state[key] || []) values.push(labelOf(key, value));
  return values;
}

/**
 * Text of the chip of an active filter.
 *
 * Parameters
 * ----------
 * id
 *     Filter id.
 * state
 *     Filter state.
 * labelOf
 *     As for :func:`chipValues`.
 *
 * Returns
 * -------
 * ``{ label, active, count }``. The label is the filter name alone when
 * nothing is chosen, "Rank: A*, A" for one or two values and
 * "Country · 3" for more. A switch reads as its own short name.
 */
export function chipSummary(id, state, labelOf) {
  const name = t(`chip.${id}`);
  const values = chipValues(id, state, labelOf);
  if (!values.length) return { label: name, active: false, count: 0 };
  if (SWITCHES[id]) return { label: values[0], active: true, count: 1 };
  const label = values.length <= 2 ? `${name}: ${values.join(", ")}` : `${name} · ${values.length}`;
  return { label, active: true, count: values.length };
}

/**
 * Ids of the filters that are on.
 *
 * Parameters
 * ----------
 * state
 *     Filter state.
 *
 * Returns
 * -------
 * Ids from ``FILTER_CHIPS``, in their order. The search text is not one.
 */
export function activeChips(state) {
  return FILTER_CHIPS.filter(({ id }) => chipValues(id, state).length > 0).map(({ id }) => id);
}

/**
 * Filter state with one filter set back to its default.
 *
 * Parameters
 * ----------
 * id
 *     Filter id.
 * state
 *     Filter state.
 *
 * Returns
 * -------
 * A new state. The ranking table is kept. A switch is turned off, the
 * "ranked only" one included, which is on by default.
 */
export function clearChip(id, state) {
  const chip = FILTER_CHIPS.find((item) => item.id === id);
  if (!chip) return state;
  const defaults = defaultFilters(state.rankSource);
  const next = { ...state };
  for (const key of chip.keys) {
    next[key] = Array.isArray(defaults[key]) ? [] : typeof defaults[key] === "boolean" ? false : defaults[key];
  }
  return next;
}

/**
 * Filter state with every filter off, the search text included.
 *
 * Parameters
 * ----------
 * state
 *     Filter state.
 *
 * Returns
 * -------
 * The default state on the same ranking table, with the "ranked only"
 * switch off too, so no chip is left.
 */
export function clearAll(state) {
  return { ...defaultFilters(state.rankSource), rankedOnly: false };
}

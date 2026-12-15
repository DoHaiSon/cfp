/**
 * Interface text and formatting.
 *
 * Every visible string comes from ``locales/<lang>.json``. Only English is
 * shipped for now. Adding a language means adding its JSON file and one line
 * in ``LOCALES``.
 */

import en from "../locales/en.json";

export const LOCALES = { en };
export const DEFAULT_LANG = "en";

let current = DEFAULT_LANG;
let strings = LOCALES[DEFAULT_LANG];

/**
 * Language in use.
 *
 * Returns
 * -------
 * The language code, such as ``en``.
 */
export function lang() {
  return current;
}

/**
 * Switch the interface language.
 *
 * Parameters
 * ----------
 * code
 *     Language code. Unknown codes fall back to English.
 */
export function setLang(code) {
  current = LOCALES[code] ? code : DEFAULT_LANG;
  strings = LOCALES[current];
}

/**
 * Text for a key, with ``{name}`` placeholders filled.
 *
 * Parameters
 * ----------
 * key
 *     Key in the locale file.
 * values
 *     Object from placeholder name to value.
 *
 * Returns
 * -------
 * The text. A missing key returns the key itself and logs a warning.
 */
export function t(key, values = {}) {
  let text = strings[key] ?? LOCALES[DEFAULT_LANG][key];
  if (text === undefined) {
    console.warn(`Missing text for "${key}"`);
    return key;
  }
  return text.replace(/\{(\w+)\}/g, (match, name) => (name in values ? String(values[name]) : match));
}

/**
 * Names of the milestone types, for titles and exports.
 *
 * Returns
 * -------
 * An object from type to its display name, plus ``deadline``.
 */
export function typeLabels() {
  const labels = {};
  for (const type of ["abstract", "submission", "notification", "rebuttal", "camera_ready", "registration", "conference", "other", "deadline"]) {
    labels[type] = t(`type.${type}`);
  }
  return labels;
}

let countryNames = null;

/**
 * Name of a country from its ISO code.
 *
 * Parameters
 * ----------
 * code
 *     ISO 3166-1 alpha-2 code, ``ONLINE`` or ``unknown``.
 *
 * Returns
 * -------
 * The name in the interface language.
 */
export function countryName(code) {
  if (code === "ONLINE") return t("filter.online");
  if (!code || code === "unknown") return t("filter.unknown");
  try {
    countryNames = countryNames || new Intl.DisplayNames([current], { type: "region" });
    return countryNames.of(code) || code;
  } catch {
    return code;
  }
}

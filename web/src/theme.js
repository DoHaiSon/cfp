/**
 * Light, dark or system theme.
 *
 * The choice is kept in ``localStorage`` under ``cfp.theme``. Besides it the
 * site stores only whether the sidebar is folded, see sidebar_state.js.
 * "system" removes the attribute so the
 * ``prefers-color-scheme`` rules in the CSS apply and follow the device.
 */

export const THEME_KEY = "cfp.theme";
export const THEMES = ["system", "light", "dark"];

/**
 * Theme that follows another one when the toggle is pressed.
 *
 * Parameters
 * ----------
 * current
 *     Current theme, one of ``THEMES``.
 *
 * Returns
 * -------
 * The next theme in the cycle system, light, dark.
 */
export function nextTheme(current) {
  const index = THEMES.indexOf(current);
  return THEMES[(index + 1) % THEMES.length];
}

/**
 * Theme stored by the user.
 *
 * Parameters
 * ----------
 * storage
 *     Object with ``getItem``, usually ``window.localStorage``.
 *
 * Returns
 * -------
 * One of ``THEMES``, ``system`` when nothing valid is stored.
 */
export function storedTheme(storage) {
  try {
    const value = storage && storage.getItem(THEME_KEY);
    return THEMES.includes(value) ? value : "system";
  } catch {
    return "system";
  }
}

/**
 * Apply a theme to the page and remember it.
 *
 * Parameters
 * ----------
 * theme
 *     One of ``THEMES``.
 * root
 *     Element that carries ``data-theme``, usually ``document.documentElement``.
 * storage
 *     Object with ``setItem`` and ``removeItem``, or ``null`` to not store.
 */
export function applyTheme(theme, root, storage) {
  if (theme === "system") root.removeAttribute("data-theme");
  else root.setAttribute("data-theme", theme);
  if (!storage) return;
  try {
    if (theme === "system") storage.removeItem(THEME_KEY);
    else storage.setItem(THEME_KEY, theme);
  } catch {
    // Storage can be blocked. The theme still applies for this visit.
  }
}

/**
 * Whether the page is drawn dark right now.
 *
 * Parameters
 * ----------
 * theme
 *     One of ``THEMES``.
 * prefersDark
 *     Whether the device asks for dark colors.
 *
 * Returns
 * -------
 * ``true`` when the dark colors are in use.
 */
export function isDark(theme, prefersDark) {
  return theme === "dark" || (theme === "system" && prefersDark);
}

/**
 * Ask for the full record of a conference before its details open: when the
 * pointer rests on its event, when the event gets focus or is pressed, and,
 * once the browser is idle, for the first events on screen.
 */

/** Most records asked for ahead from what is on screen. */
export const VISIBLE_CAP = 8;

/**
 * Edition id of the event under an element.
 *
 * Parameters
 * ----------
 * target
 *     Element an event came from, or anything else.
 *
 * Returns
 * -------
 * The id, or empty.
 */
export function editionIdOf(target) {
  const hit = target && typeof target.closest === "function" ? target.closest("[data-edition]") : null;
  return hit ? hit.dataset.edition || "" : "";
}

/**
 * Ids of the events shown in some containers, in page order, without
 * repeats.
 *
 * Parameters
 * ----------
 * roots
 *     Containers to look in. Hidden ones are skipped.
 * cap
 *     Most ids to return.
 *
 * Returns
 * -------
 * A list of ids.
 */
export function shownEditionIds(roots, cap = VISIBLE_CAP) {
  const ids = [];
  for (const root of roots) {
    if (!root || root.hidden || !root.getClientRects().length) continue;
    for (const element of root.querySelectorAll("[data-edition]")) {
      const id = element.dataset.edition;
      if (!id || ids.includes(id) || !element.getClientRects().length) continue;
      ids.push(id);
      if (ids.length >= cap) return ids;
    }
  }
  return ids;
}

/**
 * Load records ahead on hover, focus and press, anywhere in the page.
 *
 * Parameters
 * ----------
 * root
 *     Element or document to listen on.
 * load
 *     Called with a list of ids to load.
 *
 * Returns
 * -------
 * A function that loads, once the browser is idle, the first events shown
 * in the containers it is given.
 */
export function watchPrefetch(root, load) {
  const ask = (event) => {
    const id = editionIdOf(event.target);
    if (id) load([id]);
  };
  for (const type of ["pointerover", "focusin", "pointerdown"]) root.addEventListener(type, ask, { passive: true });
  let pending = false;
  return (containers) => {
    if (pending) return;
    pending = true;
    const later = (typeof window !== "undefined" && window.requestIdleCallback) || ((job) => setTimeout(job, 300));
    later(() => {
      pending = false;
      const ids = shownEditionIds(containers);
      if (ids.length) load(ids);
    }, { timeout: 3000 });
  };
}

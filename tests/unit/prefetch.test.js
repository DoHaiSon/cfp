import { describe, expect, it, vi } from "vitest";
import { editionIdOf, shownEditionIds, watchPrefetch } from "../../web/src/prefetch.js";

const element = (id, shown = true) => ({ dataset: { edition: id }, getClientRects: () => (shown ? [1] : []) });

describe("prefetch", () => {
  it("finds the edition of the event under an element", () => {
    const event = { dataset: { edition: "icassp-2027" } };
    expect(editionIdOf({ closest: () => event })).toBe("icassp-2027");
    expect(editionIdOf({ closest: () => null })).toBe("");
    expect(editionIdOf(null)).toBe("");
  });

  it("lists shown events once, up to the cap, skipping hidden ones", () => {
    const root = {
      hidden: false,
      getClientRects: () => [1],
      querySelectorAll: () => [element("a"), element("b", false), element("a"), element("c"), element("d")],
    };
    const hidden = { hidden: true, getClientRects: () => [], querySelectorAll: () => [element("z")] };
    expect(shownEditionIds([hidden, root], 2)).toEqual(["a", "c"]);
    expect(shownEditionIds([root])).toEqual(["a", "c", "d"]);
  });

  it("loads on hover, focus and press", () => {
    const listeners = {};
    const root = { addEventListener: (type, handler) => { listeners[type] = handler; } };
    const load = vi.fn();
    watchPrefetch(root, load);
    expect(Object.keys(listeners).sort()).toEqual(["focusin", "pointerdown", "pointerover"]);
    listeners.pointerover({ target: { closest: () => ({ dataset: { edition: "x" } }) } });
    listeners.focusin({ target: { closest: () => null } });
    expect(load).toHaveBeenCalledTimes(1);
    expect(load).toHaveBeenCalledWith(["x"]);
  });
});

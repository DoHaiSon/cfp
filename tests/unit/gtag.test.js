import { describe, expect, it } from "vitest";
import { GTAG_ID, startTag } from "../../web/src/gtag.js";

function fakePage(hostname, readyState = "complete") {
  const added = [];
  const listeners = {};
  const doc = {
    readyState,
    head: { appendChild: (node) => added.push(node) },
    createElement: (tag) => ({ tag, remove() { this.removed = true; } }),
  };
  const win = {
    location: { hostname },
    setTimeout: (job) => job(),
    addEventListener: (type, job) => {
      listeners[type] = job;
    },
  };
  return { win, doc, added, listeners };
}

describe("google tag", () => {
  it("uses the measurement ID shared with File Drop", () => {
    expect(GTAG_ID).toBe("G-F4TYWWTYBS");
  });

  it("is off when the measurement ID is empty", () => {
    const page = fakePage("dohaison.github.io");
    expect(startTag(page.win, page.doc, "")).toBe(false);
    expect(page.added).toHaveLength(0);
    expect(page.win.gtag).toBeUndefined();
  });

  it("sends nothing outside the live site", () => {
    const page = fakePage("localhost");
    expect(startTag(page.win, page.doc, "G-TEST123")).toBe(false);
    expect(page.added).toHaveLength(0);
  });

  it("loads an async script after the page has loaded", () => {
    const page = fakePage("dohaison.github.io", "loading");
    expect(startTag(page.win, page.doc, "G-TEST123")).toBe(true);
    expect(page.added).toHaveLength(0);
    page.listeners.load();
    expect(page.added).toHaveLength(1);
    expect(page.added[0].async).toBe(true);
    expect(page.added[0].src).toBe("https://www.googletagmanager.com/gtag/js?id=G-TEST123");
    expect(page.win.dataLayer.length).toBe(2);
  });

  it("a failed load only removes the script", () => {
    const page = fakePage("dohaison.github.io");
    startTag(page.win, page.doc, "G-TEST123");
    expect(() => page.added[0].onerror()).not.toThrow();
    expect(page.added[0].removed).toBe(true);
  });

  it("never throws when the page is odd", () => {
    expect(startTag({}, {}, "G-TEST123")).toBe(false);
  });
});

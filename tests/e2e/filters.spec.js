/**
 * Search, the filter chips, filters kept in the URL, and the calendar
 * export of the results.
 */
import { readFileSync } from "node:fs";
import { expect, test } from "@playwright/test";
import { SAMPLE_MONTH, SAMPLE_TOPIC, openSite, resultCount } from "./helpers.js";

/**
 * The search field.
 *
 * Parameters
 * ----------
 * page
 *     Playwright page.
 *
 * Returns
 * -------
 * A locator of the field.
 */
function searchField(page) {
  return page.getByRole("combobox", { name: "Search conferences" });
}

/**
 * The rows of the "Conferences" group of the search panel.
 *
 * Parameters
 * ----------
 * page
 *     Playwright page.
 *
 * Returns
 * -------
 * A locator of the rows.
 */
function conferenceRows(page) {
  return page.locator("#search-panel").getByRole("group", { name: "Conferences" }).getByRole("option");
}

test("typing shows matching conferences in a panel under the field", async ({ page }) => {
  await openSite(page, `date=${SAMPLE_MONTH}`);
  const search = searchField(page);
  await expect(search).toBeVisible();
  await search.fill("icassp");
  const panel = page.locator("#search-panel");
  await expect(panel).toBeVisible();
  await expect(search).toHaveAttribute("aria-expanded", "true");
  const first = conferenceRows(page).first();
  await expect(first).toContainText("ICASSP");
  await expect(first.locator("mark").first()).toHaveText("ICASSP");
  await expect(panel.getByRole("option", { name: /Show the result|Show all/ })).toBeVisible();
  // Typing alone does not filter the calendar.
  await expect(page).not.toHaveURL(/q=/);

  await search.press("Escape");
  await expect(panel).toBeHidden();
  await expect(search).toHaveAttribute("aria-expanded", "false");
});

test("choosing a conference with the keyboard opens its details", async ({ page }) => {
  await openSite(page, `date=${SAMPLE_MONTH}`);
  const search = searchField(page);
  await search.fill("ICASSP");
  const first = conferenceRows(page).first();
  await expect(first).toBeVisible();
  await search.press("ArrowDown");
  await expect(first).toHaveAttribute("aria-selected", "true");
  const id = await first.getAttribute("id");
  await expect(search).toHaveAttribute("aria-activedescendant", id);
  await search.press("Enter");

  const detail = page.locator("#detail");
  await expect(detail).toBeVisible();
  await expect(detail.locator("#detail-title")).toContainText("ICASSP");
  await expect(page).toHaveURL(/edition=icassp-2027/);
  await expect(page.locator("#search-panel")).toBeHidden();
  await expect(search).toHaveValue("");
  // The calendar moved to a date of that conference, which is not in March.
  await expect(page.locator("#range-title")).not.toHaveText("March 2027");
});

test("a click on a conference opens it too", async ({ page }) => {
  await openSite(page, `date=${SAMPLE_MONTH}`);
  await searchField(page).fill("neurips");
  await conferenceRows(page).first().click();
  await expect(page.locator("#detail #detail-title")).toContainText("NeurIPS");
  await expect(page).toHaveURL(/edition=neurips-2027/);
});

test("a search with no match says so", async ({ page }) => {
  await openSite(page);
  await searchField(page).fill("zzqxv");
  const panel = page.locator("#search-panel");
  await expect(panel).toBeVisible();
  await expect(panel).toContainText("Nothing matches");
  await expect(panel.getByRole("option")).toHaveCount(0);
});

test("Enter on the text filters the calendar, and the chip removes it", async ({ page }) => {
  await openSite(page);
  const before = await resultCount(page);
  expect(before).toBeGreaterThan(1);
  const search = searchField(page);
  await search.fill("ICASSP");
  await search.press("Enter");
  await expect(page).toHaveURL(/#.*q=ICASSP/);
  await expect.poll(() => resultCount(page)).toBeLessThan(before);
  expect(await resultCount(page)).toBeGreaterThan(0);
  await expect(page.locator("#search-panel")).toBeHidden();
  const remove = page.getByRole("button", { name: "Remove search for ICASSP" });
  await expect(remove).toBeVisible();
  await expect(page.locator("#clear-filters")).toBeVisible();

  await remove.click();
  await expect.poll(() => resultCount(page)).toBe(before);
  await expect(page).not.toHaveURL(/q=/);
  await expect(remove).toBeHidden();
  await expect(search).toHaveValue("");
});

test("a query in the URL fills the field and filters the calendar", async ({ page }) => {
  await openSite(page, "q=ICASSP");
  await expect(searchField(page)).toHaveValue("ICASSP");
  await expect(page.getByRole("button", { name: "Remove search for ICASSP" })).toBeVisible();
  expect(await resultCount(page)).toBeGreaterThan(0);
});

test("a topic in the URL restores that filter", async ({ page }) => {
  // A fresh load with the filter in the address, not a hash change.
  await openSite(page, `topic=${SAMPLE_TOPIC.id}`);
  await expect(page).toHaveURL(new RegExp(`#.*topic=${SAMPLE_TOPIC.id}`));
  await expect(page.locator("#clear-filters")).toBeVisible();
  const chip = page.getByRole("button", { name: /^Topic/ });
  await expect(chip).toContainText(SAMPLE_TOPIC.name);
  await expect(page.getByRole("button", { name: "Remove Topic filter" })).toBeVisible();
  const filtered = await resultCount(page);
  expect(filtered).toBeGreaterThan(0);

  await chip.click();
  await expect(chip).toHaveAttribute("aria-expanded", "true");
  const dialog = page.getByRole("dialog", { name: "Topic" });
  await expect(dialog).toBeVisible();
  await expect(dialog.getByRole("checkbox", { name: new RegExp(SAMPLE_TOPIC.name) })).toBeChecked();
  await page.keyboard.press("Escape");
  await expect(dialog).toBeHidden();
  await expect(chip).toBeFocused();

  await page.locator("#clear-filters").click();
  await expect.poll(() => resultCount(page)).toBeGreaterThan(filtered);
  await expect(page).not.toHaveURL(/topic=/);
  await expect(page.getByRole("button", { name: "Remove Topic filter" })).toBeHidden();
});

test("the rank popover lists the ranks of the chosen table", async ({ page }) => {
  await openSite(page);
  const before = await resultCount(page);
  const chip = page.getByRole("button", { name: /^Rank/ });
  await expect(chip).toHaveText("Rank");
  await chip.click();
  const dialog = page.getByRole("dialog", { name: "Rank" });
  await expect(dialog).toBeVisible();
  await expect(dialog.getByRole("combobox", { name: "Ranking table" })).toBeVisible();
  for (const rank of ["A\\*", "A", "B", "C"]) {
    await expect(dialog.getByRole("button", { name: new RegExp(`^${rank},`) })).toBeVisible();
  }
  const top = dialog.getByRole("button", { name: /^A\*,/ });
  await top.click();
  await expect(top).toHaveAttribute("aria-pressed", "true");
  await expect(page).toHaveURL(/rank=/);
  await expect(chip).toContainText("Rank: A*");
  await expect.poll(() => resultCount(page)).toBeLessThan(before);

  await dialog.getByRole("button", { name: "Done" }).click();
  await expect(dialog).toBeHidden();
  await page.getByRole("button", { name: "Remove Rank filter" }).click();
  await expect.poll(() => resultCount(page)).toBe(before);
  await expect(page).not.toHaveURL(/rank=/);
});

test("Export results downloads an .ics file", async ({ page }) => {
  await openSite(page);
  const button = page.getByRole("button", { name: "Export results as .ics" });
  await expect(button).toBeEnabled();
  const [download] = await Promise.all([page.waitForEvent("download"), button.click()]);
  expect(download.suggestedFilename()).toMatch(/\.ics$/);
  const file = await download.path();
  const text = readFileSync(file, "utf8");
  expect(text).toContain("BEGIN:VCALENDAR");
  expect(text).toContain("BEGIN:VEVENT");
});

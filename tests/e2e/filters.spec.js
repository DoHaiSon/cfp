/**
 * Search, the filter panel, the chips of active filters and filters kept in
 * the URL.
 */
import { expect, test } from "@playwright/test";
import { SAMPLE_MONTH, SAMPLE_TOPIC, filterButton, openSite } from "./helpers.js";

/**
 * Events of one edition in the month calendar of wide screens.
 *
 * Parameters
 * ----------
 * page
 *     Playwright page.
 * id
 *     Edition id.
 *
 * Returns
 * -------
 * A locator of the events of that edition, shown or folded under a more
 * link.
 */
function eventsOf(page, id) {
  return page.locator(`#calendar [data-edition="${id}"]`);
}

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
  // The list of known conferences loads when the field gets focus, and its
  // arrival draws the panel again, which drops the row chosen with the
  // arrow keys. Wait for it before using the keys.
  await expect(page.locator("#search-panel .sr-loading")).toHaveCount(0);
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

test("an empty field shows the next deadlines", async ({ page }) => {
  test.skip(Date.now() > Date.parse("2027-10-01"), "the sample dates are past");
  await openSite(page, `date=${SAMPLE_MONTH}`);
  const search = searchField(page);
  await search.focus();
  const group = page.locator("#search-panel").getByRole("group", { name: "Next deadlines" });
  await expect(group).toBeVisible();
  await expect(group.getByRole("option").first()).toBeVisible();
  await search.press("Escape");
  await expect(page.locator("#search-panel")).toBeHidden();
});

test("Enter on the text filters the calendar, and the chip removes it", async ({ page }) => {
  // December 2026 holds ICASSP and other conferences.
  await openSite(page, "date=2026-12-01");
  await expect(eventsOf(page, "globecom-2027").first()).toBeAttached();
  const search = searchField(page);
  await search.fill("ICASSP");
  await search.press("Enter");
  await expect(page).toHaveURL(/#.*q=ICASSP/);
  await expect(eventsOf(page, "globecom-2027")).toHaveCount(0);
  await expect(eventsOf(page, "icassp-2027").first()).toBeAttached();
  await expect(page.locator("#search-panel")).toBeHidden();
  const remove = page.getByRole("button", { name: "Remove search for ICASSP" });
  await expect(remove).toBeVisible();
  await expect(page.locator("#clear-filters")).toBeVisible();

  await remove.click();
  await expect(eventsOf(page, "globecom-2027").first()).toBeAttached();
  await expect(page).not.toHaveURL(/q=/);
  await expect(remove).toBeHidden();
  await expect(search).toHaveValue("");
});

test("a query in the URL fills the field and filters the calendar", async ({ page }) => {
  await openSite(page, "q=ICASSP&date=2026-12-01");
  await expect(searchField(page)).toHaveValue("ICASSP");
  await expect(page.getByRole("button", { name: "Remove search for ICASSP" })).toBeVisible();
  await expect(eventsOf(page, "icassp-2027").first()).toBeAttached();
  await expect(eventsOf(page, "globecom-2027")).toHaveCount(0);
});

test("a topic in the URL restores that filter", async ({ page }) => {
  // A fresh load with the filter in the address, not a hash change.
  await openSite(page, `topic=${SAMPLE_TOPIC.id}`);
  await expect(page).toHaveURL(new RegExp(`#.*topic=${SAMPLE_TOPIC.id}`));
  await expect(page.locator("#clear-filters")).toBeVisible();
  const chips = page.getByRole("group", { name: "Active filters" });
  const chip = chips.getByRole("button", { name: /^Topic/ });
  await expect(chip).toContainText(SAMPLE_TOPIC.name);
  await expect(page.getByRole("button", { name: "Remove Topic filter" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Filters, 1 on" })).toBeVisible();

  // The chip opens the panel at its filter, and Escape gives the focus back.
  await chip.click();
  const dialog = page.getByRole("dialog", { name: "Filters" });
  await expect(dialog).toBeVisible();
  await expect(dialog.getByRole("checkbox", { name: new RegExp(SAMPLE_TOPIC.name) })).toBeChecked();
  await page.keyboard.press("Escape");
  await expect(dialog).toBeHidden();
  await expect(chip).toBeFocused();

  await page.locator("#clear-filters").click();
  await expect(page).not.toHaveURL(/topic=/);
  await expect(page.getByRole("button", { name: "Remove Topic filter" })).toBeHidden();
  await expect(page.locator("#active-filters")).toBeHidden();
  await expect(filterButton(page)).toHaveAccessibleName("Filters");
});

test("the filter panel has only rank, topic, country and the open switch", async ({ page }) => {
  await openSite(page, `date=${SAMPLE_MONTH}`);
  const button = filterButton(page);
  await expect(button).toHaveAccessibleName("Filters");
  await button.click();
  await expect(button).toHaveAttribute("aria-expanded", "true");
  const dialog = page.getByRole("dialog", { name: "Filters" });
  await expect(dialog).toBeVisible();
  await expect(dialog.getByRole("switch", { name: "Still accepting papers" })).toBeVisible();
  await expect(dialog.getByRole("combobox", { name: "Ranking table" })).toBeVisible();
  await expect(dialog.getByRole("group", { name: "Topic" })).toBeAttached();
  await expect(dialog.getByRole("group", { name: "Country" })).toBeAttached();
  await expect(dialog.getByText(/Continent|Event kind/)).toHaveCount(0);
  await page.keyboard.press("Escape");
  await expect(dialog).toBeHidden();
  await expect(button).toBeFocused();
});

test("the rank buttons list the ranks of the chosen table and filter the calendar", async ({ page }) => {
  await openSite(page, `date=${SAMPLE_MONTH}`);
  await expect(eventsOf(page, "globecom-2027").first()).toBeAttached();
  await filterButton(page).click();
  const dialog = page.getByRole("dialog", { name: "Filters" });
  await expect(dialog).toBeVisible();
  for (const rank of ["A\\*", "A", "B", "C"]) {
    await expect(dialog.getByRole("button", { name: new RegExp(`^${rank},`) })).toBeVisible();
  }
  const top = dialog.getByRole("button", { name: /^A\*,/ });
  await top.click();
  await expect(top).toHaveAttribute("aria-pressed", "true");
  await expect(page).toHaveURL(/rank=/);
  // GLOBECOM is rank B, CCS is A*.
  await expect(eventsOf(page, "globecom-2027")).toHaveCount(0);
  await expect(eventsOf(page, "ccs-2027").first()).toBeAttached();

  await dialog.getByRole("button", { name: "Done" }).click();
  await expect(dialog).toBeHidden();
  await expect(page.getByRole("group", { name: "Active filters" })).toContainText("Rank: A*");
  await page.getByRole("button", { name: "Remove Rank filter" }).click();
  await expect(eventsOf(page, "globecom-2027").first()).toBeAttached();
  await expect(page).not.toHaveURL(/rank=/);
});

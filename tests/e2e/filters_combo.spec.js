/**
 * The topic and country boxes of the filter panel on a desktop screen: a
 * click or the focus shows every choice at once, with no typing, and the
 * keyboard moves through the list as a combo box should.
 */
import { expect, test } from "@playwright/test";
import { SAMPLE_MONTH, SAMPLE_TOPIC, filterButton, openSite } from "./helpers.js";

/**
 * Open the filter panel.
 *
 * Parameters
 * ----------
 * page
 *     Playwright page.
 *
 * Returns
 * -------
 * A locator of the panel.
 */
async function openFilters(page) {
  await openSite(page, `date=${SAMPLE_MONTH}`);
  await filterButton(page).click();
  const dialog = page.getByRole("dialog", { name: "Filters" });
  await expect(dialog).toBeVisible();
  return dialog;
}

for (const theme of ["light", "dark"]) {
  for (const name of ["topic", "country"]) {
    test(`a click on ${name} lists every choice with no typing, ${theme}`, async ({ page }, testInfo) => {
      await page.emulateMedia({ colorScheme: theme });
      const dialog = await openFilters(page);
      const field = dialog.getByRole("combobox", { name: `Type to search ${name}` });
      await field.click();
      await expect(field).toHaveValue("");
      const list = dialog.getByRole("listbox", { name: name === "topic" ? "Topic" : "Country" });
      await expect(list).toBeVisible();
      const rows = list.getByRole("option");
      await expect(rows.first()).toHaveText("All");
      // Every value with a count follows All.
      expect(await rows.count()).toBeGreaterThan(2);
      await expect(rows.nth(1).locator(".count")).toHaveText(/^\d+$/);
      // The list starts right under the field and is on screen.
      const box = await field.locator("xpath=ancestor::div[contains(@class, \"combo-box\")][1]").boundingBox();
      const shown = await list.boundingBox();
      expect(shown.y).toBeGreaterThanOrEqual(box.y + box.height);
      expect(shown.y - (box.y + box.height)).toBeLessThan(16);
      expect(shown.y + shown.height).toBeLessThanOrEqual(800);
      await testInfo.attach(`combo-${name}-${theme}`, { body: await page.screenshot(), contentType: "image/png" });
    });
  }
}

test("Tab into the topic box opens the list, Escape closes it and then the panel", async ({ page }) => {
  const dialog = await openFilters(page);
  const field = dialog.getByRole("combobox", { name: "Type to search topic" });
  const list = dialog.getByRole("listbox", { name: "Topic" });
  await field.focus();
  await expect(list).toBeVisible();
  await expect(field).toHaveAttribute("aria-expanded", "true");
  await page.keyboard.press("Escape");
  await expect(list).toBeHidden();
  await expect(field).toHaveAttribute("aria-expanded", "false");
  await expect(dialog).toBeVisible();
  // The arrow key opens it again, on the first row.
  await page.keyboard.press("ArrowDown");
  await expect(list).toBeVisible();
  const first = list.getByRole("option").first();
  await expect(field).toHaveAttribute("aria-activedescendant", (await first.getAttribute("id")) || "");
  await page.keyboard.press("Escape");
  await page.keyboard.press("Escape");
  await expect(dialog).toBeHidden();
});

test("arrow keys and Enter pick a row, and All clears the filter", async ({ page }) => {
  const dialog = await openFilters(page);
  const field = dialog.getByRole("combobox", { name: "Type to search topic" });
  const list = dialog.getByRole("listbox", { name: "Topic" });
  await field.click();
  await expect(list).toBeVisible();
  const rows = list.getByRole("option");
  // Down twice: All, then the first topic.
  await page.keyboard.press("ArrowDown");
  await page.keyboard.press("ArrowDown");
  const second = rows.nth(1);
  const label = (await second.locator(".combo-text").textContent()).trim();
  await expect(field).toHaveAttribute("aria-activedescendant", (await second.getAttribute("id")) || "");
  await page.keyboard.press("Enter");
  await expect(page).toHaveURL(/topic=/);
  await expect(dialog.getByRole("button", { name: `Remove ${label}` })).toBeVisible();
  await expect(list).toBeHidden();
  // A click opens the list again, the pick ticked and All not.
  await field.click();
  await expect(rows.nth(1)).toHaveAttribute("aria-selected", "true");
  await expect(list.getByRole("option", { name: "All", exact: true })).toHaveAttribute("aria-selected", "false");
  await list.getByRole("option", { name: "All", exact: true }).click();
  await expect(page).not.toHaveURL(/topic=/);
  await expect(field).toHaveAttribute("placeholder", "All");
});

test("a click outside the box closes its list", async ({ page }) => {
  const dialog = await openFilters(page);
  const field = dialog.getByRole("combobox", { name: "Type to search country" });
  const list = dialog.getByRole("listbox", { name: "Country" });
  await field.click();
  await expect(list).toBeVisible();
  await dialog.locator(".pop-title").click();
  await expect(list).toBeHidden();
  await expect(dialog).toBeVisible();
});

test("text left in the box does not narrow the list the next time it opens", async ({ page }) => {
  const dialog = await openFilters(page);
  const field = dialog.getByRole("combobox", { name: "Type to search topic" });
  const list = dialog.getByRole("listbox", { name: "Topic" });
  await field.click();
  const every = await list.getByRole("option").count();
  await field.fill("signal");
  await expect(list.getByRole("option", { name: new RegExp(SAMPLE_TOPIC.name) })).toBeVisible();
  await dialog.getByRole("button", { name: "Done" }).focus();
  await expect(list).toBeHidden();
  await field.click();
  await expect(field).toHaveValue("");
  await expect(list.getByRole("option")).toHaveCount(every);
});

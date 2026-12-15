/**
 * Search, filters kept in the URL, and the calendar export of the results.
 */
import { readFileSync } from "node:fs";
import { expect, test } from "@playwright/test";
import { SAMPLE_TOPIC, openSite, resultCount } from "./helpers.js";

test("typing in the search box changes the count and the URL", async ({ page }) => {
  await openSite(page);
  const before = await resultCount(page);
  expect(before).toBeGreaterThan(1);
  const search = page.getByRole("searchbox", { name: "Name or acronym" });
  await expect(search).toBeVisible();
  await search.fill("ICASSP");
  await expect.poll(() => resultCount(page)).toBeLessThan(before);
  expect(await resultCount(page)).toBeGreaterThan(0);
  await expect(page).toHaveURL(/#.*q=ICASSP/);
  await expect(page.locator("#filter-count")).toHaveText("1");

  await search.fill("");
  await expect.poll(() => resultCount(page)).toBe(before);
  await expect(page).not.toHaveURL(/q=/);
});

test("a topic in the URL restores that filter", async ({ page }) => {
  // A fresh load with the filter in the address, not a hash change.
  await openSite(page, `topic=${SAMPLE_TOPIC.id}`);
  await expect(page).toHaveURL(new RegExp(`#.*topic=${SAMPLE_TOPIC.id}`));
  // The badge sits on the filter button, which shows only on narrow screens,
  // so check that the badge is switched on rather than that it is visible.
  await expect(page.locator("#filter-count")).not.toHaveAttribute("hidden", "");
  await expect(page.locator("#filter-count")).toHaveText("1");
  await expect(page.locator("#clear-filters")).toBeVisible();
  const labelFor = await page.locator("#filters label.filter-label", { hasText: /^Topic$/ }).getAttribute("for");
  const topicButton = page.locator(`[id="${labelFor}"]`);
  await expect(topicButton).toContainText(SAMPLE_TOPIC.name);
  const filtered = await resultCount(page);
  expect(filtered).toBeGreaterThan(0);

  await topicButton.click();
  await expect(page.getByRole("checkbox", { name: new RegExp(SAMPLE_TOPIC.name) })).toBeChecked();
  await page.keyboard.press("Escape");

  await page.locator("#clear-filters").click();
  await expect.poll(() => resultCount(page)).toBeGreaterThan(filtered);
  await expect(page).not.toHaveURL(/topic=/);
  await expect(page.locator("#filter-count")).toHaveAttribute("hidden", "");
});

test("Export results downloads an .ics file", async ({ page }) => {
  await openSite(page);
  const button = page.locator("#export-ics");
  await expect(button).toBeEnabled();
  const [download] = await Promise.all([page.waitForEvent("download"), button.click()]);
  expect(download.suggestedFilename()).toMatch(/\.ics$/);
  const file = await download.path();
  const text = readFileSync(file, "utf8");
  expect(text).toContain("BEGIN:VCALENDAR");
  expect(text).toContain("BEGIN:VEVENT");
});

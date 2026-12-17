/**
 * The topic and country boxes of the filter sheet on an iPhone screen in
 * WebKit, in light and dark: a tap lists every choice with no typing, the
 * list sits right under the field, and a tap on a row picks it.
 */
import { expect, test } from "@playwright/test";
import { SAMPLE_MONTH, filterButton, openSite } from "./helpers.js";

for (const theme of ["light", "dark"]) {
  for (const name of ["topic", "country"]) {
    test(`a tap on ${name} lists every choice on screen, ${theme}`, async ({ page }, testInfo) => {
      await page.emulateMedia({ colorScheme: theme });
      await openSite(page, `date=${SAMPLE_MONTH}`);
      await filterButton(page).click();
      const dialog = page.getByRole("dialog", { name: "Filters" });
      await expect(dialog).toBeVisible();
      await dialog.evaluate((element) => Promise.all(element.getAnimations().map((animation) => animation.finished)));
      const field = dialog.getByRole("combobox", { name: `Type to search ${name}` });
      await field.tap();
      const list = dialog.getByRole("listbox", { name: name === "topic" ? "Topic" : "Country" });
      await expect(list).toBeVisible();
      const rows = list.getByRole("option");
      await expect(rows.first()).toHaveText("All");
      expect(await rows.count()).toBeGreaterThan(2);
      // The field and the list both show inside the sheet, on screen.
      const box = await field.locator("xpath=ancestor::div[contains(@class, \"combo-box\")][1]").boundingBox();
      const shown = await list.boundingBox();
      const sheet = await dialog.boundingBox();
      const foot = await dialog.locator(".pop-foot").boundingBox();
      expect(box.y).toBeGreaterThanOrEqual(sheet.y);
      expect(shown.y).toBeGreaterThanOrEqual(box.y + box.height);
      expect(shown.y + shown.height).toBeLessThanOrEqual(foot.y + 1);
      expect(shown.height).toBeGreaterThanOrEqual(100);
      await testInfo.attach(`combo-iphone-${name}-${theme}`, { body: await page.screenshot(), contentType: "image/png" });

      // A tap on a row picks it and closes the list.
      const second = rows.nth(1);
      const label = (await second.locator(".combo-text").textContent()).trim();
      await second.tap();
      await expect(list).toBeHidden();
      await expect(dialog.getByRole("button", { name: `Remove ${label}` })).toBeVisible();
    });
  }
}

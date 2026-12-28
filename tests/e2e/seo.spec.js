import { expect, test } from "@playwright/test";
import { openSite } from "./helpers.js";

test("the page is titled Calls For Papers Tracker and carries the share card tags", async ({ page }) => {
  await openSite(page);
  await expect(page).toHaveTitle("Calls For Papers Tracker");
  const content = (selector) => page.locator(selector).getAttribute("content");
  expect(await content('meta[property="og:title"]')).toBe("Calls For Papers Tracker");
  expect(await content('meta[property="og:url"]')).toBe("https://dohaison.github.io/cfp/");
  expect(await content('meta[property="og:image"]')).toMatch(/^https:\/\/dohaison\.github\.io\/cfp\/og\/cfp\.png\?v=/);
  expect(await content('meta[name="twitter:card"]')).toBe("summary_large_image");
  await expect(page.locator('link[rel="canonical"]')).toHaveAttribute("href", "https://dohaison.github.io/cfp/");
  const data = JSON.parse(await page.locator('script[type="application/ld+json"]').textContent());
  expect(data.name).toBe("Calls For Papers Tracker");
});

test("the share picture, robots.txt, sitemap.xml and llms.txt are served", async ({ request }) => {
  const image = await request.get("og/cfp.png");
  expect(image.ok()).toBe(true);
  expect(image.headers()["content-type"]).toContain("image/png");
  expect((await (await request.get("robots.txt")).text())).toContain("Sitemap: https://dohaison.github.io/cfp/sitemap.xml");
  expect((await (await request.get("sitemap.xml")).text())).toContain("<loc>https://dohaison.github.io/cfp/</loc>");
  const llms = await request.get("llms.txt");
  expect(llms.ok()).toBe(true);
  const llmsText = await llms.text();
  expect(llmsText).toContain("# Calls For Papers Tracker");
  expect(llmsText).toContain("https://dohaison.github.io/cfp/data/index.json");
  expect(llmsText).toContain("https://dohaison.github.io/cfp/sitemap.xml");
});

test("no Google tag loads outside the live site, and a blocked tag changes nothing", async ({ page }) => {
  const tagRequests = [];
  await page.route("**/googletagmanager.com/**", (route) => {
    tagRequests.push(route.request().url());
    return route.abort();
  });
  await openSite(page);
  await expect(page.locator("#calendar .fc-daygrid-day").first()).toBeVisible();
  await page.waitForTimeout(2000);
  expect(tagRequests).toHaveLength(0);
  expect(await page.evaluate(() => typeof window.gtag)).toBe("undefined");
});

/**
 * End to end tests of the built site, run in Chromium against
 * ``vite preview``.
 *
 * The tests expect a build made from the sample data in web/fixtures, so the
 * dates and names they look for are known. On CI the workflow makes that
 * build before it runs the tests. Elsewhere the web server command makes it
 * first, so ``npx playwright test`` works on its own.
 */
import { defineConfig, devices } from "@playwright/test";

const PORT = 4173;
const PREVIEW = `npx vite preview --port ${PORT} --strictPort`;
const SAMPLE_BUILD = "node scripts/prepare_data.js --fixtures && npx vite build";

export default defineConfig({
  testDir: "tests/e2e",
  fullyParallel: true,
  forbidOnly: Boolean(process.env.CI),
  retries: process.env.CI && !process.env.PERF ? 1 : 0,
  reporter: process.env.CI ? [["list"], ["html", { open: "never" }]] : [["list"]],
  use: {
    baseURL: `http://localhost:${PORT}/`,
    locale: "en-US",
    timezoneId: "UTC",
    viewport: { width: 1280, height: 800 },
    trace: "retain-on-failure",
  },
  // With PERF=1 only the frame times of the transitions run, in Chromium
  // and WebKit, on whatever build dist holds (the real data on CI).
  projects: process.env.PERF
    ? [
      // No trace: its snapshots of the page would be measured too.
      { name: "chromium-phone", testMatch: /transitions_perf/, use: { browserName: "chromium", trace: "off" } },
      { name: "webkit-phone", testMatch: /transitions_perf/, use: { browserName: "webkit", trace: "off" } },
    ]
    : [
      { name: "chromium", testIgnore: /transitions_perf|_iphone/, use: { ...devices["Desktop Chrome"], viewport: { width: 1280, height: 800 } } },
      // The layouts that broke on an iPhone, in Safari's engine.
      { name: "webkit-iphone", testMatch: /_iphone\.spec/, use: { ...devices["iPhone 15"], viewport: { width: 393, height: 852 } } },
    ],
  webServer: {
    command: process.env.CI ? PREVIEW : `${SAMPLE_BUILD} && ${PREVIEW}`,
    url: `http://localhost:${PORT}/`,
    reuseExistingServer: !process.env.CI,
    timeout: 120000,
  },
});

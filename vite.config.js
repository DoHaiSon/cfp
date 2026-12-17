import { defineConfig } from "vite";
import { seo } from "./tools/og/plugin.js";

// The site lives in web/. Data files are copied to web/public/data by
// scripts/prepare_data.js before dev and build, so the built site serves them
// as static files next to the page.
export default defineConfig({
  root: "web",
  base: "./",
  publicDir: "public",
  // Share cards, structured data, robots.txt and sitemap.xml, see tools/og.
  plugins: [seo()],
  build: {
    outDir: "../dist",
    emptyOutDir: true,
    target: "es2020",
  },
  test: {
    root: ".",
    include: ["tests/unit/**/*.test.js"],
    environment: "node",
  },
});

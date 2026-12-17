/**
 * Node module hook that lets the build scripts import the site's modules,
 * which import JSON files without an import attribute as Vite allows.
 *
 * Register it with ``module.register("./lib/json_hook.js", import.meta.url)``
 * before importing such a module.
 */
import { readFile } from "node:fs/promises";

/**
 * Load a ``.json`` file as a module whose default export is its content.
 *
 * Parameters
 * ----------
 * url
 *     Address of the module.
 * context
 *     Node's load context.
 * nextLoad
 *     The next hook in the chain.
 *
 * Returns
 * -------
 * The module source and format.
 */
export async function load(url, context, nextLoad) {
  if (url.startsWith("file:") && url.endsWith(".json")) {
    const text = await readFile(new URL(url), "utf8");
    return { format: "module", source: `export default ${text};`, shortCircuit: true };
  }
  return nextLoad(url, context);
}

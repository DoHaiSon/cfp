/**
 * Group the ranks of a conference by ranking family (CORE, ERA, Qualis,
 * MSAR...), so the details show one block per family in place of one tile
 * per year.
 */

/**
 * Family of a ranking table.
 *
 * Parameters
 * ----------
 * source
 *     Table entry of ``rankings.json`` with ``id`` and maybe ``family``.
 *
 * Returns
 * -------
 * The ``family`` field, or the table id without its year.
 */
export function familyOf(source) {
  if (source && source.family) return String(source.family);
  return String((source && source.id) || "").replace(/[\s_-]*\d{4}$/, "") || String((source && source.id) || "");
}

/**
 * Year of a ranking table.
 *
 * Parameters
 * ----------
 * source
 *     Table entry with ``year`` or a year at the end of its id.
 *
 * Returns
 * -------
 * The year, or null.
 */
export function yearOf(source) {
  if (source && Number.isFinite(Number(source.year)) && source.year) return Number(source.year);
  const found = /(\d{4})$/.exec(String((source && source.id) || ""));
  return found ? Number(found[1]) : null;
}

/**
 * Join runs of the same rank in consecutive listed years.
 *
 * Parameters
 * ----------
 * entries
 *     ``{ rank, year, fuzzy }`` in the order to show, newest first.
 *
 * Returns
 * -------
 * A list of ``{ rank, from, to, fuzzy }``, where ``from`` is the first
 * year of the run in that order.
 */
export function rankRuns(entries) {
  const runs = [];
  for (const entry of entries) {
    const last = runs[runs.length - 1];
    if (last && last.rank === entry.rank) {
      last.to = entry.year;
      last.fuzzy = last.fuzzy || entry.fuzzy;
    } else {
      runs.push({ rank: entry.rank, from: entry.year, to: entry.year, fuzzy: Boolean(entry.fuzzy) });
    }
  }
  return runs;
}

/**
 * Text of runs, newest first, like "A* 2023–2013, A 2008".
 *
 * Parameters
 * ----------
 * runs
 *     Output of ``rankRuns``.
 *
 * Returns
 * -------
 * The text.
 */
export function runsText(runs) {
  return runs
    .map((run) => {
      const years = run.from === run.to || run.from === null ? String(run.from ?? "") : `${run.from}–${run.to}`;
      return `${run.rank}${run.fuzzy ? " ≈" : ""}${years ? ` ${years}` : ""}`;
    })
    .join(", ");
}

/**
 * Group listed ranks by family.
 *
 * Parameters
 * ----------
 * listed
 *     ``{ source, rank, match }`` entries that have a rank, in table order.
 *
 * Returns
 * -------
 * One group per family, in the order the families first appear:
 * ``{ family, latest: { source, rank, match, year }, runs }`` where
 * ``runs`` covers the other years, newest first.
 */
export function groupRanks(listed) {
  const groups = new Map();
  for (const entry of listed) {
    if (!entry || !entry.rank) continue;
    const family = familyOf(entry.source);
    if (!groups.has(family)) groups.set(family, []);
    groups.get(family).push({ ...entry, year: yearOf(entry.source) });
  }
  return [...groups.entries()].map(([family, entries]) => {
    const sorted = entries.slice().sort((a, b) => (b.year || 0) - (a.year || 0));
    const latest = sorted[0];
    const rest = sorted.slice(1).map((entry) => ({ rank: entry.rank, year: entry.year, fuzzy: entry.match === "fuzzy_title" }));
    return { family, latest, runs: rankRuns(rest) };
  });
}

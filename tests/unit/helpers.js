/**
 * Small builders for test editions.
 */

/**
 * An edition summary with sensible defaults.
 *
 * Parameters
 * ----------
 * fields
 *     Fields to set or replace.
 *
 * Returns
 * -------
 * The edition.
 */
export function edition(fields = {}) {
  return {
    id: "test-2027",
    series_id: "test",
    acronym: "TEST",
    year: 2027,
    name: "International Conference on Testing",
    kind: "conference",
    city: "Hanoi",
    country: { value: "VN", status: "resolved", method: "text_country" },
    start: "2027-06-01",
    end: "2027-06-03",
    homepage: "https://test2027.example.org/",
    publisher: "IEEE",
    topics: { value: ["signal-processing"], status: "resolved", method: "keyword_rule" },
    flags: [],
    parent_id: null,
    rank_latest: { source: "ICORE2026", rank: "A", match: "exact_acronym" },
    milestones: [
      { type: "submission", at: "2027-02-01T23:59:00-12:00", status: "confirmed", track: "main", extended_count: 0 },
      { type: "notification", at: "2027-03-15T23:59:00-12:00", status: "confirmed", track: "main", extended_count: 0 },
    ],
    ...fields,
  };
}

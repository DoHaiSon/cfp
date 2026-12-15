# Progress

## Phase 0: data normalization (in progress)

Done:
- Raw record format `cfp.raw/1` with schema and doc (`docs/DATA_MODEL.md`).
- EDAS RSS adapter and the daily `Fetch EDAS` workflow, which keeps the feed
  file and its raw records in `data/raw/edas/`.
- Normalization (`python -m pipeline.normalize`): merging inside and across
  sources, series and edition ids, country, topics, publisher, kind, parent
  event, ranking join, flags, deadline history and extension counts, review
  queue, quality report, coverage check.
- `Normalize data` workflow: tests, normalization, commit of outputs, the
  "Data review queue" issue, then the site build.
- Tests: `python -m pytest pipeline/tests` (51 tests on sample raw data with
  the real cases of plan 4.9: EDAS ICCA listed twice, EasyChair slug variants,
  "Istambul", "unknown", Vienna, journal, 2037 deadline; outputs checked
  against the JSON Schemas).

Open:
- The EDAS regression test (228 events) runs once the workflow has stored a
  real feed file. The feed changes over time, so the count is recorded per
  snapshot.
- Real ranking tables (ICORE2026, CORE2023 and older) are not in
  `data/raw/rankings/` yet.
- GeoNames `cities15000` is downloaded in CI. Local runs use the seed table in
  `data/taxonomy/cities_seed.tsv`.

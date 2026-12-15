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
- Real EDAS feed of 2026-12-15 (233 listings, downloaded by hand) in
  `data/raw/edas/rss/`. After merging it gives 231 editions (the plan counted
  228 on an older feed). The regression test checks this number.
- Tests: `python -m pytest pipeline/tests` (57 tests on sample raw data with
  the real cases of plan 4.9: EDAS ICCA listed twice, EasyChair slug variants,
  "Istambul", "unknown", Vienna, journal, 2037 deadline; outputs checked
  against the JSON Schemas).

Open:
- EDAS refuses some GitHub runners (403 on every page, other runners get 200
  with the same request), so the daily fetch does not always succeed. To be
  looked at again later.
- Real ranking tables (ICORE2026, CORE2023 and older) are not in
  `data/raw/rankings/` yet.
- GeoNames `cities15000` is downloaded in CI. Local runs use the seed table in
  `data/taxonomy/cities_seed.tsv`.

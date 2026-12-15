# Progress

Live site: https://dohaison.github.io/cfp/

## Phase 0: data normalization (done)

- Raw record format `cfp.raw/1` with schema and doc (`docs/DATA_MODEL.md`).
- EDAS RSS adapter and the `Fetch EDAS` workflow, which keeps the feed file
  and its raw records in `data/raw/edas/`.
- Normalization (`python -m pipeline.normalize`): merging inside and across
  sources, series and edition ids, country, topics, publisher, kind, parent
  event, ranking join, flags, deadline history and extension counts, review
  queue, quality report, coverage check.
- `Normalize data` workflow: tests, normalization, commit of outputs, the
  "Data review queue" issue (#1), then it starts `Build site`.
- Real EDAS feed of 2026-12-15 (233 listings, downloaded by hand) in
  `data/raw/edas/rss/`. It gives 231 editions (the plan counted 228 on an
  older feed). The regression test checks this number.
- Ranking tables: `Fetch rankings` loaded ICORE2026, CORE2023, 2021, 2020,
  2018, 2017, 2014, 2013, 2008 and ERA2010 in full. Fixed historic tables are
  never fetched again, the current ICORE table only when the committed copy is
  more than a year old, and a fetch that misses rows fails.
- Rank matching uses a whole-title score when the acronym differs, so generic
  titles no longer match (all 111 fuzzy ranks of the first run were wrong).
- Review queue answered with evidence in `data/overrides/`: country unknown
  38 to 15, ambiguous 24 to 1, topics unknown 94 to 47, unsure ranks 7 to 0.
- Tests: `python -m pytest pipeline/tests` (72 tests).

Open:
- EDAS refuses requests from GitHub's runners (403 on every EDAS page, other
  sites answer 200 from the same runner). The daily fetch is parked. The feed
  can be fetched from a self-hosted runner or added by hand.
- Qualis2012 and MSAR2014 have no data source yet.
- Remaining review items: journals without a venue, test listings, icmic-2027
  (Sydney or Taipei), icaib-2027, and topics that the taxonomy does not cover.

## Phases 1 to 4: website (done, phase 5 skipped)

- Vite, plain JS modules, FullCalendar (MIT packages), plain CSS. Liquid Glass
  look with light, dark and system themes (`cfp.theme`). English only, all
  text in `web/locales/en.json`.
- Month, week, list and table views. List view on screens under 640 px.
  Milestones as all-day events on the viewer's day, the conference as a span,
  colors by type, workshop tag, extension badge, dashed border when unsure.
- Detail panel (bottom sheet on phones): facts, deadlines per track in the
  original zone and local time with a countdown under 14 days, ranks from
  every table, change history, proceedings and sources.
- Filters as pure functions in `web/src/filters.js`, state in the URL
  fragment, 5000 editions filtered in well under 100 ms.
- Add to calendar: Google, Outlook and Outlook for work links, `.ics`
  download of ticked dates, export of the current results, and one
  subscribable `ics/<series_id>.ics` per series built at build time.
- Accessibility: keyboard use for every control, focus kept and returned by
  the detail panel and the filter drawer, names on all controls, WCAG AA
  contrast tested for both themes.
- Tests: `npx vitest run` (60 unit tests, including an ical.js parse and the
  contrast check) and `npx playwright test` (13 end to end tests in Chromium,
  run in CI on the sample data).
- `Build site` workflow: schema check, unit tests, end to end tests, build and
  deploy to GitHub Pages.

Open:
- Outlook links need a manual test with real Outlook.com and work accounts.
- Lighthouse scores not measured yet.
- New sources (WikiCFP, EasyChair, OpenReview) are being added in a separate
  task.

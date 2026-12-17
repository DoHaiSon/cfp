<p align="center">
  <img src="web/public/favicon.svg" width="80" height="80" alt="CFP Tracker logo">
</p>

<h1 align="center">CFP Tracker</h1>

<p align="center">
  Calls for papers of conferences and workshops on one calendar.<br>
  <a href="https://dohaison.github.io/cfp/"><b>Open CFP Tracker</b></a> ·
  <a href="docs/ABOUT.md">About</a> ·
  <a href="docs/RESEARCH.md">Research purpose</a> ·
  <a href="docs/DATA_MODEL.md">Data model</a> ·
  <a href="DISCLAIMER.md">Disclaimer</a>
</p>

<p align="center">
  <a href="https://github.com/DoHaiSon/cfp/actions/workflows/build-site.yml"><img alt="Build and deploy" src="https://img.shields.io/github/actions/workflow/status/DoHaiSon/cfp/build-site.yml?branch=master&style=flat-square&label=deploy"></a>
  <a href="https://github.com/DoHaiSon/cfp/actions/workflows/weekly-sync.yml"><img alt="Weekly data" src="https://img.shields.io/github/actions/workflow/status/DoHaiSon/cfp/weekly-sync.yml?branch=master&style=flat-square&label=weekly%20data"></a>
  <a href="https://dohaison.github.io/cfp/"><img alt="Live" src="https://img.shields.io/badge/site-live-0060df?style=flat-square"></a>
  <a href="LICENSE"><img alt="License: GPL v3" src="https://img.shields.io/badge/license-GPLv3-blue?style=flat-square"></a>
</p>

<p align="center">
  <img src="https://dohaison.github.io/cfp/og/cfp.png" alt="CFP Tracker: calls for papers on one calendar" width="600">
</p>

## Features

- 📅 **One calendar:** abstract, submission, notification and camera-ready deadlines and the conference dates, in a month and a year view. Today brings you back to the current month.
- ⏳ **Deadline history:** every change to a date is kept, so you see when and how often a deadline was extended.
- 🏆 **Rankings:** CORE / ICORE, ERA, Qualis and MSAR, shown only for the tables that list a conference, with earlier years in one line.
- 🔎 **Search and filters:** find a conference by acronym or name, filter by rank, and by topic and country in lists you can type into, which show every choice as soon as you open them.
- ➕ **Add to calendar:** every date of a conference at once, in Apple Calendar, Google Calendar or Outlook, which then follow later extensions, or as an .ics file.
- 👆 **Swipe or scroll:** swipe on a phone, or scroll with a mouse wheel or trackpad, to move between months and years. On an iPhone the search opens as a full screen sheet.
- 🌗 **Light and dark mode**, phones and computers, no account.

## Use it

1. Open [CFP Tracker](https://dohaison.github.io/cfp/) and find a conference with the search, or browse the month.
2. Tap a conference to see its dates, rankings and sources. Tap a date to show it in the calendar.
3. Add the conference to your calendar, and later extensions follow.

## Data

The data is rebuilt every Monday at 00:10 UTC by GitHub Actions, with no one at the keyboard. [Weekly sync](.github/workflows/weekly-sync.yml) fetches every source at the same time, so one slow or failing source does not hold up the others:

| Source | What it gives |
|---|---|
| Public deadline lists | ccfddl, AI Deadlines and the IEEE Conference Calendar |
| Conference Partner | Upcoming deadlines from myhuiban.com |
| OpenReview | OpenReview venues |
| WikiCFP | WikiCFP calls |
| Official pages | Dates from the conference websites, and the next edition of every series seen before |

Then [Normalize data](.github/workflows/normalize.yml) merges the records of each event across sources, keeps every date change, joins the rankings, runs the audit and updates `data/state/series.json`, the list of every conference and workshop series ever seen. The next sync looks for the new edition of each series on that list, so a conference found once is not lost in later years. [Build site](.github/workflows/build-site.yml) then tests and publishes the site when the data is sound.

The site is never published from empty or broken data. A fetch that reads far fewer events than last time writes nothing, and a normalization that would leave the site empty or much smaller is not committed. The build stops when the data has no edition, falls back to the sample data, or loses more than 30% of its editions, and GitHub Pages keeps the last good site. The Updated date in the footer moves only when the data itself changes.

- **Rankings** come from [Fetch rankings](.github/workflows/fetch-rankings.yml), which runs monthly: past tables are downloaded once, the current ICORE table again only when the kept copy is more than a year old.

Sources, ranking tables and their credits are in [docs/ABOUT.md](docs/ABOUT.md), the notes on each source in [docs/sources/](docs/sources), and the data format in [docs/DATA_MODEL.md](docs/DATA_MODEL.md).

## Develop

```sh
npm ci
npm run dev                      # site at http://localhost:5173
npm test                         # unit tests
npx playwright install chromium
npm run test:e2e                 # browser tests on the sample data
python -m pip install -r pipeline/requirements.txt
python -m pytest pipeline/tests  # pipeline tests
```

`npm run build` writes the site to `dist/`, with the share pictures, `robots.txt` and `sitemap.xml` made by [tools/og](tools/og/plugin.js).

## Project layout

```
pipeline/   Python: fetchers (adapters/), normalization, rankings, audit, tests
data/       raw/ as fetched, public/ as the site reads it, state/ (series list, history), review/, inbox/
scripts/    Node: prepare the data for the site, calendar files, search catalog, schema check
schemas/    JSON schemas of the data
web/        the site: index.html, src/ (JavaScript and styles), locales/, public/
tests/      unit/ (Vitest) and e2e/ (Playwright)
tools/og/   share pictures and SEO tags made at build time
docs/       about, data model, audit, coverage and source notes
```

## Licence and disclaimer

Copyright (C) 2026 [Do Hai Son](https://dohaison.github.io/). Free software under the [GNU GPL v3 or later](LICENSE). The data keeps the terms of its sources. Dates can be wrong or out of date, so check the conference website before you submit: see the [Disclaimer](DISCLAIMER.md).

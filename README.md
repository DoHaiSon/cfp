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
  <a href="https://github.com/DoHaiSon/cfp/actions/workflows/normalize.yml"><img alt="Weekly data" src="https://img.shields.io/github/actions/workflow/status/DoHaiSon/cfp/normalize.yml?branch=master&style=flat-square&label=weekly%20data"></a>
  <a href="https://dohaison.github.io/cfp/"><img alt="Live" src="https://img.shields.io/badge/site-live-0060df?style=flat-square"></a>
  <a href="LICENSE"><img alt="License: GPL v3" src="https://img.shields.io/badge/license-GPLv3-blue?style=flat-square"></a>
</p>

<p align="center">
  <img src="https://dohaison.github.io/cfp/og/cfp.png" alt="CFP Tracker: calls for papers on one calendar" width="600">
</p>

## Features

- 📅 **One calendar:** abstract, submission, notification and camera-ready deadlines and the conference dates, in a month and a year view.
- ⏳ **Deadline history:** every change to a date is kept, so you see when and how often a deadline was extended.
- 🏆 **Rankings:** CORE / ICORE and older tables, shown only where a conference is listed, with earlier years in one line.
- 🔎 **Search and filters:** find a conference by acronym or name, filter by rank, topic and country.
- ➕ **Add to calendar:** Apple Calendar, Google Calendar or Outlook subscribe to a conference series in one click, or download an .ics file.
- 🌗 **Light and dark mode**, phones and computers, no account.

## Use it

1. Open [CFP Tracker](https://dohaison.github.io/cfp/) and find a conference with the search, or browse the month.
2. Tap a conference to see its dates, rankings and sources. Tap a date to show it in the calendar.
3. Add the dates to your calendar, and later extensions follow.

## Data

The data is rebuilt every Monday (UTC) by GitHub Actions, with no one at the keyboard:

| Time (UTC) | Workflow | What it does |
|---|---|---|
| 00:10 | [Fetch deadline lists](.github/workflows/fetch-deadline-lists.yml) | Public deadline lists, including the IEEE Conference Calendar |
| 00:15 | [Fetch Conference Partner](.github/workflows/fetch-conferencepartner.yml) | Upcoming deadlines from Conference Partner (myhuiban.com) |
| 00:20 | [Fetch OpenReview](.github/workflows/fetch-openreview.yml) | OpenReview venues |
| 00:30 | [Fetch WikiCFP](.github/workflows/fetch-wikicfp.yml) | WikiCFP calls |
| 01:40 | [Fetch official pages](.github/workflows/fetch-official.yml) | Dates from the conference websites |
| 02:40 | [Normalize data](.github/workflows/normalize.yml) | Merges the records of each event, keeps every date change, joins the rankings and runs the audit |
| then | [Build site](.github/workflows/build-site.yml) | Tests and publishes the site when the data is sound |

The site is never published from empty or broken data. The build stops when the data has no edition, falls back to the sample data, or loses more than 30% of its editions, and GitHub Pages keeps the last good site.

- **EDAS** answers GitHub's runners with HTTP 403, so its feed is saved from a browser and converted by [Fetch EDAS](.github/workflows/fetch-edas.yml), run by hand. The IEEE conferences on EDAS also come weekly from the IEEE Conference Calendar. See [docs/RESEARCH.md](docs/RESEARCH.md).
- **EasyChair** does not allow automated access, so its pages are saved by hand and converted by [Convert EasyChair pages](.github/workflows/convert-easychair.yml).
- **Rankings** come from [Fetch rankings](.github/workflows/fetch-rankings.yml), which runs monthly: past tables are downloaded once, the current ICORE table again only when the kept copy is more than a year old.

The project's research purpose and the basis for using each source are in [docs/RESEARCH.md](docs/RESEARCH.md). Sources, ranking tables and their credits are in [docs/ABOUT.md](docs/ABOUT.md), the notes on each source in [docs/sources/](docs/sources), and the data format in [docs/DATA_MODEL.md](docs/DATA_MODEL.md).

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
data/       raw/ as fetched, public/ as the site reads it, overrides/, review/
scripts/    Node: prepare the data for the site, calendar files, search catalog, schema check
schemas/    JSON schemas of the data
web/        the site: index.html, src/ (JavaScript and styles), locales/, public/
tests/      unit/ (Vitest) and e2e/ (Playwright)
tools/og/   share pictures and SEO tags made at build time
docs/       about, data model, audit, coverage and source notes
```

## Licence and disclaimer

Copyright (C) 2026 [Do Hai Son](https://dohaison.github.io/). Free software under the [GNU GPL v3 or later](LICENSE). The data keeps the terms of its sources. Dates can be wrong or out of date, so check the conference website before you submit: see the [Disclaimer](DISCLAIMER.md).

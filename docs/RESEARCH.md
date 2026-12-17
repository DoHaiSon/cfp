# Research purpose and data sources

Calls For Papers Tracker is a non-commercial research project by
[Do Hai Son](https://dohaison.github.io/). It collects the
public calls for papers of scientific conferences and workshops so that
researchers can find deadlines, see how often they are extended and compare
conferences by ranking. The site has no accounts, no advertising and no paid
features. Visits are counted with Google Analytics. The code is free software under the
GNU GPL v3, and the data keeps the terms of its sources.

## Principles

- **Public data only.** The project reads what the organisers publish for
  everyone: call-for-papers pages, public feeds and openly licensed lists. It
  never signs in, and never reads submissions, reviews or anything behind an
  account.
- **The sources' own rules come first.** Every download goes through one
  client that follows `robots.txt`, sends an honest User-Agent naming the
  project, waits at least two seconds between requests to one host and runs
  once a week. A site that refuses automated access, or whose terms forbid
  it, is not fetched automatically: no other User-Agent, no proxy or other
  network to get round a block, no mirrors, caches or archives of its pages.
  Its data comes in by hand or with the site's permission.
- **Credit and licences.** Each record keeps the source it came from, and
  [ABOUT.md](ABOUT.md) and [`sources/`](sources) credit every source with
  its licence.
- **No broken pages.** A run that fetches nothing, or loses part of the data,
  keeps the last good copy, and the site is only published from data that
  passes the audit.

## Sources

| Source | What it gives | How it is read |
|---|---|---|
| Conference websites | Official dates of each edition | Weekly, [official.md](sources/official.md) |
| [WikiCFP](http://www.wikicfp.com/) | Calls for papers in all fields | Weekly, [wikicfp.md](sources/wikicfp.md) |
| [OpenReview](https://openreview.net/) | Venues reviewed on OpenReview | Weekly, through its public API, [openreview.md](sources/openreview.md) |
| [ccfddl](https://github.com/ccfddl/ccf-deadlines), [AI Deadlines](https://github.com/huggingface/ai-deadlines) | Computer science and AI deadlines kept by volunteers (MIT) | Weekly, [deadline_lists.md](sources/deadline_lists.md) |
| [IEEE Conference Calendar](https://github.com/klb2/conference-calendar) | Conferences of the IEEE Communications, Signal Processing, Information Theory and Vehicular Technology societies (GPL-3.0) | Weekly, [deadline_lists.md](sources/deadline_lists.md) |
| [Conference Partner](https://www.myhuiban.com/) | Upcoming deadlines in all fields, many of them also listed on EasyChair | Weekly, from the snapshot its maintainer publishes on GitHub and its anonymous API within the daily limit; its terms allow use with attribution, [conferencepartner.md](sources/conferencepartner.md) |
| [EDAS](https://edas.info/) | Conferences that take papers on EDAS, mostly IEEE | When a copy saved by hand is uploaded, see below |
| [EasyChair](https://easychair.org/) | Calls for papers on EasyChair | By hand: its terms do not allow automated access, so its pages are saved from a browser and converted, [easychair.md](sources/easychair.md) |
| CORE / ICORE, ERA, Qualis, MSAR | Conference rankings | Monthly, see [ABOUT.md](ABOUT.md) |
| [GeoNames](https://www.geonames.org/) | Cities and countries (CC BY 4.0) | With the rankings |

## EDAS

EDAS publishes its list of open conferences as an RSS feed,
`https://edas.info/rssConferences.php`. EDAS answers the GitHub Actions
runners hosted on Microsoft Azure with HTTP 403 on every page, its home page
included, while other sites answer the same runners normally (checked with
the EDAS diagnose workflow on 15 December 2026). Its `robots.txt` also turns
automated readers away. So the feed is not fetched automatically:

- A copy of the feed saved from a browser can be uploaded to
  `data/inbox/edas/`. The [Convert EDAS feed](../.github/workflows/convert-edas.yml)
  workflow then keeps it, converts it and updates the site on its own. A
  file that holds no conference changes nothing, and without an upload the
  other sources carry the data.
- The conference websites named in the feed are read weekly like any other
  conference website, which brings in the dates of those editions.
- The IEEE Conference Calendar covers most of the IEEE conferences that use
  EDAS.

The project will fetch the feed automatically, once a week, only if EDAS
allows it, for example by letting the project's GitHub runners through or by
offering an export for research use.

## EasyChair

EasyChair's [Terms of Service](https://easychair.org/terms) (section 3.3)
forbid accessing the service "through any automated means", and sections 2.1
and 2.3 forbid copying or repurposing its data unless EasyChair agrees in a
separate agreement. EasyChair offers no API, feed or export for Smart CFP.
A research purpose does not replace these terms. So:

- nothing in this repository downloads from easychair.org;
- Smart CFP pages that a person opens and saves in a browser can be
  converted (`pipeline/adapters/easychair_html.py`, see
  [sources/easychair.md](sources/easychair.md));
- automated access needs EasyChair's written permission. Section 2.1 of the
  terms invites users who are unsure whether a use is acceptable to contact
  EasyChair. The project owner may ask for a data-access agreement for this
  non-commercial research use; until one exists, the rules above stand.

Many calls published on EasyChair are also announced on the conference's
own website, on WikiCFP or on Conference Partner, which the weekly runs read.

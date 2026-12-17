# Research purpose and data sources

## Purpose

CFP Tracker is a non-commercial research project by
[Do Hai Son](https://dohaison.github.io/). It collects the calls for papers
of scientific conferences and workshops so that researchers can see
deadlines, extensions and rankings in one calendar, and so that the data
itself can be studied: how often and how far deadlines are extended, how
calls are spread across fields, countries and ranks, and how listings of the
same event differ between sources.

The site, the pipeline and the collected data are public. Nothing is sold,
no account is needed and no personal data of authors or reviewers is
collected: only what the calls themselves announce (names, dates, places,
topics, links).

## How data is collected

- Every source is read under its own terms. A research purpose does not
  replace a source's terms: a source that forbids automated access is not
  read automatically, whatever the purpose.
- Downloads follow `robots.txt`, wait between requests, send one honest
  User-Agent that names the project (`CFPTracker/1.0`) and never a browser's,
  and are cached so a page is not fetched again needlessly.
- Every record keeps the address it came from, and the site links it under
  Sources, which is also the attribution the sources ask for.
- Fixes go into the pipeline code, never into the data by hand, so each
  weekly run rebuilds the same result from the sources.

## Sources and the basis for using them

| Source | How it is read | Basis |
|---|---|---|
| WikiCFP | weekly, automated | robots.txt allows it, content under CC BY-SA 3.0 |
| OpenReview | weekly, public API v2 | public API, within its rate limit |
| CCF Deadlines, Hugging Face AI Deadlines | weekly, GitHub tarballs | MIT licence |
| Conference Partner (myhuiban.com) | weekly, published snapshot and anonymous API | its terms allow use, commercial use included, with attribution; see [sources/conferencepartner.md](sources/conferencepartner.md) |
| Conference websites | weekly, automated | the organisers' public pages, robots.txt respected |
| EDAS | feed saved by hand from a browser | EDAS refuses requests from GitHub's runners (HTTP 403) |
| EasyChair Smart CFP | pages saved by hand from a browser | see below |
| Ranking tables (CORE/ICORE, ERA, Qualis, MSAR) | downloaded once per table | public tables, credited in [ABOUT.md](ABOUT.md) |

## EasyChair

EasyChair's [Terms of Service](https://easychair.org/terms) (section 3.3)
forbid accessing the service "through any automated means", and sections 2.1
and 2.3 forbid copying or repurposing its data unless EasyChair agrees in a
separate agreement. EasyChair offers no API, feed or export for Smart CFP.
So:

- nothing in this repository downloads from easychair.org;
- Smart CFP pages that a person opens and saves in a browser can be
  converted (`pipeline/adapters/easychair_html.py`, see
  [sources/easychair.md](sources/easychair.md));
- automated access needs EasyChair's written permission. Section 2.1 of the
  terms invites users who are unsure whether a use is acceptable to contact
  EasyChair. The project owner may ask for a data-access agreement for this
  non-commercial research use; until one exists, the rules above stand.

Many calls that are published on EasyChair are also announced on the
conference's own website, on WikiCFP or on Conference Partner, which the
weekly runs read.

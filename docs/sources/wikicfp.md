# WikiCFP

- Site: http://www.wikicfp.com/cfp/
- Adapter: `pipeline/adapters/wikicfp.py`, settings in `pipeline/adapters/config/wikicfp.yaml`
- Workflow: `.github/workflows/weekly-sync.yml`, Mondays 00:10 UTC with the other sources (`fetch-wikicfp.yml` runs it alone by hand)
- Output: `data/raw/wikicfp/<YYYY-MM-DD>.jsonl` (`cfp.raw/1`)
- Trust: aggregator, `official: false` in `data/taxonomy/sources.yaml`, so its dates are `tentative`

## License and attribution

WikiCFP content is licensed under the
[Creative Commons Attribution-Share Alike 3.0 License](http://creativecommons.org/licenses/by-sa/3.0/)
(footer of every WikiCFP page). Data derived from it is credited to "WikiCFP
contributors": every record keeps `source_url`, the WikiCFP event page it
came from, and `extra.license` says "CC BY-SA 3.0, WikiCFP contributors". The
website shows that link in the sources of each edition. Shared or adapted
WikiCFP data must stay under CC BY-SA 3.0 (or a compatible license).

## Access rules

`robots.txt` allows every path for `*` and asks for `Crawl-delay: 5`. All
requests go through `PoliteClient` (honest User-Agent, robots.txt, 5 seconds
between requests, cache). A refused source (403, 429) is reported in the run
log and the run exits with code 1; it is never retried with other headers.

## What a run fetches

1. Discovery
   - `rss?cat=<category>`: the 20 newest calls of each configured category.
   - `rss`: the 50 newest calls of the whole site. Only items whose place or
     title names a place in Vietnam (`all_feed_places`) are kept, because
     this feed covers every field.
   - `servlet/tool.search?q=<query>&year=f`: searches (`vietnam`, `hanoi`,
     ...). `year=f` means this year and later; `year=t` is this year only and
     finds nothing for next year's events.
   - `call?conference=<category>&page=N`: category listings, 20 rows per
     page, ordered by deadline from today on. Pages 1-2 (`fresh_pages`) are
     read again every run, deeper pages (up to the category's `pages`) are
     kept in the cache for 3 days. A category stops at an empty page, its last page, or a page whose
     deadlines are all past. Pages are read breadth first (page 1 of every
     category, then page 2...), so a used up budget drops deep pages first.
   - Events are deduplicated by `eventid`; `extra.listed_in` says where each
     was found (`category:signal processing`, `rss:all`, `search:vietnam`).
2. Event pages, `servlet/event.showcfp?eventid=N` (without the
   `copyownerid` of a user's list). At most `max_event_requests` (330) are
   downloaded per run, and a page stays in the cache for 6 days, so each weekly
   run reads it again, and when more events are listed than the cap, a
   rolling subset is refreshed. Events never fetched come first, then those
   with the nearest upcoming deadline.

Budget: up to 160 requests for feeds, searches and listing pages
(`max_listing_requests`) and up to 330 for event pages, about 41 minutes at
one request every 5 seconds. `max_minutes` (42) stops new requests in time
for the step timeout (50 minutes in `fetch-wikicfp.yml`, a 60-minute job in
the weekly sync).

## Field mapping

| WikiCFP | Raw record |
|---|---|
| `eventid` | `source_id` |
| event page URL without `copyownerid` | `source_url` |
| heading `ACR 2027 : Full name` | `title`; `acronym` and `year` from the part before ` : ` (trailing years and `[...]` notes removed) |
| `dc:description` | `name` |
| `When` | `when`; the page's `v:startDate`/`v:endDate` give `start`, `end` |
| `Where` | `location` (`N/A` becomes null) |
| `Link` | `homepage` |
| `Abstract Registration Due` | milestone `abstract` |
| `Submission Deadline` | milestone `submission` |
| `Notification Due` | milestone `notification` |
| `Final Version Due` | milestone `camera_ready` |
| other date rows | milestone with the WikiCFP label and no type |
| struck-through or bracketed older date in a date cell | milestone `previous` |
| `Categories` | `topics` (WikiCFP category names, unmapped) |
| `copyownerid`, where it was listed, `v:eventType` | `extra.copyownerid`, `extra.listed_in`, `extra.event_type` |
| parsed label/value table of the event page | `original` |

WikiCFP gives no time zone, so `timezone` is null and the normalizer reads
dates as 23:59 AoE with `time_assumed`.

An event whose page was not read in this run (budget, time or an error)
still gets a record from its listing row or RSS item: `title`, `name`,
`when`, `location` and the listing's `Deadline` as one milestone without a
type (label `Deadline`), with `extra.partial: true`. The original HTML is not
kept in the repository; the HTTP cache (`data/cache/http`, kept between runs
by `actions/cache`) holds the last downloads.

Dates typed with the wrong year are a common mistake on WikiCFP pages
(`Notification Due: Jan 15, 2026` for a conference in March 2027, or every
deadline a year after the event). The deadlines of an event page must come
in a possible order: abstract, paper, notification, camera-ready, all before
the event. When they do not, a date one year off is moved to the year that
fits, if it stays a plausible deadline (at most 400 days before the event,
an abstract at most 90 days before the paper), and the change is kept in
`extra.dates_moved` (`type`, `from`, `to`). A date that still does not fit
is taken out and kept in `extra.dates_out_of_order` (`type`, `at`,
`label`). See `pipeline/adapters/milestone_order.py`.

A call for workshop, tutorial or other proposals ("Call for Workshop
Proposals") is no call for papers: it is skipped (counted as
`proposal_calls` in the run log), unless its title also asks for papers.

Several postings of one edition (same acronym, year and event dates, often a
second posting typed when the deadlines were extended) must agree with the
newest one (highest `eventid`). A date of an older posting whose type the
newest posting does not give is kept only when it fits the newest posting's
dates; otherwise it is taken out and kept in `extra.dates_out_of_order` with
`newer_posting`. Dates of a type the newest posting also gives stay, as the
earlier values the normalizer counts as extensions.

An event held in the December before its title's year keeps the title's
year (a conference on Dec 28, 2026 can be called 2027), unless another
posting of the same acronym and title year is held in that year itself: the
December posting is then the edition before, typed with the next year's
title (TOCS 2024 held Dec 15, 2023). It takes the year of its dates, and
`extra.title_year` keeps the title's year. This runs before the postings
are reconciled.

## Known limits

- Anyone can post on WikiCFP, so there are duplicates (the same call posted
  twice under two event ids), journals and special issues (`When`/`Where`
  `N/A`), and some typos in dates (a 2027 event with a 2026 final version
  date). The normalizer flags journals and odd dates.
- The listing column `Deadline` does not say which deadline it is.
- No sample page showed an extended deadline; the parser takes the date in
  the page's `v:startDate` markup as current and any other date in the cell
  (struck through or in brackets) as `previous`.

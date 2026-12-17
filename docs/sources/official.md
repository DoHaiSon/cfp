# Source `official`: conference homepages

Adapter: `pipeline/adapters/official_pages.py`. Workflow:
`.github/workflows/weekly-sync.yml`, Mondays 00:10 UTC, in its own job at the
same time as the other sources (`fetch-official.yml` runs it alone by hand). Output: `data/raw/official/<YYYY-MM-DD>.jsonl` and a run log
`data/raw/official/runs/<YYYY-MM-DD>.json` (every page read and its status).
The HTML itself is not kept: pages can be large (one is 16 MB) and the HTTP
cache (`data/cache/http`, kept by `actions/cache`) is enough to rebuild a run
within 6 days.

`official: true` in `data/taxonomy/sources.yaml`, so its dates are
`confirmed` and its values come first when the normalizer picks a field.

## What it reads

1. **Gaps of published editions.** From `data/public/editions/*.json`, the
   editions that start today or later (or have no start), whose homepage is
   not a submission system or aggregator (EDAS, EasyChair, OpenReview,
   WikiCFP, CMT, Softconf, ConfTool, Linklings, ...) and that miss a main
   submission deadline, start/end, a resolved country, or have only
   tentative or time-assumed deadlines, or that other sources list in
   several places (`venues`) while no official page has been read for them
   yet. Editions without a submission
   deadline come first, then by start date.
2. **Series held in Vietnam**, listed in
   `pipeline/adapters/config/vietnam_series.yaml`. For each series the page of
   the current and the next year (`url_template`) or the stable `homepage` is
   read. A record is written only when the page answers 200 and names the
   year (a stable homepage must name `ACRONYM <year>`; the latest year named
   wins). These records carry `country: Vietnam` and the series' topic labels.

3. **Well-known series missing from the database**, listed in
   `pipeline/adapters/config/reference_series.yaml` (about 180 conferences
   and workshops, each with an official address checked by hand). A series
   is read when `data/public` holds no edition of it that has not ended yet.
   A `url_template` gives one page per year still missing (`{year}` is 2027,
   `{yy}` is 27; from October on only the next year is tried); a `homepage`
   or `edition_url` is read once and must name `ACRONYM <year>`. A stable
   `homepage` of a series the database holds no edition of is also read for
   this year after September (the same page, no extra request), so a newly
   listed series such as ICCAIS shows its latest edition. No country
   is assumed. The list and the per-field report are described in
   `docs/COVERAGE.md`.

4. **Editions read under older page rules.** Every record carries
   `extra.page_rules`, the version of the rules that read its page
   (`PAGE_RULES` in `official_pages.py`). Raise that number whenever the
   rules that read dates, places or deadlines change. A held edition of this
   year or later whose newest record has an older version, or none, is then
   read once more on the next run: a series edition from its series page for
   that year alone (so a page that also names next year's edition still
   gives the held one), a gap filling edition from its homepage. These come
   after the other targets and use what the run has left. One read stamps
   the record with the new version, so later runs skip it. ICCAIS 2026 was
   held before the rules read "Nov.22-25, 2026 @ KitaKyushu, Japan", and
   nothing else would have read it again.

5. **The next edition of every series seen before.** `data/state/series.json`,
   written by each normalization (`pipeline/normalize/series_state.py`),
   lists every series that any source has ever given. For each series whose
   newest edition is older than the year wanted, the edition address with the
   next year (`https://iccais.info/{year}`) or the series' homepage without a
   year is read, and a record is kept only when the page names the series and
   that year. Series not seen for more than three years are left out. So a
   conference found once, in any source, is looked for again in later years.

For each site the homepage is read; when it shows no important dates, at most
two links of the same host whose text or address says "important dates",
"dates", "deadlines", "call for papers", "CFP" or "submission" are read too.

A page of another year is never read for an edition. A series often keeps
last year's site up and a listing can give it for the next edition (EDAS
named `pimrc2026.ieee-pimrc.org` for PIMRC 2027). A page is of another year
when its address names a year and none is the edition year
(`pimrc2026`, `/2026/`, `icassp26` right after the acronym), or when its
`<title>` names years and none is the edition year. Only years within three
of the edition year count (two for `yy`), so edition numbers such as
`micro58` or `LCN50` and the date of a blog post (`/2025/11/20/`) are no
years. Such a page gives nothing, the log says `page of <year>, not read`
and the visit carries `other_year`. The normalizer also leaves out an
official record whose `source_url`, `homepage` or `extra.edition_site`
names another year, so records stored before this rule never reach the
site.

## Requests

- `PoliteClient`: robots.txt honoured, at least 3 s between two requests to one
  host (more if `Crawl-delay` says so), cache of 6 days, one retry on network
  errors and 5xx, timeout 40 s.
- Up to 48 sites are read at the same time (`--workers`), one request at a
  time per host.
- A cap on requests per run (`--max-requests`), robots.txt included: 3000 in
  the weekly sync, 1500 by default for a run by hand, 200 for the adapter run
  from a shell. Pages still in the cache cost nothing, so a run walks further
  down the list each time.
- A time budget (`--time-budget`): 25 minutes in the weekly sync, 8 by
  default otherwise. After it no new request starts and the run keeps what it
  finished, so the job ends cleanly instead of being stopped.
- A refused page is logged with its status code and skipped.
- Links are encoded the way a browser encodes them before asking, so a link
  typed with spaces (`Call For Papers.html`) or accents still downloads. An
  address that still can't be sent is logged as a failed page (status -1),
  never stops the run.
- A run reads only part of the sites before the cap, so a second run on the
  same day keeps the records of that day's earlier runs that it did not read
  again. A site read again replaces its earlier record. Other days' files are
  never touched.
- Exit code 1 only when no site answered at all.

## Extraction rules

- **Important dates block**: a short line or heading "Important dates", "Key
  dates", "Deadlines", "Thời hạn quan trọng", "Các mốc thời gian" and the
  next 30 lines (up to the next heading). A list item or a table row is read
  as one line, so a date and its label in two cells stay together.
- Outside such a block, only `Label: date` lines are read, and only when no
  block was found.
- A news line headed by a date ("Aug. 19, 2026 : Call for Papers and
  Submission have been updated", "Details are modified : Call for
  Contributions") says when the page changed and is never a deadline. "has been extended" still is. The normalizer leaves such lines
  out of stored records too.
- A month abbreviation may touch its day (`Nov.22-25, 2026`), and the place
  may follow the dates after `@`, `|` or `:` on the line after the title
  (`Nov.22-25, 2026 @ KitaKyushu, Japan`).
- A date is kept only with a recognised label on the same row, or on a
  neighbouring line when its own row has no words. When the block opens with
  a label line ("Full Paper Submission", then "15 December, 2026"), labels
  stand above their dates and the previous line is tried first; when it
  opens with a date, the next line is. A date range alone on its line next to
  "Conference", "Conference Event" or "Event" gives the event dates.
  Recognised labels: submission (paper,
  manuscript, full paper, hạn nộp, toàn văn), abstract, notification
  (acceptance, decision, thông báo kết quả), camera-ready (final version, bản
  in, bản cuối), registration (early bird, author registration, đăng ký).
  Workshops, tutorials, special sessions, proposals, posters, demos, reviews,
  revisions, "submission opens" and "abstract acceptance" are dropped.
- Struck dates (`<del>`, `<s>`, `<strike>`, `line-through`) and dates after
  "extended from" go to `previous`. When every date of a row is struck (a
  closed, extended deadline) the last one is the value. A row with several
  live dates and no word saying which one holds is skipped.
- A label of more than 100 characters, or one with a sentence break, is
  running text (a call for papers that names the event dates): no deadline.
- A dates table with a track column ("Technical Papers | Round 1
  Notification") keeps only the main track's rows (technical, research,
  main or regular papers). A round or cycle (`Round 2`, `(Round 1)`,
  `second cycle`) puts the date on track `cycle N`, the name ccfddl uses.
  Artifact evaluation and author response rows are dropped.
- Numbered deadlines (`1st deadline`, `Notification (2nd Deadline)`) are
  cycles too. A label that is only a numbered deadline (`2ND DEADLINE`) is the
  paper deadline of that cycle. `IST DEADLINE` at the start of a line is read
  as `1ST DEADLINE` (ETLTC types it with a capital I). An ordinal day
  (`1st March 2027`) is never a cycle. A round with no submission or abstract
  date of its own, while the main track has one, is a review stage, not a
  cycle. For each type the main track lacks, the latest date of that type in
  the review rounds moves to main (SIGCSE's round 2 notification and
  camera-ready, I2MTC's only "1st Round Notification"). The rest, such as
  CRYPTO's early "First round notification" beside its final one, goes to
  `extra.review_rounds`.
- A day and month without a year right after a full date ("22nd December
  2026 30th December"), later than it in the same year and at most 120 days
  after it, is the new deadline; the full date goes to `previous`.
- A call for short abstracts only ("1-page abstract submission deadline",
  "extended abstracts") goes to track `abstracts`.
- "Final submission" (or "final paper", "final 6-page paper submission")
  before the notification is the full paper after an abstract (WASPAA);
  after the notification, or with no notification, it is the camera-ready
  version.
- The dates of each track must come in a possible order (abstract, paper,
  notification, camera-ready, all before the event; a camera-ready up to 90
  days after it). A date that breaks the order is taken out and kept in
  `extra.dates_out_of_order` with its track and label.
- Deadlines must be in the edition year or the year before.
- Time and zone written right after a date (`23:59 AoE`, `UTC-12`) are kept;
  a zone in the block heading ("Important dates (UTC-12h)") applies to the
  whole block.
- **Event dates** (`when`): a labelled line ("Conference dates:", "Ngày diễn
  ra Hội nghị:") or a date range within three lines after the title
  (`ACRONYM <year>` or the full name). Only ranges of the edition year. When
  several are found, one the normalizer reads as a full range is preferred.
- **Place** (`location`): a "City, Country" line within three lines after the
  title, a "Venue/Location/Địa điểm" block, or a sentence "... will be held at
  <place>" about the event. The place must end with a country name known to
  the taxonomy. A long address keeps its last two parts in `location`, the
  full text goes to `extra.venue`.
- **Sites** (`venues`), for an edition held in several places: a sentence
  about the event "... will be held in Sydney, Atlanta, and Paris" (cities,
  each with an optional country or state code, the last two joined by "and"
  or "&", so the commas of one address such as "Seattle, Washington" are
  not a list; a university, hotel or venue hall is not a site), with the role ("Main", "Satellite",
  "Hub") and dates on or just after each city's own line, or, without such a
  sentence, two or more lines that each give a place and a role in brackets,
  one of them not the main one. A meeting room list is not read as sites.

## Raw record

| Field | Value |
|---|---|
| `source_id` | edition id (`icassp-2027`) or `<series>-<year>` (`atmae-2027`) |
| `source_url` | page the deadlines were read on (homepage otherwise) |
| `acronym`, `year`, `name` | copied from the edition or the series, so the normalizer merges the record |
| `homepage` | the homepage read |
| `milestones` | `{type, label, track: main, at, timezone, previous}` |
| `when`, `location` | as written on the page |
| `venues` | sites of an edition held in several places, `{location, role, when}`, only when the page lists two or more |
| `country` | `Vietnam` for series records only |
| `topics` | series topic labels (Vietnam records) |
| `extra` | `edition_id` or `series`, `series_kind`, `organiser`, `venue`, `pages_read`, `found`, `page_rules` |

## Vietnam series

Verified by hand in December 2026 (see the comment of each entry): ATC, KSE,
MAPR, ICCE (Communications and Electronics, Vietnam), ICCIES, GSETS, ATMAE,
ICTA, FAIR, VNICT, REV-ECIT.

Checked and left out: NICS (its site did not answer), SoICT (only EasyChair
pages), RIVF (one host per year, no 2026 site found), ComManTel (2026 edition
in Cyprus), ICISN (no own site found), ISDS (2026 edition in Taiwan), ISEE,
SigTelCom, ICAIT, ICT.rda, ICMLC (no current site found).

## IEEE vTools

`events.vtools.ieee.org` has a documented API (`/api/doc/events`: JSON by
default, `.rss`, `.ics`; parameters `span`, `category_id`, `sort`, `limit`,
...). Filtering by section (`spoid`) only works with a named custom feed that
IEEE staff create on request, and the public search page for the Vietnam
section returned events from the whole world, mostly chapter meetings and
talks. It is not used yet. A custom feed for the Vietnam Section (R10),
limited to conferences, could be asked from vTools support.

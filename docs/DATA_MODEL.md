# Data model

Data moves through three layers. Each layer has a JSON Schema in `schemas/`.

```
source (EDAS RSS, EasyChair, WikiCFP, ...)
  -> adapter              pipeline/adapters/<source>.py
  -> raw record           data/raw/<source>/<YYYY-MM-DD>.jsonl      schemas/raw_record.schema.json
  -> normalize            python -m pipeline.normalize
  -> public files         data/public/*.json                        schemas/{index,edition,rankings,topics}.schema.json
     review files         data/review/{queue.json,quality.md,issue.md}
  -> audit                python -m pipeline.audit -> data/review/audit.json (docs/AUDIT.md)
     state                data/state/history.json, data/state/series.json
```

## 1. Raw record (`cfp.raw/1`)

One line per listing per fetch. An adapter maps a source into this shape and
never guesses: a field the source does not give is `null` or left out. The
normalizer reads only these fields, so a new source needs only a new adapter.

| Field | Required | Meaning |
|---|---|---|
| `schema` | | Always `cfp.raw/1` |
| `source` | yes | Source name, also the folder name, for example `edas` |
| `source_id` | yes | Id of the listing inside the source, for example the EDAS `c=` number or the EasyChair slug |
| `fetched_at` | yes | ISO time of the download |
| `source_url` | | Page of the listing on the source |
| `title` | | Listing title as written, for example `ICASSP 2027: IEEE International Conference on ...` |
| `acronym` | | Acronym when the source gives it separately |
| `year` | | Edition year when the source gives it |
| `name` | | Full name |
| `kind` | | `conference`, `workshop`, `symposium` and similar, as the source says |
| `parent` | | Host event of a workshop, as text (`ICASSP 2027`) |
| `location` | | Place as written (`Toronto, ON, Canada`, `Istambul`, `unknown`, `Online`) |
| `city`, `country` | | Only when the source has separate fields |
| `venues` | | Sites of an edition held in several places, each `{location, role, when}`, in the order the source lists them (only the official pages give it for now) |
| `start`, `end` | | Event dates when the source gives them as dates |
| `when` | | Event dates as text (`June 10-13, 2026`) when the source gives only text |
| `homepage` | | Event homepage, not the submission system. An address that names another year (`pimrc2026.ieee-pimrc.org` for 2027) is left out |
| `milestones` | | List of `{type, label, track, at, timezone, status, previous}`. `label` is the source's wording, `type` is set only when the source states it, `at` is the date text as given, `previous` holds an earlier date the source itself shows (struck-through or "extended from") |
| `topics` | | Topic labels of the source, unmapped |
| `publisher`, `sponsors` | | As the source says |
| `proceedings` | | URL, or a list of `{year, url}` |
| `extra` | | Other source fields that may be useful later |
| `original` | | The source item as it came, for audits |

The adapter keeps the downloaded file as well (`data/raw/edas/rss/<date>.xml`),
so the raw records can be rebuilt when the adapter improves.

### What EDAS RSS gives

The feed is RSS 1.0 (RDF). Each item has a title (`ACICST 2027`), a link with
the conference id, the conference home page as `rdf:about` and a description
written from a fixed template:

- `<name> takes place in <place> <dates>.` The place can be `unknown`, which
  becomes `null`. Dates come as `December 20-22, 2026` or `31 May - 4 June 2027`.
- `Papers can be registered until <date>.` becomes one `submission` deadline
  on the main track.
- `The track registrations close between <date> and <date>.` becomes two
  `submission` deadlines, on the tracks `earliest track` and `latest track`,
  because the feed does not say which track closes when.
- `The conference home page is at <url>` becomes `homepage`.

EDAS gives no time zone, topics, publisher, notification or camera-ready
dates, so those stay empty and are filled by other sources or the review
queue. Deadlines without a time are read as 23:59 AoE and marked as assumed.
Journals and journal special issues that EDAS lists (a name with
"Journal", "Transactions" or "Special issue", or a home page on a journal
site, and no word such as conference or symposium) are left out: they have
no event. Listings titled `Non-IEEE ...` are kept and the prefix is dropped from the
acronym. A leading edition number (`20th IEEE MCSoC-2027`) is dropped too.

EDAS and EasyChair are treated as official sources (dates `confirmed`),
WikiCFP as an aggregator (dates `tentative`). This is set in
`data/taxonomy/sources.yaml`.

## 2. Public files (read by the website)

Only `id`, `acronym` and `year` are always present. Every other field can be
`null` or missing and the site shows "No information" instead.

### `index.json`

Loaded when the site opens. One compact entry per edition with the fields of
plan section 3.1: `series_id`, `name`, `kind`, `parent_id`, `country`,
`city`, `start`, `end`, `publisher`, `topics`, `rank_latest`, `milestones`,
`homepage`, `flags`. `demo: true` marks sample data.

`generated_at` is the time of the run that wrote the file. `data_updated_at`
is the time the published content (the editions, `rankings.json` and
`topics.json`, run times left out) last changed: a run with no new data keeps
the last value, and the site's "Updated" date shows it. The Normalize
workflow commits nothing when only the run times changed
(`pipeline/normalize/stamps.py`).

- `milestones` holds one track only, which is what the calendar draws, each
  milestone with its `track`. Track names fall into classes set by rules in
  `data/taxonomy/tracks.yaml`: `main` (`main`, `research track`, ...),
  `cycle` (rounds of the main papers: `cycle 2`, `conference round 1`,
  `research track cycle 2`), `abstracts`, `secondary` (tutorials,
  workshops, demos, doctoral consortia, industry, posters, challenges and
  the like) and `other` (EDAS `earliest track`). The track shown is `main`;
  when the papers come in rounds, the round whose call (submission
  deadline, else abstract deadline) closes next after `generated_at`, or
  the last to close once all have closed, and `main` instead when it closes
  within a day of that round (it repeats it). Without a main or round
  track, the first `other` track in natural order. A `secondary` or
  `abstracts` track is never shown, so an edition that has only such
  tracks has no `milestones` here (they stay in its detail file).
  `time_assumed: true` is added when the source gave a date without a time.
- `country` and `topics` are `{value, status, method}`. `kind` and `publisher`
  are plain values here and full `{value, status, method}` objects in the
  detail file.
- `country.value` is an ISO 3166-1 alpha-2 code or `ONLINE`.
- `venues` is present only for an edition held in two or more places (NeurIPS
  2026 in Sydney, Atlanta and Paris). Each item is `{city, country, start,
  end, role}`: `country` an alpha-2 code or `null`, `start`/`end` the days
  of that site when a source gives them, `role` one of `main`, `satellite`,
  `hub`, `primary` when a source says it. The main venue comes first, and
  `city` and `country` of the edition are those of the first venue. Built by
  `pipeline/normalize/venues.py` (see Decisions).
- `rank_latest` is `{source, rank, match}`: the rank of the series in the
  newest ranking table that gives a verdict on it, and `source` names that
  table. The tables marked `latest: true` in
  `data/taxonomy/ranking_sources.yaml` are walked in file order, newest first.
  A matched row whose label is not a verdict on quality (`Multiconference`,
  `TBR`, `Merged`) is passed over for the next older table, so ICASSP, listed as
  `Multiconference` in ICORE 2026, gets `{source: CORE2023, rank: B}`. When no
  table has a verdict, the newest matched table is kept with its label. When
  no table matched, `rank` is `null` and `source` is the newest loaded table.
- Rank labels are folded to one spelling by pattern when the tables are read
  (`normalize_rank` in `pipeline/normalize/ranking.py`), in `rank_latest` and
  in `rankings` alike: `A*`, `A`, `B`, `C` (a note such as
  `B (needs review)` is dropped); `National` for anything starting with
  "national" (`National: China`, `National:China`, `National(Spain)`,
  `National/Regional`; the country is dropped); `Regional` for anything
  starting with "regional" (`Regional - Baltic`); `Australasian` with or
  without its letter (`Australasian B`); `Unranked` for "unranked" with any
  other reason; `Merged` for `unranked: merged` (folded into another event,
  not a verdict, so an older table's rank is used); `TBR` for `TBR`, `NEW` and `unranked: NEW`;
  `Journal Published`; `Multiconference` (also `Multi-conference`). Labels of
  other schemes, such as Qualis `A1` or CORE 2008 `L`, are kept as written.
- `flags` marks suspicious editions without hiding data: `journal`,
  `test_or_mockup`, `deadline_after_event`,
  `event_dates_dropped` (every event date the sources gave was implausible
  for the edition year, so `start` and `end` are `null`) and
  `untrusted_domain`. `placeholder_deadline` is still allowed by the schemas
  so older data validates, but normalization no longer sets it: a
  placeholder date drops only that milestone (see `provenance` below), so
  the edition stays visible with its real dates.
- `topics.value` holds ids from `data/taxonomy/topics.yaml`. `topics.method`
  says which rule set them, the first that gives a topic in this order:
  `override` (reviewer), `ranking_for` (Field of Research codes of the
  ranking row matched to the series), `source_topic` (labels of the sources,
  through `data/taxonomy/source_topic_map.yaml`), `keyword_rule` (keywords
  in the name), `inherited` (previous edition of the series) or `none`.
  An edition that none of these gives a topic falls back, in order, to the
  nearest other edition of the series (`inherited`), keywords and the
  broader `fallback_keywords` over the name, the sources' text about the
  event and its unmapped labels (`keyword_rule`), the conference a workshop
  is held at (`inherited`), the WikiCFP listing tags (`source_topic`), the
  topics that source labels outside the map give by keyword (`source_topic`)
  and, last, a general topic (`computing-general`, `engineering-general`)
  named by `general_keywords` in the name or a label (`keyword_rule`).
  Unmapped labels and listing tags count only when the name has a word of
  `data/taxonomy/topic_fallback.yaml`, since organizers often tick every
  category. A fallback never changes an edition a stronger rule already set.
- A source label that `source_topic_map.yaml` does not list is read by
  `pipeline/normalize/label_topics.py`: list numbers, dashes and slashes are
  taken off (`1. multi-agent systems`, `computer-graphics`), the cleaned label
  is looked up in the map, then keywords of `topics.yaml` in the label give its
  topics, a label one typing slip from a keyword or topic name
  (`artificial intelligene`) takes that topic, and `general_keywords` give a
  general topic. Labels that name no field are listed under `ignore` in
  `data/taxonomy/source_label_rules.yaml`. Only labels none of these read stay
  unmapped and go to the review queue; the fix for one is a keyword on the
  right topic in `topics.yaml`, which also helps names.

### `editions/<id>.json`

Loaded when the detail panel opens. Everything in the index entry plus:

- `tracks`: every track with every milestone, each with `label` (source
  wording), `status`, `time_assumed`, `zone_assumed`, `sources` and `history`.
  Track names that differ only in spelling across sources are one track
  (`industry` and `Industry Track`, `system-demonstrations` and
  `System Demonstration`): case, separators, the word "track" and a plural
  "s" are ignored. Rounds stay tracks of their own (`cycle 1`, `cycle 2`,
  ...), listed after `main` in natural order (`cycle 2` before
  `cycle 10`). One record gives at most one date per track and type:
  when it lists several (a paper deadline beside supplementary-material,
  withdrawal or workshop-proposal deadlines, a rebuttal period's start and
  end, rounds not split into tracks), the one whose label says extended is
  kept, else one whose label does not name such a side item, else one whose
  label itself reads as that type, else the earliest. Such a record's date yields to another source that gives a
  single date (ai-deadlines lists every SIGGRAPH program as a submission,
  ccfddl only the papers'), and the dates of one record are never read as
  changes: a stored change between two dates that the same source's current
  records still both list for that type of milestone (or as `other`), the
  old one not shown as replaced, is dropped from `history`. Labels with
  "supplement" or "withdraw" are `other`, never `submission`.
- When sources disagree on a milestone, a date read from a listing row
  alone (the adapter's `extra.partial`: a WikiCFP or EasyChair listing whose
  event page was not read) loses to every other reading, such as a curated
  list (ccfddl, ai-deadlines), the event's page on the same site or an
  official source. Then an official source wins, then a record with a
  single date for the milestone, then the newest reading. The losing
  listing date is kept in `provenance.milestones_outranked` (below), and
  changes to it, or source changes away from it, are left out of
  `history` and of the stored state.
- `history`: list of `{kind, old, new, detected_at, source}`, plus
  `reported_by_source: true` when the source itself listed the old date. `kind` is
  `extended` (same source, later date), `moved_earlier`, `changed`,
  `source_change` (the value changed because a better source arrived, not
  counted as an extension) or `reported` (the source itself shows the old
  date). `extended_count` counts only `extended` entries.
- `sources`: every raw listing merged into the edition, with `ref`
  (`source:source_id`), URL and fetch time.
- `rankings`: rank per ranking table with `match` and the matched title.
- `proceedings`: URLs of earlier years of the series.
- `provenance`: why a value is unknown or ambiguous (country candidates,
  corrected city spelling, unmapped source topics). `provenance.dates` says
  where `start`/`end` came from: `ref` and `origin` (`fields`, `text` or
  `override`) of the reading used, its `fit` (`in_year`, `edge_of_year` or
  `override`), `lone` (the source gave one date and no end), and
  `rejected`, every implausible reading with its `ref`, dates and `reason`
  (`end_before_start`, `too_long`, `wrong_year`, `unreadable`).
  `provenance.milestones_dropped` lists milestone dates left out as
  placeholders, each `{track, type, at, reason, refs, sources}` with
  `reason: placeholder`: a date four years or more after both the edition
  year and the year the source was read (`2037-12-31` on EDAS, for example;
  `PLACEHOLDER_LEAD_YEARS` in `pipeline/normalize/flags.py`). Such a date
  never reaches `tracks` or `history`, and does not set
  `deadline_after_event`. A track left with no milestone is left out.
  `provenance.milestones_retyped` lists submission dates read as a
  commitment deadline, each `{track, type, new_type, at, reason, refs,
  sources, matched}` with `type: submission`, `new_type: other` and
  `reason: commitment_deadline`. A conference that takes papers reviewed in
  ACL Rolling Review opens an OpenReview form only for their commitment, so
  OpenReview's submission date is the commitment deadline. A submission date
  of any source within a day of a date that a source of the edition labels
  as a commitment deadline (`matched`), when some source gives an earlier
  submission date, stays in `tracks` as an `other` milestone labelled
  "Commitment deadline" and leaves the submission milestone and its stored
  history. A date whose own label names a commitment is typed `other` when
  it is read (`pipeline/normalize/extract.py`).
  `milestones_retyped` also lists the dates of an `abstracts` track (a call
  for abstracts that a source put on a track of its own) moved to the main
  track's `abstract` deadline, each `{track, type, new_track: main,
  new_type, at, reason: abstract_track, refs, sources}`: when the main track
  has no submission deadline (the event takes abstracts only; its other
  milestones move too), or when the call closes on or before the main
  submission deadline and the main track has no abstract deadline on
  another day. A call for abstracts after the paper deadline stays a track.
  `provenance.milestones_outranked` lists listing-only dates that lost to a
  fuller record, each `{track, type, at, chosen, reason: listing_only, ref,
  source, previous}`.
  `provenance.topics.field_of_research` is `{source, codes}`, the ranking table and FoR codes
  used for the topics, or `null` when the series has no matched row with codes.
- `review`: ids of open review queue entries for this edition.

### `rankings.json` and `topics.json`

`rankings.json` has `sources` (id, label, family, year, `latest`, `loaded`) so
the filter can be built from data, and `series` with the rank of each series in
each loaded table. `topics.json` lists the fixed topic ids with English and
Vietnamese labels from `data/taxonomy/topics.yaml`. Country names come from
`Intl.DisplayNames` in the browser, so there is no `countries.json`.

## 3. Ids

- Series id: slug of the normalized acronym (`icassp`). Editions with one
  acronym are one series when their names share distinctive words (years,
  ordinals and words like "International Conference on" left out) or their
  sites match once the year is taken out of the host (`www2025.thewebconf.org`,
  `www2026.thewebconf.org`). When different series share an acronym, the one a
  ranking table lists under it with a matching title keeps the plain slug, the
  best ranked first (`fse` is ACM FSE, not Fast Software Encryption); among
  unranked series the larger keeps it. The others get a short hash of their
  distinctive words (`wcnc-8817`), which does not change from one edition to
  the next.
- Edition id: `<series_id>-<year>`. When one series has two editions in a
  year (a workshop held at two conferences), the second gets a short hash of
  its first source ref (`safe-2027-95b5`); the plain id goes to the event
  rather than a track, then to the smallest source ref.
- Milestone identity, used for history and for the `.ics` UID:
  `edition_id + track + type`.

## 4. Review files

- `data/review/queue.json`: every `unknown`, `ambiguous` and
  `possible_duplicate` value, editions whose event dates were all dropped
  (`event_dates_dropped`), editions with placeholder milestone dates left out
  (`milestone_dropped`), plus records that could not be parsed. Each
  entry has a stable `id`, `kind`, `summary`, `override_yaml` (what the rule
  could not decide, as a record only: fixes go into the pipeline code),
  suggestions and `new` (not in the last run).
- `data/review/quality.md`: the metrics of plan section 4.8. The ICORE join
  share counts only series that ICORE lists: a row with the series' acronym
  whose title names another event (ATC "Advanced and Trusted Computing" for
  "Advanced Technologies for Communications") does not list it. A series
  renamed since the table was made (ABZ, now "Rigorous State-Based Methods")
  is left out the same way, since only the acronym would join it.
- Settled in code, not queued (`pipeline/normalize/settle.py`): two records
  that share only their event site (SAI's Computing, IntelliSys, FTC and CVC
  on one site) or only their acronym and year while one is a workshop,
  challenge or other satellite of the event (MICCAI's SynthOCT Challenge);
  ranking rows that list one event twice or under several MSAR fields (the
  highest field rating stands), that give the same rank, or of which one is
  clearly closer to the full name; and names that name several publishers,
  kept in the order named (`IEEE/ACM`). A publisher filter on either name
  shows such an event.
- `data/review/issue.md`: body of the "Data review queue" issue, a short
  summary: crossed quality limits, a table of cases per kind with the
  pipeline file whose rule decides that kind, and a few examples of each.
- `data/review/coverage.json`: every raw listing must end up published or in
  the queue. The run fails when one is missing.
- `data/review/audit.json`: checks of the published data written by
  `python -m pipeline.audit` after each normalization (docs/AUDIT.md).

## Series list (`cfp.series/1`)

`data/state/series.json` lists every conference and workshop series that any
source has ever given, one entry per `series_id` (so already merged across
sources). The normalization adds the series of the editions it publishes and
keeps every series it listed before, also when no source lists it any more.
The fetch of official pages reads it to look for the next edition of each
series that has none in the data yet (series with no edition for more than
three years are left out). The file holds no run time, so it changes only
when the series do.

| Field | Meaning |
|---|---|
| `acronym`, `name`, `kind`, `topics` | Of the newest edition seen |
| `years` | Every edition year seen |
| `latest_year`, `latest_edition` | Year and id of the newest edition seen |
| `homepages` | Edition year to homepage, the newest four |
| `url_template` | Edition address with `{year}` (2027) or `{yy}` (27), from a homepage that names its own year |
| `stable_homepage` | Newest homepage with no year in its address |
| `sources` | Every source that listed one of its editions |
| `first_seen` | Day of the first normalization that published it |

## 5. Overrides

YAML lists in `data/overrides/*.yaml`, applied before every automatic rule.
The format is described here because the code still reads it. It is not how
data problems are fixed: a wrong or missing value is fixed in the pipeline
rule or the source adapter, so the weekly run stays correct every year
without hand edits, and no new override file is added.


```yaml
- edition: euspico-2027        # edition id, or a source ref such as edas:36063
  country: AT
  city: Vienna
  topics: [signal-processing]
  publisher: EURASIP
  kind: conference
  parent_id: icassp-2027
  clear_flags: [test_or_mockup]
- series: wcnc-8817
  ranking:
    ICORE2026: none            # or {acronym: ..., title: ...} or {rank: B}
- same: [edas:102, wikicfp:9002]
- different: [edas:102, wikicfp:9002]
```

## 6. Decisions

- Dates without a time are stored as 23:59 AoE (`-12:00`) with
  `time_assumed: true`. A time without a zone is stored as AoE with
  `zone_assumed: true`.
- A hybrid event with a physical place keeps that country. A purely online
  event gets `ONLINE`.
- An edition held in several places gets `venues`. The list comes from the
  first record in display order (official pages first) that names two or
  more places: a `venues` field, else its place text or `extra.venue` split
  at `;` or `|`, or at "and", "&" or "/" when every part ends with a country
  (so "Trinidad and Tobago" and "Paris, France and Online" stay one place).
  Every place must read as a city, or the record's list is dropped and the
  next record's is tried, so a street address or a hotel name never becomes
  a venue. A state code ("CO") is never a city. A site list that an official
  page record gives without roles counts only when the record carries
  `extra.sites_rule` 2 or more (pages read since the rule above was fixed).
  Other records add the role, the days ("December 8-10 (Sydney),
  December 9-11 (Atlanta and Paris)") or the country of the same city. When
  the edition country is not resolved, it takes the main venue's, with
  method `venues`. The site shows the edition under every venue country.
- A city found in several countries stays `ambiguous` unless the homepage
  domain points to one of them. The domain alone never decides.
- The place of an edition is chosen from every record that names one
  (`pipeline/normalize/places.py`). Placeholders ("TBD", "N/A") and echoes of
  the title are no place. The first record whose every part is a place of
  its country stands. Otherwise the records vote for a country, one vote per
  source, a reading with a part that is no place counting half, and a tie
  goes to the record shown first. A co-located workshop with no place of its
  own takes its main event's. An edition no source gives a place for is
  counted, not queued, and the next fetch fills it once a source names it.
- Two editions that share only a start date are not reported as possible
  duplicates, because many unrelated events start on the same day.
- A ranking row with the series' acronym is joined only when its title and
  the edition name share their distinctive words, or one holds the other's
  (`pipeline/normalize/ranking.py`, `title_check`). A name with no
  distinctive words ("Interspeech") is taken on the acronym, unless another
  series shares that acronym. A row with another acronym counts only when the
  series' acronym spells its title. So the communications conference ATC does
  not get the rank of "Advanced and Trusted Computing", and `WCNC` is not
  given to a workshop with the same acronym.
- `kind` defaults to `conference` with method `default` when nothing says
  workshop.
- Event dates are checked against the edition year before use
  (`pipeline/normalize/event_dates.py`). A reading is kept when its end is
  not before its start, it lasts at most 31 days (`MAX_EVENT_DAYS`) and it
  starts in the edition year. A start in December of the year before or
  January of the year after is accepted only for a full range (not a lone
  date with no end) and only when no reading starts inside the year. A full
  range is preferred to a lone date. Each record offers its date fields
  first, then its free-text range, and records are tried in the usual order
  (official first, then the newest snapshot). When nothing is plausible, `start` and `end` are `null`,
  the edition gets the `event_dates_dropped` flag. It also gets a review
  queue entry, unless every dropped reading is known noise of its source
  (`pipeline/normalize/date_noise.py`): a span of more than a month (a call
  window or a typo in a listing) or a lone date in another year (OpenReview's
  venue start date). Nobody can look those up, so they are only counted.
  An override's `start`/`end` always wins.
- Topics come from the ranking tables before the aggregators. CORE and ICORE
  give each conference one to three ANZSRC Field of Research codes (2020
  `46xx`/`40xx` in CORE2020 and newer, 2008 `08xx`/`09xx`/`10xx` in older
  tables and ERA2010). The codes of the matched row in the newest table that
  has codes are read through `data/taxonomy/for_topic_map.yaml`. A code names a
  field, not a topic, so it is combined with the other signals rather than
  replacing them: the topics named by the edition name or by a source label
  that one of the codes allows are kept; when none is named, the `fallback` of
  the first code that has one is used; cross-cutting application topics
  (health, education, ...) named by the name are added. ICASSP (4603, computer
  vision and multimedia computation) thus gets speech and signal processing,
  not the graphics of the ccfddl category it is filed under. When the name
  names topics and no code allows any of them, the codes are not used: the
  ranking match is then usually another series with the same acronym. The
  series-to-row match is the one of the ranking join; no other matching is done.
- Coarse aggregator categories (the CCF categories of ccfddl, such as "Graphics"
  for graphics and multimedia) map to `{topics, allowed, fallback}` in
  `source_topic_map.yaml`, read the same way, so the name picks the topic
  inside the category. Fix a wrong topic by changing the category or code
  mapping, not with a per-conference override.
- No `predicted` milestones are generated yet.
- Ranking CSVs in `pipeline/tests/fixtures` are test data only. Real tables go
  in `data/raw/rankings/<id>.csv`.

## Ranking tables

`pipeline/fetch_rankings.py` keeps the tables in `data/raw/rankings/`, with
`manifest.json` recording for each file when it was downloaded, from where,
its row count and SHA-256. `refresh` in `data/taxonomy/ranking_sources.yaml`
decides when a table is downloaded again:

- `fixed`: past tables (CORE2023 and older, ERA2010). Downloaded once, then
  kept as they are.
- `yearly`: the current table (ICORE2026). Downloaded again only when the
  kept copy is more than a year old.

A download is kept only when it is complete: every row belongs to the asked
source, and the row count equals the count the CORE portal shows. Otherwise
the run fails and nothing is written. Qualis 2012 and MSAR 2014 are not on
the CORE portal. They are `fixed` tables read once from the data files of
conferenceranks.com (`format: conferenceranks`), and the download is kept only
when it has at least `min_rows` rows. MSAR gives a field rating, not a tier,
so its rows have `rank` set to the rating and a `field` column.

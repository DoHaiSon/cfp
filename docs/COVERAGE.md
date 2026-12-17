# Series coverage

The database should hold every well-known and long-running conference and
workshop of each field. `pipeline/coverage.py` checks this after every
normalization (workflow `Check series coverage`, which "Normalize data"
starts) and writes:

- `data/review/series_coverage.md`: a table per field and the series that are
  missing or whose last edition is older than a year;
- `data/review/series_coverage.json`: the same, one entry per series, with the
  editions found.

## The reference

Two lists make the reference:

1. `pipeline/adapters/config/reference_series.yaml`, kept by hand: flagships
   and the well-known second tier of each field, including fields that CORE
   does not rank (signal processing, communications, information theory,
   control, robotics, information fusion and tracking) and famous workshops
   (HotNets, HotOS, SPAWC, WOOT, ...). Each entry has its official address
   (`homepage`, `url_template` with `{year}` or `{yy}`, or `edition_url`) and
   what the page showed when it was checked.
2. Every A* and A conference of the newest CORE/ICORE table, read from
   `data/raw/rankings`. A series that the newest table lists without a letter
   (Multiconference, National) takes the letter of the newest older table that
   has one. Series dropped from the newest table are left out. When CORE
   publishes a new table, `Fetch rankings` downloads it and the reference
   follows without any change here.

Series are matched by acronym (letters and digits only, so `USENIX-Security`
matches `USENIX Security`) and aliases. A match whose name shares little
with the reference name is still counted but listed under "Acronym found but
the name differs", because another event may use the same acronym.

## Statuses

- **covered**: an edition that has not ended yet is in the database;
- **between editions**: the last edition ended less than 330 days ago, the
  next one is usually not announced yet;
- **stale**: the last edition ended longer ago;
- **missing**: no edition at all.

The share per field counts covered and between editions. The workflow fails
when the share over all fields falls below 50 %, which points at a broken
fetcher.

## How gaps close by themselves

The official pages job of the weekly sync (`.github/workflows/weekly-sync.yml`)
reads, every Monday, the official address of each reference series that is
not covered (section 3 of `docs/sources/official.md`) and writes a raw record
for the edition it finds there. It also looks for the next edition of every
series listed in `data/state/series.json` (section 5 of the same file), so a
series seen once in any source keeps being looked for. The deadline lists,
WikiCFP and OpenReview fill in the rest. Nothing in `data/` is edited by hand.

## Keeping the list current

Add an entry when a well-known series is missing from the list, with an
address you opened yourself. When a series moves (new host, new name), fix
its address; the report shows it as missing or stale until then.

## Second route: WikiCFP search

The WikiCFP fetcher also reads `data/review/series_coverage.json`. For every
series listed as missing or stale (40 at most a run, see `missing_series` in
`pipeline/adapters/config/wikicfp.yaml`) it searches WikiCFP for the acronym
and keeps only rows whose acronym and name match the series. So a series
whose official site blocks fetchers can still be found through its WikiCFP
call for papers, with no hand edit.

## Series that stopped

A reference entry with `ended: <year>` is left out of coverage and of the
official-pages run, also when a ranking table still lists it (USENIX ATC,
last held 2025).

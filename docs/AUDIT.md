# Data audit

`python -m pipeline.audit` checks the published data so that wrong data is
caught without anyone checking by hand. It reads `data/public/index.json` and
`data/public/editions/*.json`, writes `data/review/audit.json` and prints a
short summary. Settings are in `data/taxonomy/audit.yaml`.

## When it runs

In `.github/workflows/normalize.yml`, right after `python -m pipeline.normalize`.
Its report is committed with the data (`data/review/audit.json`) and its
summary table goes to the run's step summary. The audit step may fail without
stopping the data commit or the site build; the last step of the job then
fails, so a red "Normalize data" run means the audit found errors.

The report depends only on the data and the current year, so an unchanged
run makes no new commit.

## Checks

`error` means the data cannot be true. `warning` means it looks wrong.

| Check | Severity | What it finds |
|---|---|---|
| `index_mismatch` | error | An index entry without a detail file, a detail file not in the index, or `series_id`, `year`, `acronym`, `start` or `end` differing between the two |
| `bad_date` | error | An event date or milestone that is not an ISO date |
| `end_before_start` | error | The event ends before it starts |
| `deadline_after_end` | error | An abstract or submission deadline after the event ended (the normalizer flags these `deadline_after_event`) |
| `event_too_long` | warning | Event longer than `max_event_days` (31) |
| `start_year_mismatch` | warning | Start outside the edition year; December of the year before and January of the year after are fine |
| `deadline_after_start` | warning | Main-track submission deadline after the first day of the event |
| `notification_after_start` | warning | Notification after the first day of the event |
| `deadline_too_early` | warning | Abstract or submission deadline more than `max_deadline_lead_days` (730) before the event |
| `milestone_order` | warning | On one track: abstract after submission, every notification before the submission, or camera-ready before notification |
| `rank_not_canonical` | warning | `rank_latest.rank` not in `canonical_ranks` |
| `topics_empty` | warning | No topics |
| `country_unresolved` | warning | A location string but no resolved country (placeholders such as `TBD` or `N/A` are not counted) |
| `city_missing` | warning | A location with several parts and a resolved country, but no city, when some part is not a country, a state or region, or an online or hybrid word (`Arizona, USA` is not counted) |
| `possible_duplicate` | warning | Two editions with the same acronym and year but different start dates, unless they are told apart: different rows of one ranking table, names with no distinctive words in common on different sites, or different countries more than 3 days apart |
| `astar_missing_recent` | warning | A series ranked A* in one of the `astar_table_count` (2) newest tables marked `latest` in `ranking_sources.yaml` (or an `astar_tables` list in `audit.yaml`) that has editions in the data, but none this year or next |
| `rank_title_mismatch` | warning | A ranking row has the series acronym but was not joined because its title names another event (the communications conference ATC and "Advanced and Trusted Computing") |
| `rank_override_blocks` | warning | An override leaves a series unranked although a row with its acronym has a title that agrees (a series id that moved to another event) |
| `rank_join_weak` | warning | A rank joined by the matcher although the series name and the row title disagree and the acronym does not spell the title |
| `merge_title_mismatch` | warning | A record with another acronym merged into an edition, whose name lacks a distinctive word of the edition name (ICSIP "Signal and Image Processing" in ICBIP "Biomedical Signal and Image Processing") |

## Rank joins and merges

With `data/raw` at hand (`--raw`, default `<root>/data/raw`) the report also
lists, under `rank_joins`, every series joined to a ranking-table row and
every row with the series acronym that was not joined, grouped by row title,
with the series names, the tables, the match, and how well the names agree
(`same`, `subset`, `overlap`, `acronym_only` or `different`, with the share
of distinctive words in common). Under `merges` it lists every edition that
took in a record with another acronym, with both names and their agreement.
These lists are for review; only the four warnings above come from them.

A row whose acronym differs from the series' acronym (ITA and ICITA, CICAI
and IC-AI) is never joined on its title alone when either title holds only
field words ("International Conference on Artificial Intelligence"), or when
the two titles name different kinds of event (Congress and Conference). The
pipeline gives the reason with each such rejected row.

## When the run fails

Each finding is marked `hidden` when the site hides its edition by default
(`hidden_flags`, the same list as `FLAGS_HIDDEN_BY_DEFAULT` in
`web/src/model.js`), and `flagged` when the normalizer already flagged the
same problem (`covered_by_flags`). Errors that are neither are open. The audit
fails when open errors number more than `max_errors`. Warnings never fail it.

## audit.json

```json
{
  "schema": "cfp.audit/1",
  "data_generated_at": "...", "year": 2026, "editions": 2129,
  "errors": 2, "errors_hidden_or_flagged": 46, "warnings": 420,
  "max_errors": 0, "failed": true,
  "checks": {
    "end_before_start": {"severity": "error", "description": "...", "count": 2, "open": 2,
                         "items": [{"id": "scia-2027", "start": "2028-04-08", "end": "2027-06-11"}]}
  }
}
```

Fix a finding in the adapter or normalizer rule that produced it, so the
weekly run gets it right every year without hand edits. Never fix it by
editing `data/public` or by adding a file to `data/overrides/`.

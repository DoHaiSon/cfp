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

Fix a finding with an override in `data/overrides/` or in the adapter or
normalizer rule that produced it, not by editing `data/public`.

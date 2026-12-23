# Source `eai`: EAI Upcoming Conferences

Adapter: `pipeline/adapters/eai.py`. Config:
`pipeline/adapters/config/eai.yaml`. Workflow:
`.github/workflows/weekly-sync.yml` (Mondays 00:10 UTC, with the other sources,
and `fetch-eai.yml` runs it alone by hand). Output:
`data/raw/eai/<YYYY-MM-DD>.jsonl`.

[EAI](https://eai.eu/upcoming-conferences/) lists upcoming academic
conferences organized by the European Alliance for Innovation, each linking to
its own conference website on `*.eai-conferences.org`. Because this is the
organizer's own directory and official conference pages, `official: true` in
`data/taxonomy/sources.yaml`, and its dates count as confirmed.

## What a run does

1. Downloads `https://eai.eu/upcoming-conferences/` through `PoliteClient` and
   extracts visible conference cards, skipping containers hidden across
   desktop, tablet and mobile (which Elementor uses for retired listings).
2. Downloads each conference's page concurrently (up to `max_workers` threads,
   respecting `robots.txt` and `min_delay_seconds`) and extracts deadlines from
   its `Important dates` section (or top `Deadlines` summary), skipping
   hidden 2024 template tracks and `TBA` placeholders.
3. Writes one `cfp.raw/1` record per conference. Nothing is written when fewer
   than `min_conferences` are read or when the run read under half as many
   conferences as the last file.

## Fields

| Source field | Raw record |
|---|---|
| Subdomain and year (`mobiquitous-2027`) | `source_id` |
| Heading without trailing acronym | `name` |
| Trailing `(EAI ...)` or page `<title>` acronym | `acronym` |
| Card date text | `when` |
| Card location text | `location` |
| `Learn more` link | `source_url` and `homepage` |
| `Important dates` / `Deadlines` | `milestones` (`abstract`, `submission`, `notification`, `camera_ready`, with `Cycle 1` / `Cycle 2` tracks when present) |
| `Anywhere on Earth` / `UTC-12` notice | `timezone` (`AoE`) on milestones |

Run by hand: `python -m pipeline.adapters.eai fetch` (`--no-pages` to skip
conference pages, `--limit N` for a small trial). Convert a downloaded listing
page: `python -m pipeline.adapters.eai convert upcoming-conferences.html`.

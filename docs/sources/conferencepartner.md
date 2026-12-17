# Source `conferencepartner`: Conference Partner (myhuiban.com)

Adapter: `pipeline/adapters/conferencepartner.py`. Config:
`pipeline/adapters/config/conferencepartner.yaml`. Workflow:
`.github/workflows/weekly-sync.yml` (Mondays 00:10 UTC, with the other sources; `fetch-conferencepartner.yml` runs it alone by hand). Output:
`data/raw/conferencepartner/<YYYY-MM-DD>.jsonl`.

[Conference Partner](https://www.myhuiban.com) lists the calls for papers of
about 6,000 conferences, with their CCF, CORE and Qualis ranks. It is an
aggregator, so `official: false` in `data/taxonomy/sources.yaml` and its dates
count as tentative until an official source confirms them.

## Terms

From [its developer page](https://www.myhuiban.com/developers) and
[`docs/data.md`](https://github.com/sundou82/conference-partner-mcp/blob/main/docs/data.md)
of its snapshot repository, read on 17 December 2026:

- the data is free to use, commercial use included, with attribution: the
  name **Conference Partner (myhuiban.com)** and a link to each venue's page
  (`https://www.myhuiban.com/conference/<id>`);
- list requests to the API no faster than one a second;
- bulk users take the daily snapshot published on GitHub
  (`sundou82/conference-partner-mcp`, folder `data/`) rather than crawl the
  API.

Each record's `source_url` is the venue's page, which the site shows under
Sources with the name "Conference Partner": that is the attribution.
Conference Partner's own score (`cp_index`) is not kept.

## What a run does

1. Downloads `data/upcoming-deadlines.json` of the snapshot (one request to
   raw.githubusercontent.com). It holds about 1,000 conferences whose
   submission deadline has not passed, soonest first, and is cut there.
2. Asks the anonymous API (`/api/conferences`, no key, 50 requests a day per
   IP) for the deadlines from the snapshot's last one on, at most 10 pages of
   100, 2 s apart. A refusal (robots.txt, 429, any error) is logged and the
   snapshot alone is written.
3. Writes one record per conference and year. Nothing is written when
   neither part answered, when the snapshot has fewer than 50 rows, or when
   the run read under half as many conferences as the last file.

## Fields

| Source field | Raw record |
|---|---|
| `id` and the year | `source_id` (`4152-2027`) |
| `short_name` | `acronym` (stray quotes removed) |
| `full_name` | `name` |
| `conference_date` | `start` (the source gives no end date) |
| `submission_date`, `is_extended` | `submission` milestone, label "Submission Deadline (extended)" when extended |
| `notification_date` | `notification` milestone |
| `location` | `location` |
| `fields` | `topics`, mapped to labels of `source_topic_map.yaml` in the config |
| `ccf_rank`, `core_rank`, `qualis_rank` | `extra.listed_ranks` (the site's ranks still come from the ranking tables) |
| `detail_page` | `source_url` |

The organiser's website is not in the anonymous data, so records have no
homepage.

Run by hand: `python -m pipeline.adapters.conferencepartner fetch`
(`--no-api` for the snapshot only). Convert a downloaded snapshot:
`python -m pipeline.adapters.conferencepartner convert upcoming-deadlines.json`.

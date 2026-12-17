# Community deadline lists (`ccfddl`, `aideadlines`, `secdeadlines`, `ieeecalendar`)

Adapter: `pipeline/adapters/deadline_lists.py`. Config:
`pipeline/adapters/config/deadline_lists.yaml`. Workflow:
`.github/workflows/weekly-sync.yml` (Mondays at 00:10 UTC, with the other sources; `fetch-deadline-lists.yml` runs the lists alone by hand).

These lists are kept by volunteers on GitHub. They are aggregators, not the
events' own pages, so their dates count as tentative (`official: false`).

| Source | Repository | What is read | License |
|---|---|---|---|
| `ccfddl` | [ccfddl/ccf-deadlines](https://github.com/ccfddl/ccf-deadlines) | `conference/<SUB>/*.yml`, `conference/types.yml` | MIT |
| `aideadlines` | [huggingface/ai-deadlines](https://github.com/huggingface/ai-deadlines) | `src/data/conferences/*.yml` | MIT |
| `secdeadlines` | [sec-deadlines/sec-deadlines.github.io](https://github.com/sec-deadlines/sec-deadlines.github.io) | `_data/conferences.yml` | not confirmed, disabled |
| `ieeecalendar` | [klb2/conference-calendar](https://github.com/klb2/conference-calendar) | `data/*.yml` | GPL-3.0 |

## Downloads

One request per list and run, plus `robots.txt` once per host, all through
`PoliteClient` (honest User-Agent, robots.txt, at least 2 s between requests
to one host, retries only on network errors and 5xx).

- `ccfddl`: `https://codeload.github.com/ccfddl/ccf-deadlines/tar.gz/HEAD`
  (about 10 MB).
- `aideadlines`: `https://codeload.github.com/huggingface/ai-deadlines/tar.gz/HEAD`
  (about 0.6 MB).
- `secdeadlines`: `https://raw.githubusercontent.com/sec-deadlines/sec-deadlines.github.io/master/_data/conferences.yml`
  (about 70 kB), only when `enabled: true`.
- `ieeecalendar`: `https://codeload.github.com/klb2/conference-calendar/tar.gz/HEAD`
  (well under 1 MB).

Tarballs are read in memory with `tarfile`. Nothing is extracted to disk and
only regular YAML files under the list's folder are opened. No copy of a
download is kept in the repository: each record's `original` holds the YAML
of its edition, which is enough to rebuild the record. The commit id GitHub
writes into the tarball header is kept in `extra.commit`.

Editions older than the current year minus one (`min_year_offset: -1`) are
dropped.

## Mapping to `cfp.raw/1`

One record per edition.

| Raw field | ccfddl | aideadlines | secdeadlines |
|---|---|---|---|
| `source_id` | `confs[].id` | `id` | `<name>-<year>` slug; when two entries share it, the DBLP key is added (`sac-sacrypt-2027`, `sac-sac-2027`) |
| `source_url` | `https://github.com/ccfddl/ccf-deadlines/blob/HEAD/<path>` | `.../huggingface/ai-deadlines/blob/HEAD/<path>` | `.../blob/HEAD/_data/conferences.yml` |
| `title` / `acronym` | `<title> <year>` / `title` | `<title> <year>` / `title` | `<name> <year>` / `name` |
| `name` | `description` | `full_name` | `description` |
| `location` | `place` | `city, country` as written, else `venue` | `place` |
| `city`, `country` | - | `city`; `country` only when it is a country name known to the normalizer (`Pennsylvania`, `Tuscany` stay in `location` only) | - |
| `start`, `end` | - | `start`, `end` | - |
| `when` | `date` | `date` | `date`, with the edition year added when the text is a plain range without one (`May 17-20, 2027`) |
| `homepage` | `link` | `link` | `link` |
| `kind` | - | - | `conference` (tag `CONF`) or `workshop` (tag `SHOP`) |
| `topics` | CCF category name of `sub` | `tags` | `tags` without kind, rank and catch-all tags |
| `extra` | `ranks` (ccf, core, thcpl), `ccf_sub`, `dblp`, `timezone`, `commit` | `rankings`, `era_rating`, `hindex`, `note`, `venue`, `country_as_written`, `timezone`, `commit` | `tags`, `ranks` (`ASTAR`, `TOP4`, `CORE-x`), `dblp`, `comment`, `note`, `rolling_deadlines`, `timezone` |
| `original` | `{series: <entry without confs>, edition: <confs item>}` | the entry | the entry |

Milestones keep the date text as the list writes it in `at`:

- ccfddl: each `timeline` item gives `abstract_deadline` -> `abstract`,
  `deadline` -> `submission`, `rebuttal_deadline` -> `rebuttal`,
  `decision_deadline` -> `notification`, all with the edition's `timezone`.
  With more than one timeline item the tracks are `cycle 1`, `cycle 2`, ...
  The item's `comment` is added to the label and kept as `comment`.
  `TBD` stays `TBD`.
- aideadlines: `paper` and `submission` -> `submission`, `abstract`,
  `notification` and `camera_ready` keep their type, every other type
  (`supplementary`, `rebuttal_start`, `commitment_deadline`, `registration`,
  ...) keeps its label with type `null`. The original type is in
  `source_type`. The zone is the deadline's own `timezone`, else the
  entry's. A label naming a round or cycle (`(Round 2)`, `(Second Cycle)`)
  puts the milestone on track `cycle 2`, the name ccfddl uses; a review phase
  (`Phase I notification`) goes to `phase 1`. A label naming another
  programme (tutorials, workshops, awards, short papers, demos, spotlight,
  art, posters, ...) puts it on that programme's track, so only the main
  papers stay on `main`. Steps that are no deadline of their own (a video,
  a submission form, a review, revision or rebuttal step) keep their label
  with type `null`. The single `abstract_deadline` and `deadline` fields
  are skipped when the list form already has that date.
- secdeadlines: each item of `deadline` -> `submission` (tracks `cycle N`
  when there are several). Items written as a template (`%Y-05-31 23:59`)
  are rolling deadlines, not dates; they go to `extra.rolling_deadlines`.

Time zones: `Etc/GMT+N` names (sec-deadlines) have an inverted sign and are
written as `UTC-N`. Every other zone is kept as written (`AoE`, `UTC+8`,
`UTC+02`, `PT`, `Asia/Shanghai`).

### `ieeecalendar`

The IEEE Conference Calendar lists conferences of the IEEE Communications,
Signal Processing, Information Theory and Vehicular Technology societies.
Most of them take papers on EDAS, which refuses GitHub's runners (see
[RESEARCH.md](../RESEARCH.md)), so this list is how their deadlines reach the
weekly data. Each series gives `dates` (a list of `[start, end]`) and
`deadline` (a list of dates) with no link between the two, so the adapter
pairs them:

- A deadline belongs to the first edition that starts at least 42 days
  after it, and is dropped when that edition starts more than 548 days later.
  An edition with several deadlines keeps the latest one; the others stay in
  `original.edition.other_deadlines`.
- An edition with no deadline that starts more than 400 days from now is
  left out, because the list fills far dates in before the call is out.
- An end date before the start is read as missing.
- One record per series and year: `source_id` is `<abbreviation>-<year>`,
  `title` is `<abbreviation> <year>`, `acronym` the abbreviation, `name`
  the series name, `topics` the society topic, the main milestone a
  `submission` labelled `Paper submission deadline`.
- `homepage`: a URL with a year in it (`icc2027.ieee-icc.org`, `mlsp26`)
  goes only to that year's edition; a URL without one goes only to the next
  edition that has not started.
- A workshop programme (`ICC Workshops`, `GC Wkshps`) with exactly one parent
  series on the same site is not an event of its own: its deadline becomes a
  `submission` milestone on track `workshops` of the parent edition with the
  same start date.
- `extra`: `organization`, `size` (the list's `type`: flagship, conference,
  workshop), `site`, `commit`, `list`.
- The `source_url` points to the list's file on GitHub. The normalizer never
  takes a github.com page as an event's homepage.

## Known limits

- ccfddl's README says that `23:59:59` and `AoE` are the repository's
  defaults when an event gives no time or zone, so a ccfddl `AoE` is not
  always stated by the event.
- sec-deadlines entries without `timezone` get `timezone: null`.
- The sec-deadlines file has a tab after `place:` in one entry; the adapter
  reads a tab right after a key's colon as a space. If the whole file still
  does not parse, entries are read one by one and the unreadable ones are
  counted in the run log.

## Attribution

Data from these lists is used under their licenses. The notices below are
reproduced as required by the MIT License. The IEEE Conference Calendar by
Karl-Ludwig Besser is used under the GNU General Public License v3, the
license of this project too.

### ccfddl/ccf-deadlines

```
MIT License

Copyright (c) 2021 CCFDDL

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

### huggingface/ai-deadlines

```
MIT License

Copyright (c) 2025 Hugging Face

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

### sec-deadlines/sec-deadlines.github.io

No license file was found at `master/LICENSE` (HTTP 404 on 2026-12-15). The
source stays disabled until the owner confirms the terms of use.

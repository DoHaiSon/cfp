# OpenReview

Adapter: `pipeline/adapters/openreview.py`. Workflow: `.github/workflows/weekly-sync.yml`
(Mondays 00:10 UTC, with the other sources. `fetch-openreview.yml` runs it alone by hand). Raw records go to `data/raw/openreview/<YYYY-MM-DD>.jsonl`.

OpenReview is the submission system of the venues it lists, so its dates are the
venues' own (`official: true` in `data/taxonomy/sources.yaml`).

## Requests

Public API v2 at `https://api2.openreview.net`, no login. `robots.txt` only
disallows `/*?*email=`. The API answers `ratelimit-policy: 20;w=60` (20 requests a
minute), so the client waits at least 3.2 s between requests, and a run stops
after 400 requests (`--cap`) or at the first HTTP 429.

| Request | When |
|---|---|
| `GET /groups?id=active_venues` | once; `groups[0].members` lists about 1000 venue ids |
| `GET /invitations?invitee=~&pastdue=false&type=notes` | once, optional; skipped when the API refuses it (`--no-open`) |
| `GET /groups?id=<venue>` | per kept venue, cached 14 days |
| `GET /invitations?id=<submission_id>&expired=true` | per venue, cached 20 h, or 14 days once closed for two weeks |
| `GET /invitations?id=<full_submission_invitation_id>&expired=true` | only when the group names one and the submission invitation exists |

Without `expired=true` a closed invitation answers 400 `InvitationExpiredError`;
an invitation not created yet answers 404 (the venue is still recorded, without
deadlines).

## Which venues

Kept: ids with a four-digit year not older than last year. Dropped, on purpose
conservatively (`skip_reason`):

- no year: journals and standing groups (`TMLR`, `JMLR`, `DMLR`, ...),
- non-event: newsletters, postproceedings, calls for workshop/tutorial/panel
  proposals, awards and prizes, calls for book chapters, summer schools and
  MLSS, seminars, courses, mentoring and grad application programmes,
  `*_ARR_Commitment` duplicates of ACL workshops, internal reviews,
- review cycle: ACL Rolling Review cycles (`aclweb.org/ACL/ARR/2027/January`),
- course: an academic domain (`.edu`, `.ac.xx`, `Universit...`) with a term
  (`Fall_2026`) or a course code (`CSE4057`).

Order: venues whose submission invitation is open now, then next year and later,
then this year, then last year. Each tier is rotated day by day so every venue is
reached within a few runs; cached answers cost no request.

## Mapping to `cfp.raw/1`

| Raw field | From |
|---|---|
| `source_id` | venue id (`ICLR.cc/2027/Conference`) |
| `source_url` | `https://openreview.net/group?id=<venue>` |
| `title` | `content.subtitle` (`ICLR 2027`), else `content.title` |
| `acronym`, `year` | subtitle when it is short (`ICLR 2027`), else the id path; year from the id |
| `name` | `content.title` |
| `kind` | `workshop` when the id has `/Workshop/`; else the last segment (`Conference`, `Symposium`, `Meeting`) |
| `parent` | host of a workshop from the id path (`ACM.org/CHI/2026/Workshop/X` gives `CHI 2026`) |
| `location` | `content.location` |
| `start` | `content.start_date`: epoch ms as a UTC date, or the text as given (`Dec 06 2026`) |
| `when` | `content.date` when it is an event date and not a list of deadlines |
| `homepage` | `content.website` |
| `milestones` | see below; deadline track is `main`, or the track named by the id (`NeurIPS.cc/2026/Position_Paper_Track` gives track `Position Paper Track` under acronym `NeurIPS`) |
| `extra` | `venue_id`, `invitation_id`, `cdate` (form opens), `expdate` (hard close), `full_invitation_id`, `full_expdate`, `date_text`, `open_now` |
| `original` | the group's used content fields and the invitations' id/dates only |

Milestones, all in UTC (`timezone: UTC`, `at` like `2026-09-19T11:59:00Z`):

- submission invitation `duedate`: `submission`, label `Submission deadline (OpenReview)`;
- when a `Full_Submission` invitation exists: its `duedate` is the `submission`
  (`Full paper deadline (OpenReview)`) and the submission invitation's `duedate`
  becomes the `abstract` (`Abstract registration deadline (OpenReview)`);
- labelled deadlines written in `content.date` (`Abstract Registration: May 05 2026
  11:59AM UTC-0, ...`) are added with their own label when the invitations give
  no date of that type; the opening of the form (`Submission Start`) is skipped.

`expdate` is not a milestone: it is the form's hard close, usually 30 minutes after
the announced deadline.

Some workshops open one venue per call, named after the workshop with a
suffix: `thecvf.com/WACV/2027/Workshop/CVPath-Vision4Neuro` takes full papers
and `.../CVPath-Vision4Neuro-Short-Papers-And-Abstracts` short papers. A venue
whose id is another listed venue's id plus `-<words>` or `_<words>` (same
year) is a track of it: its milestones get the track `<words>` in lower case
(`short papers and abstracts`, `shared task`, `poster`). When the parent
venue's record is in the same run they join it (`extra.tracks_from`);
otherwise the record keeps them under the parent's acronym, drops the track
suffix from its name and notes `extra.track_of`. A main-track suffix
(`Conference_Regular_Track`) is not folded. No email address is stored: `contact` and
`message_sender` are never read, and any address in a kept text is removed.

"""Audit of the published data: ``python -m pipeline.audit``.

Reads ``data/public/index.json`` and ``data/public/editions/*.json``, checks
every edition for values that cannot be right or look wrong, writes
``data/review/audit.json`` and prints a short summary. In GitHub Actions the
summary is also added to the step summary.

Each check has a severity. ``error`` means the data cannot be true, for
example an event that ends before it starts. ``warning`` means the data looks
wrong and someone should look. The exit code is 1 only when the errors on
editions the site shows by default, and that the normalizer did not
already flag, number more than ``max_errors`` in
``data/taxonomy/audit.yaml``. See docs/AUDIT.md.

The output depends only on the data and the current year, so a run on
unchanged data writes the same file and makes no data commit.
"""

import argparse
import json
import os
import re
import sys
from collections import defaultdict
from datetime import date, datetime, timezone
from pathlib import Path

import yaml

from pipeline.normalize import country as country_mod
from pipeline.normalize import ranking as ranking_mod
from pipeline.normalize.dedupe import (START_WINDOW_DAYS, missing_words, same_series_name, spells_acronym,
                                       title_agreement)
from pipeline.normalize.text import normalize_acronym, site_of, site_stem

ROOT = Path(__file__).resolve().parents[1]

DEADLINE_TYPES = ("abstract", "submission")

DEFAULTS = {
    "max_errors": 0,
    "max_event_days": 31,
    "max_deadline_lead_days": 730,
    "canonical_ranks": ["A*", "A", "B", "C", "Unranked", "National", "Regional",
                        "Australasian", "Journal Published", "Multiconference", "TBR", "Merged"],
    # None: derived from ranking_sources.yaml by astar_tables_from_sources.
    "astar_tables": None,
    "astar_table_count": 2,
    "hidden_flags": ["journal", "test_or_mockup", "placeholder_deadline", "untrusted_domain"],
    "covered_by_flags": {"deadline_after_end": "deadline_after_event"},
    "examples": 5,
}

# Check id -> (severity, description). The order is the order of the report.
CHECKS = {
    "index_mismatch": ("error", "Index entry and detail file disagree, or one of them is missing"),
    "bad_date": ("error", "Date that cannot be read"),
    "end_before_start": ("error", "Event ends before it starts"),
    "deadline_after_end": ("error", "Abstract or submission deadline after the event ended"),
    "event_too_long": ("warning", "Event lasts longer than max_event_days"),
    "start_year_mismatch": ("warning", "Event starts outside the edition year"),
    "deadline_after_start": ("warning", "Main submission deadline after the event started"),
    "notification_after_start": ("warning", "Notification after the event started"),
    "deadline_too_early": ("warning", "Deadline more than max_deadline_lead_days before the event"),
    "milestone_order": ("warning", "Milestones of one track in an impossible order"),
    "rank_not_canonical": ("warning", "rank_latest.rank is not one of canonical_ranks"),
    "topics_empty": ("warning", "No topics"),
    "country_unresolved": ("warning", "Location given but country not resolved"),
    "city_missing": ("warning", "Location with several parts and a resolved country but no city"),
    "possible_duplicate": ("warning", "Same acronym and year in two editions with different dates "
                                      "that nothing tells apart"),
    "astar_missing_recent": ("warning", "A* series without an edition this year or next"),
    "rank_title_mismatch": ("warning", "Ranking row with the series acronym left unjoined because its "
                                       "title names another event"),
    "rank_override_blocks": ("warning", "Override that leaves a series unranked although a ranking row "
                                        "with its acronym has a title that agrees"),
    "rank_join_weak": ("warning", "Rank joined although the series name and the ranking title disagree"),
    "merge_title_mismatch": ("warning", "Record with another acronym whose name lacks a word of the "
                                        "edition name merged into the edition"),
}

# Lower case letter followed by a capital: a word break in "TheWebConf".
CAMEL_RE = re.compile(r"(?<=[a-z])(?=[A-Z])")

# Order of title_agreement statuses, best first.
AGREEMENT_ORDER = ("same", "subset", "overlap", "acronym_only", "different")


def load_config(path, sources_path=None):
    """Audit settings merged over the defaults.

    Parameters
    ----------
    path
        Path of ``audit.yaml``. A missing file gives the defaults.
    sources_path
        Path of ``ranking_sources.yaml``, used when ``audit.yaml`` sets no
        ``astar_tables``. Default: next to ``audit.yaml``.

    Returns
    -------
    A dict with every key of ``DEFAULTS``.
    """
    config = dict(DEFAULTS)
    path = Path(path)
    if path.exists():
        config.update(yaml.safe_load(path.read_text(encoding="utf-8")) or {})
    if config.get("astar_tables") is None:
        sources_path = Path(sources_path) if sources_path else path.parent / "ranking_sources.yaml"
        sources = []
        if sources_path.exists():
            sources = yaml.safe_load(sources_path.read_text(encoding="utf-8")) or []
        config["astar_tables"] = astar_tables_from_sources(sources, config["astar_table_count"])
    return config


def astar_tables_from_sources(sources, count):
    """Tables whose A* series the A* check looks at.

    The ``count`` newest sources marked ``latest: true`` in
    ``ranking_sources.yaml``: the current table and the one before it, so a
    series dropped from A* in the newest table is still checked for one
    more cycle. Newer years come first; sources of the same year keep their
    order in the file.

    Parameters
    ----------
    sources
        Source dicts from ``ranking_sources.yaml`` with ``id``, ``year`` and
        ``latest``.
    count
        Number of tables to keep.

    Returns
    -------
    A list of source ids, newest first.
    """
    latest = [source for source in sources if source.get("latest")]
    latest.sort(key=lambda source: -int(source.get("year") or 0))
    return [source["id"] for source in latest[:count]]


def parse_day(value):
    """Date of an ISO date or date-time string.

    Parameters
    ----------
    value
        ``2027-05-28`` or ``2027-03-25T23:59:00-12:00``. A date-time gives
        its date in its own time zone.

    Returns
    -------
    A ``date``, ``None`` for an empty value. Raises ``ValueError`` when the
    text is not an ISO date.
    """
    if value in (None, ""):
        return None
    if not isinstance(value, str):
        raise ValueError(f"not a string: {value!r}")
    if len(value) == 10:
        return date.fromisoformat(value)
    return datetime.fromisoformat(value.replace("Z", "+00:00")).date()


def fold_acronym(text):
    """Acronym reduced to letters and digits in lower case."""
    return "".join(ch for ch in (text or "").lower() if ch.isalnum())


class Audit:
    """Collects findings per check."""

    def __init__(self, config):
        self.config = config
        self.findings = defaultdict(list)
        self.flags = {}
        self.hidden_of = {}

    def add(self, check, edition_id, hidden=False, **detail):
        """Record one finding.

        Parameters
        ----------
        check
            Check id, a key of ``CHECKS``.
        edition_id
            Edition id, or a series id for series checks.
        hidden
            Whether the site hides the edition by default.
        **detail
            Values that explain the finding.

        A finding is marked ``hidden`` when the site hides the edition by
        default, and ``flagged`` with the flag name when the normalizer
        already flagged the same problem (``covered_by_flags``). Neither
        counts toward ``max_errors``.
        """
        entry = {"id": edition_id}
        if hidden:
            entry["hidden"] = True
        flag = self.config["covered_by_flags"].get(check)
        if flag and flag in self.flags.get(edition_id, ()):
            entry["flagged"] = flag
        entry.update(detail)
        self.findings[check].append(entry)


def check_dates(audit, edition, hidden):
    """Event date checks of one edition.

    Returns
    -------
    ``(start, end)`` as dates, ``None`` where unknown or unreadable.
    """
    days = {}
    for field in ("start", "end"):
        try:
            days[field] = parse_day(edition.get(field))
        except ValueError:
            audit.add("bad_date", edition["id"], hidden, field=field, value=edition.get(field))
            days[field] = None
    start, end = days["start"], days["end"]
    year = edition.get("year")
    if start and end:
        if end < start:
            audit.add("end_before_start", edition["id"], hidden, start=edition["start"], end=edition["end"])
        elif (end - start).days + 1 > audit.config["max_event_days"]:
            audit.add("event_too_long", edition["id"], hidden, start=edition["start"], end=edition["end"],
                      days=(end - start).days + 1)
    if start and isinstance(year, int) and start.year != year:
        near = (start.year == year - 1 and start.month == 12) or (start.year == year + 1 and start.month == 1)
        if not near:
            audit.add("start_year_mismatch", edition["id"], hidden, year=year, start=edition["start"])
    return start, end


def milestones_of(edition):
    """Every milestone of an edition with its track id.

    The detail file has ``tracks``; an index entry has only the main track
    under ``milestones``.

    Returns
    -------
    A list of ``(track, milestone)`` pairs.
    """
    if edition.get("tracks"):
        return [(track.get("id") or "main", milestone)
                for track in edition["tracks"] for milestone in track.get("milestones") or []]
    return [(milestone.get("track") or "main", milestone) for milestone in edition.get("milestones") or []]


def check_milestones(audit, edition, hidden, start, end):
    """Deadline checks of one edition."""
    lead_limit = audit.config["max_deadline_lead_days"]
    by_track = defaultdict(lambda: defaultdict(list))
    for track, milestone in milestones_of(edition):
        kind = milestone.get("type")
        try:
            day = parse_day(milestone.get("at"))
        except ValueError:
            audit.add("bad_date", edition["id"], hidden, field=f"{track}/{kind}", value=milestone.get("at"))
            continue
        if day is None:
            continue
        by_track[track][kind].append(day)
        where = {"track": track, "type": kind, "at": milestone.get("at")}
        if end and kind in DEADLINE_TYPES and day > end:
            audit.add("deadline_after_end", edition["id"], hidden, end=edition.get("end"), **where)
        elif start and kind == "submission" and track == "main" and day > start:
            audit.add("deadline_after_start", edition["id"], hidden, start=edition.get("start"), **where)
        if start and kind == "notification" and day > start:
            audit.add("notification_after_start", edition["id"], hidden, start=edition.get("start"), **where)
        if start and kind in DEADLINE_TYPES and (start - day).days > lead_limit:
            audit.add("deadline_too_early", edition["id"], hidden, start=edition.get("start"),
                      days=(start - day).days, **where)
    for track, kinds in by_track.items():
        submission = min(kinds["submission"]) if kinds["submission"] else None
        if submission and kinds["abstract"] and min(kinds["abstract"]) > submission:
            audit.add("milestone_order", edition["id"], hidden, track=track,
                      problem="abstract after submission")
        if submission and kinds["notification"] and max(kinds["notification"]) < submission:
            audit.add("milestone_order", edition["id"], hidden, track=track,
                      problem="notification before submission")
        if kinds["notification"] and kinds["camera_ready"] and max(kinds["camera_ready"]) < min(kinds["notification"]):
            audit.add("milestone_order", edition["id"], hidden, track=track,
                      problem="camera-ready before notification")


def check_values(audit, edition, hidden):
    """Rank, topic and location checks of one edition."""
    rank = (edition.get("rank_latest") or {}).get("rank")
    if rank is not None and rank not in audit.config["canonical_ranks"]:
        audit.add("rank_not_canonical", edition["id"], hidden, rank=rank,
                  source=(edition.get("rank_latest") or {}).get("source"))
    topics = edition.get("topics") or {}
    if not topics.get("value"):
        audit.add("topics_empty", edition["id"], hidden, status=topics.get("status"))
    location = (edition.get("location_raw") or "").strip()
    if location:
        country = edition.get("country") or {}
        if country.get("method") == "empty":
            return
        if country.get("status") != "resolved" or not country.get("value"):
            audit.add("country_unresolved", edition["id"], hidden, location=location,
                      status=country.get("status"))
        elif (country.get("value") != "ONLINE" and not edition.get("city")
              and len(country_mod.split_location(location)) > 1
              and country_mod.city_expected(location, country.get("value"), country_index())):
            audit.add("city_missing", edition["id"], hidden, location=location, country=country.get("value"))


_COUNTRY_INDEX = []


def country_index():
    """Country name index of the repository, loaded once."""
    if not _COUNTRY_INDEX:
        path = ROOT / "data" / "taxonomy" / "country_aliases.yaml"
        aliases = yaml.safe_load(path.read_text(encoding="utf-8")) if path.exists() else {}
        _COUNTRY_INDEX.append(country_mod.build_country_index(aliases or {}))
    return _COUNTRY_INDEX[0]


INDEX_FIELDS = ("series_id", "year", "acronym", "start", "end")


def check_index(audit, index_entries, details):
    """Index entries and detail files must match one to one."""
    for edition_id in sorted(set(index_entries) - set(details)):
        audit.add("index_mismatch", edition_id, problem="in index.json but no detail file")
    for edition_id in sorted(set(details) - set(index_entries)):
        audit.add("index_mismatch", edition_id, problem="detail file not in index.json")
    for edition_id in sorted(set(details) & set(index_entries)):
        entry, detail = index_entries[edition_id], details[edition_id]
        for field in INDEX_FIELDS:
            if entry.get(field) != detail.get(field):
                audit.add("index_mismatch", edition_id, problem=f"{field} differs",
                          index=entry.get(field), detail=detail.get(field))


def ranking_titles(edition):
    """Ranking-table titles matched to an edition, by table."""
    return {table: result["title"] for table, result in (edition.get("rankings") or {}).items()
            if isinstance(result, dict) and result.get("title")}


def resolved_country(edition):
    """Resolved country code of an edition, ``None`` when unknown or online."""
    country = edition.get("country") or {}
    if country.get("status") != "resolved" or country.get("value") in (None, "ONLINE"):
        return None
    return country["value"]


def told_apart(left, right):
    """Whether two editions with one acronym and year are clearly different.

    They are when the same ranking table matched them to different rows,
    when their names share no distinctive words
    (:func:`~pipeline.normalize.dedupe.same_series_name`) and their sites
    differ, or when they took place in different countries more than
    ``START_WINDOW_DAYS`` apart (one workshop series held at two
    conferences in one year).

    Parameters
    ----------
    left, right
        Edition detail dicts.

    Returns
    -------
    A short reason, or ``None`` when the pair still looks like one event.
    """
    left_titles, right_titles = ranking_titles(left), ranking_titles(right)
    if any(left_titles[table] != right_titles[table] for table in set(left_titles) & set(right_titles)):
        return "ranking"
    acronym = normalize_acronym(left.get("acronym"))
    stems = {site_stem(site_of(edition.get("homepage"))) for edition in (left, right)}
    same_site = len(stems) == 1 and "" not in stems
    if not same_site and left.get("name") and right.get("name") and not same_series_name(
            left["name"], right["name"], acronym):
        return "name"
    countries = {resolved_country(left), resolved_country(right)}
    days = abs((date.fromisoformat(left["start"]) - date.fromisoformat(right["start"])).days)
    if None not in countries and len(countries) == 2 and days > START_WINDOW_DAYS:
        return "place_and_time"
    return None


def check_duplicates(audit, editions, hidden_of):
    """Editions with the same acronym and year, different dates, nothing else telling them apart.

    Pairs that :func:`told_apart` separates are not reported: ACM CCS and
    the Conference on Complex Systems' CCS satellite, or the two ICSE of
    one year, are different events that happen to share an acronym. The
    editions left are grouped when they are linked by a suspect pair.
    """
    groups = defaultdict(list)
    for edition in editions:
        if edition.get("start") and isinstance(edition.get("year"), int):
            try:
                date.fromisoformat(edition["start"])
            except ValueError:
                continue
            groups[(fold_acronym(edition.get("acronym")), edition["year"])].append(edition)
    for (acronym, year), members in sorted(groups.items()):
        if len(members) < 2 or len({member["start"] for member in members}) < 2:
            continue
        members = sorted(members, key=lambda member: member["id"])
        linked = {member["id"]: {member["id"]} for member in members}
        for position, left in enumerate(members):
            for right in members[position + 1:]:
                if left["start"] == right["start"] or told_apart(left, right):
                    continue
                joined = linked[left["id"]] | linked[right["id"]]
                for edition_id in joined:
                    linked[edition_id] = joined
        seen = set()
        for member in members:
            ids = sorted(linked[member["id"]])
            if len(ids) < 2 or ids[0] in seen:
                continue
            seen.add(ids[0])
            starts = sorted({edition["start"] for edition in members if edition["id"] in ids})
            audit.add("possible_duplicate", ids[0], all(hidden_of[i] for i in ids), editions=ids, starts=starts)


def check_astar(audit, editions, current_year):
    """A* series that have editions in the data but none this year or next."""
    tables = audit.config["astar_tables"]
    years = defaultdict(set)
    astar = {}
    for edition in editions:
        series = edition.get("series_id")
        if not series or edition.get("parent_id"):
            continue
        years[series].add(edition.get("year"))
        for table in tables:
            if ((edition.get("rankings") or {}).get(table) or {}).get("rank") == "A*":
                astar.setdefault(series, table)
    for series in sorted(astar):
        if not years[series] & {current_year, current_year + 1}:
            latest = max(year for year in years[series] if isinstance(year, int))
            audit.add("astar_missing_recent", series, table=astar[series], latest_year=latest)


def letters(acronym):
    """Letters and digits of an acronym, upper case."""
    return re.sub(r"[^A-Z0-9]", "", (acronym or "").upper())


def best_agreement(names, title, acronym_norm):
    """Best :func:`~pipeline.normalize.dedupe.title_agreement` over several names.

    Parameters
    ----------
    names
        Names of one series (each edition can carry another one).
    title
        Ranking-table title or name of a merged record.
    acronym_norm
        Normalized acronym of the series.

    Returns
    -------
    ``{"status", "score"}``.
    """
    best = {"status": "different", "score": 0.0}
    for name in names:
        found = title_agreement(name, title, acronym_norm)
        found = {"status": found["status"], "score": found["score"] or 0.0}
        if (AGREEMENT_ORDER.index(found["status"]), -found["score"]) < (
                AGREEMENT_ORDER.index(best["status"]), -best["score"]):
            best = found
    return {"status": best["status"], "score": round(best["score"], 2)}


def check_rank_joins(audit, editions, tables):
    """List every rank join and every row withheld for a title that disagrees.

    A join is one series and one ranking-table row. Joins are grouped by row
    title, so the report holds each pair of names once with the tables that
    joined them. A row of a table that has the series acronym but was not
    joined (the matcher found that its title names another event, like the
    International Conference on Advanced and Trusted Computing for the
    communications conference ATC) gives a ``rank_title_mismatch`` warning; a
    join whose names disagree all the same, other than an override that
    someone checked, gives ``rank_join_weak`` unless the acronym spells the
    title. An override that leaves the series unranked although such a row's
    title agrees gives ``rank_override_blocks``: series ids can move to
    another event (``sas`` went from the Sensors Applications Symposium to
    the Static Analysis Symposium), and the override then hides a true rank.
    Rows left out because the matcher could not choose between several
    (``ambiguous``) are listed and give no warning.

    Parameters
    ----------
    audit
        The :class:`Audit`.
    editions
        Edition dicts.
    tables
        Ranking table id to rows, as :func:`pipeline.normalize.ranking.load_tables`
        gives them. Empty when the tables were not read: then rows that were
        not joined cannot be listed.

    Returns
    -------
    A list of ``{series, acronym, names, joins: [{title, joined, tables,
    ranks, match, agreement, score}]}``, by series id. ``match`` is the matcher's for a
    join, and ``withheld``, ``ambiguous`` or ``override`` for a row with the
    series acronym that was not joined.
    """
    series = {}
    for edition in editions:
        series_id = edition.get("series_id")
        if not series_id or edition.get("parent_id"):
            continue
        entry = series.setdefault(series_id, {"acronym": edition.get("acronym"), "names": set(), "rankings": {},
                                              "hidden": True})
        if edition.get("name"):
            entry["names"].add(edition["name"])
        entry["hidden"] = entry["hidden"] and audit.hidden_of.get(edition["id"], False)
        for table, result in (edition.get("rankings") or {}).items():
            if isinstance(result, dict) and (result.get("title") or table not in entry["rankings"]):
                entry["rankings"][table] = result
    report = []
    for series_id in sorted(series):
        entry = series[series_id]
        acronym = normalize_acronym(entry["acronym"])
        names = sorted(entry["names"]) or [entry["acronym"] or ""]
        joins, withheld = {}, {}
        for table in sorted(entry["rankings"]):
            result = entry["rankings"][table]
            if result.get("title"):
                key = (result["title"], result.get("match"))
                joins.setdefault(key, {"tables": [], "ranks": {}})
                joins[key]["tables"].append(table)
                joins[key]["ranks"][table] = result.get("rank")
                continue
            for row in tables.get(table, []):
                if acronym and row["acronym_norm"] == acronym:
                    key = (row["title"], result.get("match") if result.get("match") in ("override", "ambiguous")
                           else "withheld")
                    withheld.setdefault(key, []).append(table)
        listed = []
        for (title, match), item in sorted(joins.items()):
            agreement = best_agreement(names, title, acronym)
            listed.append({"title": title, "joined": True, "tables": item["tables"], "ranks": item["ranks"],
                           "match": match,
                           "agreement": agreement["status"], "score": agreement["score"]})
            if agreement["status"] == "different" and match != "override" and not spells_acronym(acronym, title):
                audit.add("rank_join_weak", series_id, entry["hidden"], name=names[0], title=title,
                          match=match, tables=item["tables"])
        for (title, match), row_tables in sorted(withheld.items()):
            agreement = best_agreement(names, title, acronym)
            listed.append({"title": title, "joined": False, "tables": row_tables, "match": match,
                           "agreement": agreement["status"], "score": agreement["score"]})
            if match == "override" and agreement["status"] in ("same", "subset", "overlap"):
                audit.add("rank_override_blocks", series_id, entry["hidden"], name=names[0], title=title,
                          tables=row_tables)
            elif match == "withheld" and agreement["status"] == "different":
                audit.add("rank_title_mismatch", series_id, entry["hidden"], name=names[0], title=title,
                          tables=row_tables, score=agreement["score"])
        if listed:
            report.append({"series": series_id, "acronym": entry["acronym"], "names": names, "joins": listed})
    return report


def raw_names(raw_dir):
    """Acronym and name of every raw record, by ref (``source:source_id``).

    Parameters
    ----------
    raw_dir
        ``data/raw``.

    Returns
    -------
    A dict from ref to ``(acronym, name)``; the newest snapshot wins.
    """
    from pipeline.normalize.build import load_raw

    records, _ = load_raw(raw_dir)
    names = {}
    for record in sorted(records, key=lambda item: item.get("fetched_at") or ""):
        if record.get("source") and record.get("source_id") is not None:
            names[f"{record['source']}:{record['source_id']}"] = (record.get("acronym"), record.get("name"))
    return names


def check_merges(audit, editions, names):
    """List every edition that merged records of another acronym.

    The records of one edition normally share its acronym. A record with
    another acronym was joined to it because a track, a host conference or
    a ranking table links them (the WWW track of The Web Conference, a
    workshop held at WACV), or because both acronyms spell the same name.
    Each one is listed with both names and their agreement. One whose
    acronym is not a variant of the edition's (``IEEE/ACM CGO`` and ``CGO``,
    ``ICSE-CHASE`` and ``CHASE``, see
    :func:`pipeline.normalize.ranking.related_acronyms`), whose name lacks
    a distinctive word of the edition name and whose acronym does not spell
    that name gives a ``merge_title_mismatch`` warning: ICSIP 2027, "Signal
    and Image Processing", merged into ICBIP 2027, "Biomedical Signal and
    Image Processing". A track that only adds words ("The Web Conference -
    PhD Symposium" in The Web Conference) gives none.

    Parameters
    ----------
    audit
        The :class:`Audit`.
    editions
        Edition dicts.
    names
        Ref to ``(acronym, name)``, see :func:`raw_names`.

    Returns
    -------
    A list of ``{edition, acronym, name, records: [{ref, acronym, name,
    agreement, score, lacks}]}``, by edition id; ``lacks`` only on a
    record that gave a warning.
    """
    report = []
    for edition in sorted(editions, key=lambda item: item["id"]):
        acronym = normalize_acronym(edition.get("acronym"))
        records = []
        for source in edition.get("sources") or []:
            record_acronym, record_name = names.get(source.get("ref"), (None, None))
            record_norm = normalize_acronym(record_acronym)
            if not record_norm or not acronym or letters(record_norm) == letters(acronym):
                continue
            # "TheWebConf" names The Web Conference.
            spelled = CAMEL_RE.sub(" ", record_name or "")
            agreement = best_agreement([edition.get("name") or ""], spelled, acronym)
            records.append({"ref": source["ref"], "acronym": record_acronym, "name": record_name,
                            "agreement": agreement["status"], "score": agreement["score"]})
            if ranking_mod.related_acronyms(acronym, record_norm):
                continue
            lacking = missing_words(edition.get("name") or "", spelled, acronym)
            if lacking and not spells_acronym(record_norm, edition.get("name") or ""):
                records[-1]["lacks"] = lacking
                audit.add("merge_title_mismatch", edition["id"], audit.hidden_of.get(edition["id"], False),
                          name=edition.get("name"), ref=source["ref"], record_acronym=record_acronym,
                          record_name=record_name, lacks=lacking)
        if records:
            report.append({"edition": edition["id"], "acronym": edition.get("acronym"), "name": edition.get("name"),
                           "records": records})
    return report


def run(public_dir, config, current_year, raw_dir=None, ranking_sources=None):
    """Audit one ``data/public`` folder.

    Parameters
    ----------
    public_dir
        Folder with ``index.json`` and ``editions/``.
    config
        Settings from :func:`load_config`.
    current_year
        Year used by the A* check.
    raw_dir
        ``data/raw``, for the names of merged records and the ranking
        tables (``rankings/``). ``None`` leaves the merge list out and lists
        only the rank joins the editions carry.
    ranking_sources
        Entries of ``ranking_sources.yaml``, naming the tables to read.

    Returns
    -------
    The report dict written to ``audit.json``.
    """
    public_dir = Path(public_dir)
    audit = Audit(config)
    index = json.loads((public_dir / "index.json").read_text(encoding="utf-8"))
    index_entries = {entry["id"]: entry for entry in index.get("editions") or []}
    details = {}
    for path in sorted((public_dir / "editions").glob("*.json")):
        try:
            detail = json.loads(path.read_text(encoding="utf-8"))
        except ValueError as error:
            audit.add("index_mismatch", path.stem, problem=f"unreadable detail file: {error}")
            continue
        if detail.get("id") != path.stem:
            audit.add("index_mismatch", path.stem, problem="file name differs from id", detail=detail.get("id"))
        details[path.stem] = detail
    check_index(audit, index_entries, details)

    hidden_flags = set(config["hidden_flags"])
    editions = [details.get(edition_id) or index_entries[edition_id]
                for edition_id in sorted(set(details) | set(index_entries))]
    hidden_of = {}
    for edition in editions:
        audit.flags[edition["id"]] = set(edition.get("flags") or [])
        hidden = bool(hidden_flags & audit.flags[edition["id"]])
        hidden_of[edition["id"]] = hidden
        audit.hidden_of[edition["id"]] = hidden
        start, end = check_dates(audit, edition, hidden)
        check_milestones(audit, edition, hidden, start, end)
        check_values(audit, edition, hidden)
    check_duplicates(audit, editions, hidden_of)
    check_astar(audit, editions, current_year)
    tables = {}
    if raw_dir is not None and ranking_sources:
        tables = ranking_mod.load_tables(Path(raw_dir) / "rankings", ranking_sources)
    rank_joins = check_rank_joins(audit, editions, tables)
    merges = check_merges(audit, editions, raw_names(raw_dir)) if raw_dir is not None else []

    checks = {}
    for check, (severity, description) in CHECKS.items():
        found = audit.findings.get(check, [])
        checks[check] = {
            "severity": severity,
            "description": description,
            "count": len(found),
            "open": sum(1 for item in found if not item.get("hidden") and not item.get("flagged")),
            "items": found,
        }
    errors = sum(item["open"] for item in checks.values() if item["severity"] == "error")
    warnings = sum(item["count"] for item in checks.values() if item["severity"] == "warning")
    return {
        "schema": "cfp.audit/1",
        "data_generated_at": index.get("generated_at"),
        "year": current_year,
        "editions": len(editions),
        "errors": errors,
        "errors_hidden_or_flagged": sum(item["count"] - item["open"] for item in checks.values()
                                        if item["severity"] == "error"),
        "warnings": warnings,
        "max_errors": config["max_errors"],
        "failed": errors > config["max_errors"],
        "rank_joins": {
            "series": len(rank_joins),
            "joins": sum(len(item["tables"]) for entry in rank_joins for item in entry["joins"]
                         if item["joined"]),
            "withheld": sum(len(item["tables"]) for entry in rank_joins for item in entry["joins"]
                            if not item["joined"] and item["match"] == "withheld"),
            "not_joined": sum(len(item["tables"]) for entry in rank_joins for item in entry["joins"]
                              if not item["joined"] and item["match"] != "withheld"),
            "items": rank_joins,
        },
        "merges": {"editions": len(merges), "records": sum(len(entry["records"]) for entry in merges),
                   "items": merges},
        "checks": checks,
    }


def describe(item):
    """One short line for a finding."""
    rest = ", ".join(f"{key}={value}" for key, value in item.items() if key != "id")
    return f"{item['id']} ({rest})" if rest else item["id"]


def summary_text(report, examples):
    """Plain text summary for the console."""
    lines = [f"Audit of {report['editions']} editions: {report['errors']} open errors "
             f"(limit {report['max_errors']}), {report['errors_hidden_or_flagged']} errors on hidden "
             f"or already flagged editions, {report['warnings']} warnings",
             f"Rank joins: {report['rank_joins']['joins']} in {report['rank_joins']['series']} series, "
             f"{report['rank_joins']['withheld']} rows withheld; merges of other acronyms: "
             f"{report['merges']['records']} records in {report['merges']['editions']} editions"]
    for check, item in report["checks"].items():
        if not item["count"]:
            continue
        opened = f" ({item['open']} open)" if item["severity"] == "error" else ""
        lines.append(f"  {item['severity']:7} {check}: {item['count']}{opened}")
        for finding in item["items"][:examples]:
            lines.append(f"            {describe(finding)}")
    return "\n".join(lines)


def summary_markdown(report, examples):
    """Markdown summary for ``$GITHUB_STEP_SUMMARY``."""
    state = "failed" if report["failed"] else "passed"
    lines = [
        "## Data audit",
        "",
        f"{report['editions']} editions. {report['errors']} open errors "
        f"(limit {report['max_errors']}, audit {state}), {report['errors_hidden_or_flagged']} errors on "
        f"hidden or already flagged editions, {report['warnings']} warnings. "
        f"Rank joins: {report['rank_joins']['joins']} in {report['rank_joins']['series']} series, "
        f"{report['rank_joins']['withheld']} rows withheld for a title that disagrees; "
        f"{report['merges']['records']} records of another acronym merged into "
        f"{report['merges']['editions']} editions. "
        "Full list: `data/review/audit.json`.",
        "",
        "| Check | Severity | Count | Open | Examples |",
        "|---|---|---:|---:|---|",
    ]
    for check, item in report["checks"].items():
        sample = "<br>".join(describe(finding).replace("|", "\\|") for finding in item["items"][:examples])
        opened = item["open"] if item["severity"] == "error" else ""
        lines.append(f"| {check} | {item['severity']} | {item['count']} | {opened} | {sample} |")
    return "\n".join(lines) + "\n"


def main(argv=None):
    """Run the audit, write ``audit.json`` and print the summary.

    Returns
    -------
    Exit code 0, or 1 when the errors exceed ``max_errors``.
    """
    parser = argparse.ArgumentParser(description="Audit the published CFP data")
    parser.add_argument("--root", default=str(ROOT), help="repository root")
    parser.add_argument("--public", default=None, help="data/public folder (default: <root>/data/public)")
    parser.add_argument("--config", default=None, help="audit settings (default: <root>/data/taxonomy/audit.yaml)")
    parser.add_argument("--raw", default=None, help="raw data with rankings/ (default: <root>/data/raw)")
    parser.add_argument("--out", default=None, help="report file (default: <root>/data/review/audit.json)")
    parser.add_argument("--year", type=int, default=None, help="current year (default: this year, UTC)")
    args = parser.parse_args(argv)
    root = Path(args.root)
    public = Path(args.public) if args.public else root / "data" / "public"
    config = load_config(args.config or root / "data" / "taxonomy" / "audit.yaml")
    out = Path(args.out) if args.out else root / "data" / "review" / "audit.json"
    if not (public / "index.json").exists():
        print(f"No {public / 'index.json'}, nothing to audit")
        return 0
    raw = Path(args.raw) if args.raw else root / "data" / "raw"
    sources_path = root / "data" / "taxonomy" / "ranking_sources.yaml"
    sources = yaml.safe_load(sources_path.read_text(encoding="utf-8")) if sources_path.exists() else []
    report = run(public, config, args.year or datetime.now(timezone.utc).year,
                 raw if raw.exists() else None, sources or [])
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=1, ensure_ascii=False, sort_keys=False) + "\n", encoding="utf-8")
    print(summary_text(report, config["examples"]))
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        with open(summary_path, "a", encoding="utf-8") as handle:
            handle.write(summary_markdown(report, config["examples"]))
    if os.environ.get("GITHUB_ACTIONS"):
        for check, item in report["checks"].items():
            if item["severity"] == "error" and item["open"]:
                print(f"::warning::Data audit: {item['open']} x {check} ({item['description']})")
    if report["failed"]:
        print(f"::error::Data audit: {report['errors']} open errors, limit {report['max_errors']}",
              file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

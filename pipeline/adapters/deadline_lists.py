"""Read community deadline lists kept on GitHub and write raw records.

Four openly maintained lists are read, each with its own source name:

- ``ccfddl``: https://github.com/ccfddl/ccf-deadlines (MIT), the files
  ``conference/<SUB>/*.yml``, downloaded as one tarball per run.
- ``aideadlines``: https://github.com/huggingface/ai-deadlines (MIT), the
  files ``src/data/conferences/*.yml``, downloaded as one tarball per run.
- ``secdeadlines``: https://github.com/sec-deadlines/sec-deadlines.github.io,
  the file ``_data/conferences.yml``. Its license is not confirmed, so the
  config keeps it disabled until the owner decides.
- ``ieeecalendar``: https://github.com/klb2/conference-calendar (GPL-3.0),
  the files ``data/*.yml``: IEEE conferences of the Communications, Signal
  Processing, Information Theory and Vehicular Technology societies, most of
  which take papers through EDAS. EDAS itself refuses GitHub's runners, so
  this list is how those deadlines reach the weekly sync.

Each edition of each list becomes one ``cfp.raw/1`` record in
``data/raw/<source>/<YYYY-MM-DD>.jsonl``. The lists are aggregators, so the
normalizer treats their dates as tentative. Tarballs are read in memory and
never extracted; only the YAML files of the list are opened. The source YAML
of each edition is kept in the record's ``original`` field, so no copy of the
download is stored.

Usage::

    python -m pipeline.adapters.deadline_lists fetch all
    python -m pipeline.adapters.deadline_lists fetch ccfddl --limit 20
    python -m pipeline.adapters.deadline_lists convert aideadlines ai-deadlines.tar.gz
    python -m pipeline.adapters.deadline_lists convert ieeecalendar conference-calendar.tar.gz
"""

import argparse
import io
import re
import sys
import tarfile
import urllib.parse
from datetime import date, datetime, timezone
from pathlib import Path

import yaml

from pipeline.adapters.http import PoliteClient, milestone, now_iso, raw_record, snapshot_check, write_jsonl

ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = Path(__file__).resolve().parent / "config" / "deadline_lists.yaml"
OUT_ROOT = ROOT / "data" / "raw"
SOURCES = ("ccfddl", "aideadlines", "secdeadlines", "ieeecalendar")
# A list file larger than this is not read: the real files are a few kB.
MAX_FILE_BYTES = 5 * 1024 * 1024

# Category names of the CCF "sub" codes, from the matching table in the
# ccfddl README. conference/types.yml in the tarball is read first when it has
# names; this table is the fallback.
CCF_SUB_NAMES = {
    "DS": "Computer Architecture/Parallel Programming/Storage Technology",
    "NW": "Network System",
    "SC": "Network and System Security",
    "SE": "Software Engineering/Operating System/Programming Language Design",
    "DB": "Database/Data Mining/Information Retrieval",
    "CT": "Computing Theory",
    "CG": "Graphics",
    "AI": "Artificial Intelligence",
    "HI": "Computer-Human Interaction",
    "MX": "Interdiscipline/Mixture/Emerging",
}

# ccfddl timeline keys, in the order they are written, with their type.
CCF_TIMELINE_KEYS = (
    ("abstract_deadline", "abstract"),
    ("deadline", "submission"),
    ("rebuttal_deadline", "rebuttal"),
    ("decision_deadline", "notification"),
)

# ai-deadlines deadline types with a data model type. Other types keep their
# label and get no type.
AI_TYPES = {
    "paper": "submission", "submission": "submission", "abstract": "abstract",
    "notification": "notification", "camera_ready": "camera_ready",
}

# sec-deadlines tags that are not topics: kind of event, rank or list flags.
SEC_KIND_TAGS = {"CONF": "conference", "SHOP": "workshop"}
SEC_RANK_TAGS = {"ASTAR", "TOP4", "CORE-A", "CORE-B", "CORE-C"}
# JRN appears on journal-backed venues (IACR Transactions); OTHERS is a catch-all tag.
SEC_OTHER_TAGS = {"JRN", "OTHERS"}

MONTH = (r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?"
         r"|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)")
# A plain date or range without a year: "May 17-20", "July 5 - 9",
# "March 30-April 2", "September 10-September 11", "December 7".
YEARLESS_RANGE_RE = re.compile(
    rf"^\s*{MONTH}\.?\s+\d{{1,2}}(?:\s*[-–]\s*(?:{MONTH}\.?\s+)?\d{{1,2}})?\s*$", re.I)
YEAR_RE = re.compile(r"(?<!\d)(?:19|20)\d\d(?!\d)")
ROUND_RE = re.compile(r"\b(round|cycle|phase)\s*(\d+|one|two|three|four|i{1,3}|iv)\b"
                      r"|\b(first|second|third|fourth)\s+(round|cycle|phase)\b", re.I)
ROUND_NUMBERS = {"one": 1, "two": 2, "three": 3, "four": 4, "first": 1, "second": 2, "third": 3, "fourth": 4,
                 "i": 1, "ii": 2, "iii": 3, "iv": 4}
# Programmes other than the main papers, named in a deadline label of the
# ai-deadlines list ("Tutorial proposals deadline", "Spotlight Track
# submission deadline", "Paper submission (short papers)"). Checked in
# order; the first match names the track.
AI_PROGRAMS = (
    ("tutorial", "tutorials"), ("workshop", "workshops"), ("doctoral", "doctoral-consortium"),
    ("demo", "demos"), ("industry", "industry"), ("rising star", "rising-stars"), ("award", "awards"),
    ("ai art", "art"), ("art paper", "art"), ("art gallery", "art"), ("student volunteer", "student-volunteers"),
    ("student research", "student-research"), ("poster", "posters"), ("short paper", "short-papers"),
    ("reproducibility", "reproducibility"), ("spotlight", "spotlight"), ("position paper", "position-papers"),
    ("panel", "panels"), ("competition", "competitions"), ("challenge", "challenges"), ("course", "courses"),
    ("talk", "talks"), ("festival", "animation-festival"), ("real-time live", "real-time-live"),
    ("appy hour", "appy-hour"), ("frontiers", "frontiers"), ("emerging technolog", "emerging-technologies"),
    ("immersive", "immersive"), ("resource paper", "resources"), ("late-breaking", "late-breaking"),
    ("late breaking", "late-breaking"), ("findings", "findings"), ("special session", "special-sessions"),
    ("dataset", "datasets"), ("benchmark", "datasets"), ("journal", "journal"), ("proposal", "proposals"),
)
# Programmes that can stand in brackets after a main-track label: other
# words in brackets ("Proceedings and Spotlight", "Revised Papers") keep the
# main track.
AI_BRACKET_PROGRAMS = ("short paper", "industry", "demo", "workshop", "tutorial", "poster", "doctoral")
# Deadlines of the paper process that are no submission, notification or
# camera-ready of their own: they keep their label and get no type.
AI_NOT_A_DEADLINE_RE = re.compile(
    r"supplementar|\bvideo\b|\bforms?\b|conflict|\bupload\b|review deadline|reviews? (?:due|available)"
    r"|rebuttal|author response|feedback|commitment|withdraw|revision|resubmission|registration of reviewers"
    r"|\bbidding\b|revised version",
    re.I)
ETC_GMT_RE = re.compile(r"^\s*Etc/(?:GMT|UTC|UCT|Zulu|Universal)(?:([+-])(\d{1,2}))?\s*$", re.I)


def load_config(path=CONFIG_PATH):
    """Read the source settings.

    Parameters
    ----------
    path
        YAML file with one block per source.

    Returns
    -------
    A dict from source name to its settings.
    """
    with open(path, encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def jsonable(value):
    """Copy of a YAML value that ``json.dumps`` accepts.

    PyYAML reads unquoted dates such as ``2025-02-25`` as ``date`` objects.
    They are written back as ISO text, the way the file has them.

    Parameters
    ----------
    value
        Any value read from YAML.

    Returns
    -------
    The value with dates and times turned into strings.
    """
    if isinstance(value, dict):
        return {str(key): jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [jsonable(item) for item in value]
    if isinstance(value, datetime):
        return value.isoformat(sep=" ")
    if isinstance(value, date):
        return value.isoformat()
    return value


def text(value):
    """A YAML scalar as stripped text.

    Parameters
    ----------
    value
        Scalar from the list.

    Returns
    -------
    The text, or ``None`` when the value is missing or empty.
    """
    if value is None:
        return None
    value = jsonable(value)
    if isinstance(value, (dict, list)):
        return None
    value = re.sub(r"\s+", " ", str(value)).strip()
    return value or None


def as_year(value):
    """Edition year as an int.

    Parameters
    ----------
    value
        Year as the list writes it.

    Returns
    -------
    The year, or ``None`` when it is not a number.
    """
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return None


def zone_text(value):
    """Time zone as the list writes it, with POSIX ``Etc/GMT`` names spelled out.

    In ``Etc/GMT+5`` the sign is inverted (it means five hours behind UTC).
    Such names are rewritten as ``UTC-5`` so that no reader takes the sign at
    face value. Every other name is kept as written.

    Parameters
    ----------
    value
        Zone text such as ``AoE``, ``UTC+8``, ``Etc/GMT+8`` or ``Asia/Seoul``.

    Returns
    -------
    The zone text, or ``None``.
    """
    zone = text(value)
    if not zone:
        return None
    match = ETC_GMT_RE.match(zone)
    if match:
        if not match.group(2) or int(match.group(2)) == 0:
            return "UTC"
        sign = "-" if match.group(1) == "+" else "+"
        return f"UTC{sign}{int(match.group(2))}"
    return zone


def when_with_year(when, year):
    """Add the edition year to a date range written without one.

    Parameters
    ----------
    when
        Date text such as ``May 17-20``.
    year
        Edition year, or ``None``.

    Returns
    -------
    ``May 17-20, 2027`` when the text is a plain range without a year and the
    year is known, otherwise the text unchanged.
    """
    if not when or not year or YEAR_RE.search(when):
        return when
    if YEARLESS_RANGE_RE.match(when):
        return f"{when.strip()}, {year}"
    return when


def slug(value):
    """Lower-case ASCII slug for ids.

    Parameters
    ----------
    value
        Any text.

    Returns
    -------
    Letters and digits joined by single hyphens.
    """
    return re.sub(r"[^a-z0-9]+", "-", str(value or "").lower()).strip("-")


def blob_url(repo, path):
    """GitHub page of a file in a list repository.

    Parameters
    ----------
    repo
        ``owner/name``.
    path
        Path of the file inside the repository.

    Returns
    -------
    The URL ``https://github.com/<repo>/blob/HEAD/<path>``.
    """
    return f"https://github.com/{repo}/blob/HEAD/{path}"


def unique_ids(records):
    """Make ``source_id`` unique inside one source's records.

    A repeated id gets ``-2``, ``-3`` and so on, in file order, so the first
    one keeps its plain id from run to run.

    Parameters
    ----------
    records
        Raw records of one source, changed in place.

    Returns
    -------
    The list of ids that were repeated.
    """
    seen = {}
    repeated = []
    for record in records:
        base = record["source_id"]
        if base in seen:
            seen[base] += 1
            record["source_id"] = f"{base}-{seen[base]}"
            repeated.append(base)
        else:
            seen[base] = 1
    return repeated


def keep_year(year, min_year):
    """Whether an edition is inside the year window.

    Parameters
    ----------
    year
        Edition year or ``None``.
    min_year
        Smallest year kept, or ``None`` to keep every edition.

    Returns
    -------
    True when the edition is kept. Editions without a year are kept so that
    the normalizer's review queue sees them.
    """
    return min_year is None or year is None or year >= min_year


def read_yaml(content, name):
    """Parse one list file.

    The sec-deadlines file has a tab after ``place:`` in one entry, which
    YAML does not allow there. A tab right after a key's colon is read as a
    space; nothing else in the text is changed.

    Parameters
    ----------
    content
        File content as text.
    name
        File name, for error messages.

    Returns
    -------
    The parsed value, or ``None`` with an error printed when the file cannot
    be read.
    """
    try:
        return yaml.safe_load(content)
    except yaml.YAMLError:
        pass
    repaired = re.sub(r"(?m)^(\s*(?:-\s+)?[A-Za-z_][\w-]*:)[ \t]*\t[ \t]*", r"\1 ", content)
    try:
        return yaml.safe_load(repaired)
    except yaml.YAMLError as error:
        print(f"{name}: YAML error, file skipped: {str(error).splitlines()[0]}", file=sys.stderr)
        return None


def read_yaml_blocks(content, name):
    """Parse a top-level YAML list entry by entry, keeping the entries that parse.

    Used when the whole file does not parse, so that one broken entry does
    not lose the others.

    Parameters
    ----------
    content
        File content as text.
    name
        File name, for error messages.

    Returns
    -------
    A tuple ``(entries, skipped)``: parsed dicts and the count of entries
    that could not be read.
    """
    entries, skipped = [], 0
    for block in re.split(r"(?m)^(?=- )", content):
        if not block.lstrip().startswith("- "):
            continue
        value = read_yaml(block, name)
        if isinstance(value, list):
            entries.extend(item for item in value if isinstance(item, dict))
        else:
            skipped += 1
    return entries, skipped


def list_entries(content, name):
    """Entries of a list file, entry by entry when the whole file fails.

    Parameters
    ----------
    content
        File content as text.
    name
        File name, for messages.

    Returns
    -------
    A tuple ``(entries, skipped)``.
    """
    value = read_yaml(content, name)
    if isinstance(value, list):
        return [item for item in value if isinstance(item, dict)], 0
    if value is None and content.strip():
        return read_yaml_blocks(content, name)
    return [], 0


def tar_files(data, folder, suffixes=(".yml", ".yaml")):
    """YAML files under one folder of a GitHub tarball, read in memory.

    Nothing is written to disk. Only regular files whose path, after the
    archive's top folder, starts with ``folder/`` and ends with a YAML suffix
    are read; links, other files and paths with ``..`` are ignored.

    Parameters
    ----------
    data
        The ``.tar.gz`` bytes.
    folder
        Folder inside the repository, such as ``conference``.
    suffixes
        File endings to read.

    Returns
    -------
    A tuple ``(files, commit)``: a dict from repository path to file text,
    and the commit id GitHub writes in the archive header, or ``None``.
    """
    files = {}
    prefix = folder.strip("/") + "/"
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
        commit = (archive.pax_headers or {}).get("comment")
        for member in archive:
            if not member.isfile() or member.size > MAX_FILE_BYTES:
                continue
            parts = member.name.split("/", 1)
            if len(parts) != 2:
                continue
            path = parts[1]
            if ".." in path.split("/") or not path.startswith(prefix) or not path.endswith(suffixes):
                continue
            handle = archive.extractfile(member)
            if handle is None:
                continue
            files[path] = handle.read().decode("utf-8", errors="replace")
    return files, commit


def ccf_sub_names(types_text):
    """Category names of the CCF ``sub`` codes.

    Parameters
    ----------
    types_text
        Content of ``conference/types.yml``, or ``None``.

    Returns
    -------
    A dict from code to English name. Codes the file does not name keep the
    README table's name.
    """
    names = dict(CCF_SUB_NAMES)
    value = read_yaml(types_text, "conference/types.yml") if types_text else None
    rows = []
    if isinstance(value, list):
        rows = value
    elif isinstance(value, dict):
        rows = [dict(item, sub=key) if isinstance(item, dict) else {"sub": key, "name_en": item}
                for key, item in value.items()]
    for row in rows:
        if not isinstance(row, dict) or not text(row.get("sub")):
            continue
        name = text(row.get("name_en")) or text(row.get("name_english")) or text(row.get("en"))
        if not name and text(row.get("name")) and str(row.get("name")).isascii():
            name = text(row.get("name"))
        if name:
            names[text(row.get("sub"))] = name
    return names


def tracks_for(count):
    """Track names for the cycles of an edition.

    Parameters
    ----------
    count
        Number of cycles.

    Returns
    -------
    ``["main"]`` for one cycle, ``["cycle 1", "cycle 2", ...]`` otherwise.
    """
    if count <= 1:
        return ["main"]
    return [f"cycle {number}" for number in range(1, count + 1)]


def ccfddl_records(files, fetched_at, settings, min_year=None, commit=None):
    """Raw records for the ccfddl list.

    Parameters
    ----------
    files
        Dict from repository path to file text, ``conference/<SUB>/*.yml``
        and ``conference/types.yml``.
    fetched_at
        ISO time of the download.
    settings
        The source's config block (``repo``).
    min_year
        Smallest edition year kept, or ``None``.
    commit
        Commit id of the download, or ``None``.

    Returns
    -------
    A tuple ``(records, skipped)``: raw records and the count of entries or
    files that could not be read.
    """
    repo = settings.get("repo", "ccfddl/ccf-deadlines")
    names = ccf_sub_names(files.get("conference/types.yml"))
    records, skipped = [], 0
    for path in sorted(files):
        if not re.match(r"^conference/[^/]+/[^/]+\.ya?ml$", path):
            continue
        entries, bad = list_entries(files[path], path)
        skipped += bad
        for series in entries:
            title = text(series.get("title"))
            sub = text(series.get("sub"))
            rank = series.get("rank") if isinstance(series.get("rank"), dict) else {}
            parent = {key: jsonable(value) for key, value in series.items() if key != "confs"}
            for conf in series.get("confs") or []:
                if not isinstance(conf, dict):
                    skipped += 1
                    continue
                year = as_year(conf.get("year"))
                if not keep_year(year, min_year):
                    continue
                zone = zone_text(conf.get("timezone"))
                timeline = [entry for entry in (conf.get("timeline") or []) if isinstance(entry, dict)]
                milestones = []
                for track, entry in zip(tracks_for(len(timeline)), timeline):
                    comment = text(entry.get("comment"))
                    for key, milestone_type in CCF_TIMELINE_KEYS:
                        at = text(entry.get(key))
                        if not at:
                            continue
                        label = f"{key}: {comment}" if comment else key
                        item = milestone(milestone_type, label, at, track=track, timezone_name=zone)
                        if comment:
                            item["comment"] = comment
                        milestones.append(item)
                source_id = text(conf.get("id")) or slug(f"{title}-{year}")
                records.append(raw_record(
                    "ccfddl", source_id, fetched_at,
                    source_url=blob_url(repo, path),
                    title=f"{title} {year}" if title and year else title,
                    acronym=title,
                    year=year,
                    name=text(series.get("description")),
                    location=text(conf.get("place")),
                    when=when_with_year(text(conf.get("date")), year),
                    homepage=text(conf.get("link")),
                    milestones=milestones,
                    topics=[names.get(sub, sub)] if sub else [],
                    extra={
                        "ranks": {key: text(rank.get(key)) for key in ("ccf", "core", "thcpl") if key in rank},
                        "ccf_sub": sub,
                        "dblp": text(series.get("dblp")),
                        "timezone": zone,
                        "commit": commit,
                        "list": "ccfddl/ccf-deadlines",
                    },
                    original={"series": parent, "edition": jsonable(conf)},
                ))
    return records, skipped


def round_track(label):
    """Track named by a round or cycle number in a deadline label.

    Parameters
    ----------
    label
        Label such as ``Paper submission (Round 2)`` or ``Notification
        (Second Cycle)``.

    Returns
    -------
    ``cycle 2`` for a round or cycle, the name ccfddl uses, ``phase 1`` for
    a review phase, or ``None`` when the label names none.
    """
    match = ROUND_RE.search(label or "")
    if not match:
        return None
    if match.group(1):
        word, number = match.group(1).lower(), match.group(2).lower()
    else:
        word, number = match.group(4).lower(), match.group(3).lower()
    number = ROUND_NUMBERS.get(number) or int(number)
    return f"{'phase' if word == 'phase' else 'cycle'} {number}"


def ai_track_and_type(label, milestone_type):
    """Track and type of one ai-deadlines deadline from its label.

    The list puts every deadline of an edition in one list and types the
    deadlines of tutorials, workshops, awards and other programmes as
    ``submission`` and ``notification`` too. Their label names the
    programme, which becomes the track; a round or cycle in the label names
    a cycle of the main papers.

    Parameters
    ----------
    label
        Deadline label, such as ``Tutorial proposals deadline``.
    milestone_type
        Type from the list's ``type`` field (see ``AI_TYPES``), or ``None``.

    Returns
    -------
    A tuple ``(track, type)``; ``track`` is ``None`` for the main track.
    ``type`` is ``None`` for a step that is no deadline of its own (a video,
    a form, a review or revision step).
    """
    text = (label or "").lower()
    outside = re.sub(r"\([^)]*\)", " ", text)
    inside = " ".join(re.findall(r"\(([^)]*)\)", text))
    # The programme named first in the label ("Demo / Doctoral Consortium
    # paper / ... deadline" is the demos track).
    found = [(outside.find(word), position, name) for position, (word, name) in enumerate(AI_PROGRAMS)
             if word in outside]
    track = min(found)[2] if found else None
    if track is None:
        for word in AI_BRACKET_PROGRAMS:
            if word in inside:
                track = dict(AI_PROGRAMS)[word]
                break
    if track in ("datasets",) and re.search(r"\bpaper", outside) is None and "track" not in outside:
        # "Dataset release" and the like are no programme.
        track = None
    if track is None:
        track = round_track(label)
    if milestone_type in ("submission", "notification", "camera_ready") and AI_NOT_A_DEADLINE_RE.search(outside):
        milestone_type = None
    return track, milestone_type


def is_country(name, index):
    """Whether a name is a country, by the normalizer's own country names.

    Parameters
    ----------
    name
        Name as the list writes it.
    index
        Dict of folded country names, from
        :func:`pipeline.normalize.country.build_country_index`.

    Returns
    -------
    True for a known country name or alias.
    """
    from pipeline.normalize.text import fold
    if not name:
        return False
    folded = fold(name)
    return folded in index or re.sub(r"^the\s+", "", folded) in index


def country_index():
    """Folded country names and aliases used by the normalizer.

    Returns
    -------
    A dict from folded name to ISO alpha-2 code.
    """
    from pipeline.normalize import country
    aliases_path = ROOT / "data" / "taxonomy" / "country_aliases.yaml"
    aliases = {}
    if aliases_path.exists():
        with open(aliases_path, encoding="utf-8") as handle:
            aliases = yaml.safe_load(handle) or {}
    names, _ = country.build_country_index(aliases)
    return names


TRACK_TITLE_RE = re.compile(r"^(?P<acr>[^()]+?)\s*\((?P<track>[^()]*?)\s+track\)\s*$", re.I)


def dates_fit_edition(year, start):
    """Whether an ISO start date belongs to the edition of ``year``.

    A start in that year, or in the December before it, fits. A missing
    year or start cannot be checked and fits.
    """
    match = re.match(r"((?:19|20)\d\d)-(\d\d)", str(start or ""))
    if not year or not match:
        return True
    found, month = int(match.group(1)), int(match.group(2))
    return found == int(year) or (found == int(year) - 1 and month == 12)


def ai_milestones(entry, track=None):
    """Milestones of one ai-deadlines edition.

    Parameters
    ----------
    entry
        The edition's YAML dict.
    track
        Track the whole entry belongs to (``industry`` for ``EMNLP
        (Industry Track)``), or ``None`` for the main track.

    Returns
    -------
    A list of raw milestones. ``paper`` and ``submission`` become
    ``submission``; ``abstract``, ``notification`` and ``camera_ready`` keep
    their type; other types keep the label and get no type. A label that
    names a round (``(Round 2)``) puts the milestone on that round's track.
    """
    zone = zone_text(entry.get("timezone"))
    items = []
    for deadline in entry.get("deadlines") or []:
        if not isinstance(deadline, dict):
            continue
        at = text(deadline.get("date"))
        if not at:
            continue
        raw_type = text(deadline.get("type"))
        label = text(deadline.get("label")) or raw_type
        own_track, milestone_type = ai_track_and_type(label, AI_TYPES.get((raw_type or "").lower()))
        item = milestone(milestone_type, label, at,
                         track=own_track or track or "main",
                         timezone_name=zone_text(deadline.get("timezone")) or zone)
        item["source_type"] = raw_type
        items.append(item)
    # Older entries of the list use single fields instead of a list. When
    # the list form already has that date, the field repeats it.
    listed = {(item["type"], item["at"]) for item in items}
    for key, milestone_type in (("abstract_deadline", "abstract"), ("deadline", "submission")):
        at = text(entry.get(key))
        if at and not isinstance(entry.get(key), (list, dict)) and (milestone_type, at) not in listed:
            items.append(milestone(milestone_type, key, at, track=track or "main", timezone_name=zone))
    return items


def aideadlines_records(files, fetched_at, settings, min_year=None, commit=None, countries=None):
    """Raw records for the ai-deadlines list.

    Parameters
    ----------
    files
        Dict from repository path to file text, ``src/data/conferences/*.yml``.
    fetched_at
        ISO time of the download.
    settings
        The source's config block (``repo``, ``path``).
    min_year
        Smallest edition year kept, or ``None``.
    commit
        Commit id of the download, or ``None``.
    countries
        Folded country names, see :func:`country_index`. Loaded when
        ``None``.

    Returns
    -------
    A tuple ``(records, skipped)``.
    """
    repo = settings.get("repo", "huggingface/ai-deadlines")
    folder = settings.get("path", "src/data/conferences").strip("/")
    countries = country_index() if countries is None else countries
    records, skipped = [], 0
    for path in sorted(files):
        if not path.startswith(folder + "/") or "/" in path[len(folder) + 1:]:
            continue
        entries, bad = list_entries(files[path], path)
        skipped += bad
        for entry in entries:
            year = as_year(entry.get("year"))
            if not keep_year(year, min_year):
                continue
            title = text(entry.get("title"))
            # "EMNLP (Industry Track)" is a track of EMNLP: same edition,
            # its own deadlines. Kept apart, it hid the main EMNLP 2026.
            track = None
            track_match = TRACK_TITLE_RE.match(title or "")
            if track_match:
                title = track_match.group("acr").strip()
                track = re.sub(r"[^a-z0-9]+", "-", track_match.group("track").lower()).strip("-") or None
            city = text(entry.get("city"))
            country_name = text(entry.get("country"))
            # "country" is sometimes a state or region ("Pennsylvania"):
            # such text stays in location only.
            country_field = country_name if is_country(country_name, countries) else None
            location = ", ".join(part for part in (city, country_name) if part) or text(entry.get("venue"))
            tags = [text(tag) for tag in entry.get("tags") or [] if text(tag)]
            source_id = text(entry.get("id")) or slug(f"{title}-{year}")
            start, end = text(entry.get("start")), text(entry.get("end"))
            dropped = None
            if not dates_fit_edition(year, start):
                # The list sometimes keeps the dates of the previous edition
                # (icassp26 with 2025-05-04): the date text is used instead.
                dropped, start, end = {"start": start, "end": end}, None, None
            records.append(raw_record(
                "aideadlines", source_id, fetched_at,
                source_url=blob_url(repo, path),
                title=f"{title} {year}" if title and year else title,
                acronym=title,
                year=year,
                name=text(entry.get("full_name")),
                location=location,
                city=city,
                country=country_field,
                start=start,
                end=end,
                when=when_with_year(text(entry.get("date")), year),
                homepage=text(entry.get("link")),
                milestones=ai_milestones(entry, track),
                topics=tags,
                extra={
                    "rankings": text(entry.get("rankings")),
                    "era_rating": text(entry.get("era_rating")),
                    "hindex": entry.get("hindex"),
                    "note": text(entry.get("note")),
                    "venue": text(entry.get("venue")),
                    "country_as_written": country_name,
                    "timezone": zone_text(entry.get("timezone")),
                    "commit": commit,
                    "list": "huggingface/ai-deadlines",
                    "dates_other_year": dropped,
                },
                original=jsonable(entry),
            ))
    return records, skipped


# ieeecalendar: an entry whose abbreviation ends like this is the workshop
# programme of another entry on the same site ("ICC Workshops", "GC Wkshps").
IEEE_WORKSHOP_PROGRAMME_RE = re.compile(r"\s+(?:workshops?|wkshps?)\s*$", re.I)
# Years written in a site address: "2027.ieeeicassp.org", "eusipco2027.de",
# "mlsp26.ieeesps.org", "camsap25.ig.umons.ac.be", "vtc2027-spring".
URL_YEAR_RE = re.compile(r"(?<!\d)(20\d\d)(?!\d)")
# A paper deadline comes at least this long before its conference, and at
# most this long.
IEEE_MIN_LEAD_DAYS = 42
IEEE_MAX_LEAD_DAYS = 548
# An edition without a deadline is kept only when it starts within this many
# days of the run.
IEEE_DATES_ONLY_DAYS = 400
URL_SHORT_YEAR_RE = re.compile(r"(?<=[a-z])([2-4]\d)(?=[./-]|$)", re.I)


def as_date(value):
    """A YAML date or ISO date text as a ``date``.

    Parameters
    ----------
    value
        ``date`` read by PyYAML, or text such as ``2027-05-30``.

    Returns
    -------
    The date, or ``None`` when the value is not one.
    """
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value).strip())
    except (TypeError, ValueError):
        return None


def site_host(url):
    """Host of a site address without ``www.``, for comparing two entries.

    Parameters
    ----------
    url
        Address such as ``http://www.ieee-wcnc.org/``.

    Returns
    -------
    ``ieee-wcnc.org``, or ``""`` when the address has no host.
    """
    host = urllib.parse.urlsplit(text(url) or "").netloc.lower()
    return host[4:] if host.startswith("www.") else host


def url_year(url):
    """Edition year written in a site address, or ``None`` for a stable site.

    Parameters
    ----------
    url
        Conference address.

    Returns
    -------
    The year as an int (two-digit years read as 20xx), or ``None``.
    """
    value = text(url) or ""
    parts = urllib.parse.urlsplit(value)
    where = f"{parts.netloc}{parts.path}"
    match = URL_YEAR_RE.search(where)
    if match:
        return int(match.group(1))
    match = URL_SHORT_YEAR_RE.search(parts.netloc.split(".")[0] if parts.netloc else "")
    return 2000 + int(match.group(1)) if match else None


def ieee_editions(entry):
    """Editions of one ieeecalendar entry, each with its submission deadline.

    The list keeps one list of conference dates and one list of deadlines per
    series, not paired. A deadline belongs to the first edition that starts
    at least six weeks (:data:`IEEE_MIN_LEAD_DAYS`) after it, and at most 18
    months: ITW's deadline of 2026-10-11 is the call of ITW 2027 in April,
    not of ITW 2026 one month later. When several deadlines fall to one
    edition, the latest is its deadline. Dates whose end lies before their
    start (a typing slip such as ``[2026-09-06, 2025-09-09]``) keep the start
    only.

    Parameters
    ----------
    entry
        One series dict of the list.

    Returns
    -------
    A list of ``(start, end, deadline, earlier)`` in date order, where
    ``deadline`` is a ``date`` or ``None`` and ``earlier`` lists the other
    deadlines given to the same edition, oldest first. Those are kept in the
    record's ``original`` only: the list does not say whether they were
    extended, so they are not read as an earlier date of the deadline.
    """
    spans = []
    for item in entry.get("dates") or []:
        if not isinstance(item, (list, tuple)) or not item:
            continue
        start = as_date(item[0])
        end = as_date(item[1]) if len(item) > 1 else None
        if start is None:
            continue
        if end is not None and end < start:
            end = None
        spans.append((start, end))
    spans.sort()
    deadlines = sorted(day for day in (as_date(value) for value in entry.get("deadline") or []) if day)
    given = {start: [] for start, _ in spans}
    for day in deadlines:
        for start, _ in spans:
            lead = (start - day).days
            if lead >= IEEE_MIN_LEAD_DAYS:
                if lead <= IEEE_MAX_LEAD_DAYS:
                    given[start].append(day)
                break
    return [(start, end, given[start][-1] if given[start] else None, given[start][:-1])
            for start, end in spans]


def ieeecalendar_records(files, fetched_at, settings, min_year=None, commit=None, today=None):
    """Raw records for the klb2 IEEE conference calendar.

    One record per series and conference year. The workshop programme of a
    conference ("ICC Workshops", "GC Wkshps": an entry whose abbreviation
    ends in Workshops on the site of another entry) is not an event of its
    own: its deadline joins that conference's edition on the ``workshops``
    track. The list's ``type`` (flagship, conference, workshop) is the size
    of the event, not its kind, so it goes to ``extra.size`` only.

    An edition with no deadline yet is kept only when it starts within
    :data:`IEEE_DATES_ONLY_DAYS` days of the run.

    A stable address (``https://www.ieee-icc.org/``) shows one edition, so
    it is the homepage of the next edition that has not started yet only. An
    address that names a year is the homepage of that year's edition only.

    Parameters
    ----------
    files
        Dict from repository path to file text, ``data/*.yml``.
    fetched_at
        ISO time of the download.
    settings
        The source's config block (``repo``, ``path``).
    min_year
        Smallest edition year kept, or ``None``.
    commit
        Commit id of the download, or ``None``.
    today
        Date of the run, today in UTC by default.

    Returns
    -------
    A tuple ``(records, skipped)``.
    """
    repo = settings.get("repo", "klb2/conference-calendar")
    folder = settings.get("path", "data").strip("/")
    today = today or datetime.now(timezone.utc).date()
    series, skipped = [], 0
    for path in sorted(files):
        if not path.startswith(folder + "/") or "/" in path[len(folder) + 1:]:
            continue
        entries, bad = list_entries(files[path], path)
        skipped += bad
        for entry in entries:
            abbreviation = text(entry.get("abbreviation"))
            if not abbreviation or not (entry.get("dates") or entry.get("deadline")):
                skipped += 1
                continue
            series.append((path, entry, abbreviation))
    # Main entries by site host, so that a workshop programme finds its
    # conference. Only an entry that is not a programme itself is a parent.
    parents = {}
    for path, entry, abbreviation in series:
        if not IEEE_WORKSHOP_PROGRAMME_RE.search(abbreviation):
            parents.setdefault(site_host(entry.get("url")), []).append(abbreviation)
    records, by_key, programmes = [], {}, []
    for path, entry, abbreviation in series:
        host = site_host(entry.get("url"))
        if IEEE_WORKSHOP_PROGRAMME_RE.search(abbreviation) and len(parents.get(host, [])) == 1:
            programmes.append((path, entry, abbreviation, parents[host][0]))
            continue
        url = text(entry.get("url"))
        written_year = url_year(url)
        editions = ieee_editions(entry)
        next_start = min((start for start, _, _, _ in editions if start >= today), default=None)
        for start, end, deadline, earlier in editions:
            year = start.year
            if not keep_year(year, min_year):
                continue
            if deadline is None and (start - today).days > IEEE_DATES_ONLY_DAYS:
                # Dates booked years ahead (ICASSP 2029) with no call yet
                # would only fill the calendar with bare events.
                continue
            milestones = []
            if deadline:
                milestones.append(milestone("submission", "Paper submission deadline", deadline.isoformat()))
            if written_year is not None:
                homepage = url if written_year == year else None
            else:
                homepage = url if start == next_start else None
            record = raw_record(
                "ieeecalendar", slug(f"{abbreviation}-{year}"), fetched_at,
                source_url=blob_url(repo, path),
                title=f"{abbreviation} {year}",
                acronym=abbreviation,
                year=year,
                name=text(entry.get("name")),
                start=start.isoformat(),
                end=end.isoformat() if end else None,
                homepage=homepage,
                milestones=milestones,
                topics=[text(entry.get("topic"))] if text(entry.get("topic")) else [],
                extra={
                    "organization": text(entry.get("organization")),
                    "size": text(entry.get("type")),
                    "site": url,
                    "commit": commit,
                    "list": "klb2/conference-calendar",
                },
                original={"series": {key: jsonable(value) for key, value in entry.items()
                                     if key not in ("dates", "deadline", "description")},
                          "edition": {"dates": [start.isoformat(), end.isoformat() if end else None],
                                      "deadline": deadline.isoformat() if deadline else None,
                                      "other_deadlines": [day.isoformat() for day in earlier]}},
            )
            records.append(record)
            by_key[(abbreviation, start)] = record
    for path, entry, abbreviation, parent in programmes:
        for start, _end, deadline, earlier in ieee_editions(entry):
            record = by_key.get((parent, start))
            if record is None or deadline is None:
                continue
            record["milestones"].append(milestone(
                "submission", f"{abbreviation}: paper submission deadline", deadline.isoformat(),
                track="workshops"))
            record["original"].setdefault("programmes", []).append(
                {"abbreviation": abbreviation, "source_url": blob_url(repo, path),
                 "deadline": deadline.isoformat()})
    return records, skipped


def sec_source_ids(entries):
    """Stable ids ``<name>-<year>`` for sec-deadlines entries.

    Two entries with the same name and year (two lists call their event
    ``SAC``) get the DBLP key of their series in the id as well.

    Parameters
    ----------
    entries
        Parsed entries in file order.

    Returns
    -------
    A list of ids, one per entry.
    """
    bases = [f"{slug(entry.get('name'))}-{as_year(entry.get('year'))}" for entry in entries]
    counts = {}
    for base in bases:
        counts[base] = counts.get(base, 0) + 1
    ids = []
    for base, entry in zip(bases, entries):
        if counts[base] > 1:
            match = re.search(r"/db/(?:conf|journals)/([^/]+)/", str(entry.get("dblp") or ""))
            if match:
                name, year = base.rsplit("-", 1)
                base = f"{name}-{slug(match.group(1))}-{year}"
        ids.append(base)
    return ids


def secdeadlines_records(content, fetched_at, settings, min_year=None):
    """Raw records for the sec-deadlines list.

    Parameters
    ----------
    content
        Text of ``_data/conferences.yml``.
    fetched_at
        ISO time of the download.
    settings
        The source's config block (``repo``, ``path``).
    min_year
        Smallest edition year kept, or ``None``.

    Returns
    -------
    A tuple ``(records, skipped)``.
    """
    repo = settings.get("repo", "sec-deadlines/sec-deadlines.github.io")
    path = settings.get("path", "_data/conferences.yml")
    entries, skipped = list_entries(content, path)
    records = []
    for entry, source_id in zip(entries, sec_source_ids(entries)):
        year = as_year(entry.get("year"))
        if not keep_year(year, min_year):
            continue
        name = text(entry.get("name"))
        zone = zone_text(entry.get("timezone"))
        deadlines = entry.get("deadline")
        deadlines = deadlines if isinstance(deadlines, list) else [deadlines]
        dated = [text(item) for item in deadlines if text(item) and "%" not in text(item)]
        # "%Y-05-31 23:59" marks a rolling deadline that repeats every year,
        # not a date; it is kept in extra only.
        rolling = [text(item) for item in deadlines if text(item) and "%" in text(item)]
        milestones = [milestone("submission", "deadline", at, track=track, timezone_name=zone)
                      for track, at in zip(tracks_for(len(dated)), dated)]
        tags = [text(tag) for tag in entry.get("tags") or [] if text(tag)]
        kinds = [SEC_KIND_TAGS[tag] for tag in tags if tag in SEC_KIND_TAGS]
        records.append(raw_record(
            "secdeadlines", source_id, fetched_at,
            source_url=blob_url(repo, path),
            title=f"{name} {year}" if name and year else name,
            acronym=name,
            year=year,
            name=text(entry.get("description")),
            kind=kinds[0] if len(set(kinds)) == 1 else None,
            location=text(entry.get("place")),
            when=when_with_year(text(entry.get("date")), year),
            homepage=text(entry.get("link")),
            milestones=milestones,
            topics=[tag for tag in tags if tag not in SEC_KIND_TAGS and tag not in SEC_RANK_TAGS
                    and tag not in SEC_OTHER_TAGS],
            extra={
                "tags": tags,
                "ranks": [tag for tag in tags if tag in SEC_RANK_TAGS],
                "dblp": text(entry.get("dblp")),
                "comment": text(entry.get("comment")),
                "note": text(entry.get("note")),
                "rolling_deadlines": rolling,
                "timezone": zone,
                "list": "sec-deadlines/sec-deadlines.github.io",
            },
            original=jsonable(entry),
        ))
    return records, skipped


def body_bytes(response):
    """Bytes of a download made with :func:`binary_opener`.

    Parameters
    ----------
    response
        :class:`pipeline.adapters.http.Response`.

    Returns
    -------
    The body as bytes.
    """
    return response.text.encode("latin-1")


class _Latin1Headers:
    """Answer headers that make the client decode the body as Latin-1.

    Latin-1 maps every byte to one character, so the text the client returns
    turns back into the exact bytes with ``encode("latin-1")``.
    """

    def __init__(self, headers):
        self.headers = headers

    def get_content_charset(self, failobj=None):
        return "latin-1"

    def items(self):
        return self.headers.items()

    def get(self, name, default=None):
        return self.headers.get(name, default)


class _BinaryAnswer:
    """Wraps a urllib answer so that a binary body survives the client."""

    def __init__(self, answer):
        self.answer = answer
        self.status = answer.status
        self.headers = _Latin1Headers(answer.headers)

    def read(self):
        return self.answer.read()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return self.answer.__exit__(*args)


def is_archive_url(url):
    """Whether a URL is a GitHub tarball download.

    Parameters
    ----------
    url
        Requested address.

    Returns
    -------
    True for ``codeload.github.com/.../tar.gz/...`` and ``.tar.gz`` files.
    """
    return "/tar.gz/" in url or url.endswith((".tar.gz", ".tgz"))


def binary_opener(opener=None):
    """Opener for :class:`PoliteClient` that keeps binary bodies intact.

    The shared client decodes every body as text. Tarballs are binary, so
    this opener tells it to decode them as Latin-1, which loses nothing.
    Robots, delays, cache and retries stay those of the shared client.

    Parameters
    ----------
    opener
        Underlying opener, ``urllib.request.urlopen`` by default.

    Returns
    -------
    A function ``(request, timeout) -> answer``.
    """
    import urllib.request
    base = opener or urllib.request.urlopen

    def open_binary(request, timeout):
        answer = base(request, timeout=timeout)
        if is_archive_url(request.full_url):
            return _BinaryAnswer(answer)
        return answer

    return open_binary


def convert(source, payload, fetched_at, settings, min_year=None):
    """Raw records from one downloaded payload.

    Parameters
    ----------
    source
        ``ccfddl``, ``aideadlines``, ``secdeadlines`` or ``ieeecalendar``.
    payload
        YAML text (or bytes) for ``secdeadlines``, tarball bytes for the
        others.
    fetched_at
        ISO time of the download.
    settings
        The source's config block.
    min_year
        Smallest edition year kept, or ``None``.

    Returns
    -------
    A tuple ``(records, skipped, commit)``.
    """
    if source == "secdeadlines":
        content = payload.decode("utf-8", errors="replace") if isinstance(payload, bytes) else payload
        records, skipped = secdeadlines_records(content, fetched_at, settings, min_year)
        return records, skipped, None
    if source == "ieeecalendar":
        files, commit = tar_files(payload, settings.get("path", "data"))
        records, skipped = ieeecalendar_records(files, fetched_at, settings, min_year, commit)
        return records, skipped, commit
    folder = "conference" if source == "ccfddl" else settings.get("path", "src/data/conferences")
    files, commit = tar_files(payload, folder)
    if source == "ccfddl":
        records, skipped = ccfddl_records(files, fetched_at, settings, min_year, commit)
    else:
        records, skipped = aideadlines_records(files, fetched_at, settings, min_year, commit)
    return records, skipped, commit


def min_year_for(settings, today=None):
    """Smallest edition year kept for a source.

    Parameters
    ----------
    settings
        The source's config block (``min_year_offset``).
    today
        Date of the run, today in UTC by default.

    Returns
    -------
    The year, or ``None`` when the config sets no window.
    """
    offset = settings.get("min_year_offset")
    if offset is None:
        return None
    today = today or datetime.now(timezone.utc).date()
    return today.year + int(offset)


def client_for(settings):
    """Download client for one source.

    The shared client's disk cache reads bodies back as text with newline
    translation, which would change the bytes of a tarball. Tarballs are
    therefore downloaded without the cache (one request per run anyway);
    the YAML file of sec-deadlines uses the cache and its conditional
    requests.

    Parameters
    ----------
    settings
        The source's config block (``url``).

    Returns
    -------
    A :class:`PoliteClient`.
    """
    if is_archive_url(settings["url"]):
        return PoliteClient(cache_dir=None, opener=binary_opener(), timeout=120)
    return PoliteClient(opener=binary_opener())


def fetch_source(source, settings, client, out_root=OUT_ROOT, limit=None):
    """Download one list and write its raw records.

    Parameters
    ----------
    source
        Source name.
    settings
        The source's config block.
    client
        :class:`PoliteClient` built by :func:`client_for`.
    out_root
        Folder that holds ``<source>/<YYYY-MM-DD>.jsonl``.
    limit
        Write at most this many records, for trials.

    Returns
    -------
    A dict with ``status``, ``records``, ``skipped``, ``path`` and ``error``.
    ``path`` is ``None`` when the source did not answer or gave no edition.
    """
    url = settings["url"]
    response = client.get(url)
    result = {"source": source, "url": url, "status": response.status, "records": 0,
              "skipped": 0, "path": None, "error": response.error, "from_cache": response.from_cache}
    if not response.ok:
        return result
    fetched_at = now_iso()
    payload = response.text if source == "secdeadlines" else body_bytes(response)
    try:
        records, skipped, commit = convert(source, payload, fetched_at, settings, min_year_for(settings))
    except (tarfile.TarError, OSError, EOFError) as error:
        result["error"] = f"cannot read the download: {error}"
        result["status"] = "unreadable"
        return result
    if not records:
        # The source answered but nothing could be read: the list's layout
        # probably changed. Nothing is written and the run is reported red.
        result["error"] = f"no editions read ({skipped} unreadable entries); has the list format changed?"
        result["status"] = f"{response.status}, empty"
        return result
    repeated = unique_ids(records)
    if limit:
        records = records[:limit]
    path = Path(out_root) / source / f"{fetched_at[:10]}.jsonl"
    problem = snapshot_check(records, path) if not limit else None
    if problem:
        # Far fewer editions than the last file: the list was probably cut
        # or reshaped. The earlier files stay as they are.
        result["error"] = f"not written, {problem}"
        result["status"] = f"{response.status}, short"
        return result
    write_jsonl(records, path)
    result.update(records=len(records), skipped=skipped, path=str(path), commit=commit, repeated_ids=repeated)
    return result


def run_fetch(names, config, client=None, out_root=OUT_ROOT, limit=None, include_disabled=False):
    """Fetch several sources and print a run log.

    Parameters
    ----------
    names
        Source names, or ``["all"]``.
    config
        Settings from :func:`load_config`.
    client
        Client used for every source; when ``None`` each source gets one
        from :func:`client_for`.
    out_root
        Folder for the JSONL files.
    limit
        Records per source, for trials.
    include_disabled
        Fetch sources the config disables when they are named.

    Returns
    -------
    Process exit code: 0 when every source that ran answered, 1 otherwise.
    """
    if names == ["all"]:
        names = [name for name in SOURCES if name in config]
        explicit = False
    else:
        explicit = True
    failed = False
    clients = []
    for name in names:
        settings = config.get(name)
        if not settings:
            print(f"{name}: unknown source", file=sys.stderr)
            failed = True
            continue
        if not settings.get("enabled", True) and not (explicit and include_disabled):
            print(f"{name}: disabled in {CONFIG_PATH.name}, skipped")
            continue
        source_client = client or client_for(settings)
        clients.append(source_client)
        result = fetch_source(name, settings, source_client, out_root, limit)
        cache = " (from cache)" if result.get("from_cache") else ""
        if result["path"]:
            commit = result.get("commit")
            print(f"{name}: HTTP {result['status']}{cache}, {result['records']} records, "
                  f"{result['skipped']} unreadable entries, commit {commit or 'unknown'} -> {result['path']}")
            if result.get("repeated_ids"):
                print(f"{name}: repeated ids renamed: {', '.join(sorted(set(result['repeated_ids'])))}")
        else:
            failed = True
            print(f"{name}: FAILED, status {result['status']}: {result['error'] or 'no body'} ({result['url']})")
    log = {id(item): item for item in clients}.values()
    counts = {}
    for item in log:
        for status, count in item.summary().items():
            counts[status] = counts.get(status, 0) + count
    print(f"requests: {sum(len(item.log) for item in log)}, status counts: {counts}")
    return 1 if failed else 0


def run_convert(source, path, config, out=None):
    """Convert a local download, for tests and rebuilds.

    Parameters
    ----------
    source
        Source name.
    path
        Tarball or YAML file.
    config
        Settings from :func:`load_config`.
    out
        JSONL file to write, or ``None`` to print the record count only.

    Returns
    -------
    Process exit code.
    """
    settings = config.get(source) or {}
    payload = Path(path).read_bytes()
    records, skipped, commit = convert(source, payload, now_iso(), settings, min_year_for(settings))
    unique_ids(records)
    if out:
        write_jsonl(records, out)
    print(f"{source}: {len(records)} records, {skipped} unreadable entries, commit {commit or 'unknown'}"
          + (f" -> {out}" if out else ""))
    return 0


def main(argv=None):
    """Command line entry point.

    Parameters
    ----------
    argv
        Arguments, defaults to ``sys.argv[1:]``.

    Returns
    -------
    Process exit code.
    """
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    fetch = commands.add_parser("fetch", help="download lists and write data/raw/<source>/<date>.jsonl")
    fetch.add_argument("source", choices=SOURCES + ("all",))
    fetch.add_argument("--limit", type=int, default=None, help="write at most N records per source")
    fetch.add_argument("--include-disabled", action="store_true",
                       help="fetch a source the config disables, when named")
    local = commands.add_parser("convert", help="convert a local tarball or YAML file")
    local.add_argument("source", choices=SOURCES)
    local.add_argument("path")
    local.add_argument("--out", default=None, help="JSONL file to write")
    args = parser.parse_args(argv)
    config = load_config()
    if args.command == "convert":
        return run_convert(args.source, args.path, config, args.out)
    return run_fetch([args.source], config, limit=args.limit, include_disabled=args.include_disabled)


if __name__ == "__main__":
    sys.exit(main())

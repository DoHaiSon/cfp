"""Join series with ranking tables such as ICORE and CORE (section 4.5)."""

import csv
import re
from pathlib import Path

from rapidfuzz import fuzz, process

from . import settle
from .dedupe import event_types, generic_title, same_acronym, same_title, spells_acronym, title_agreement
from .text import fold, normalize_acronym, slugify

TITLE_MATCH = 92
MARGIN = 3

RANK_ALIASES = {
    "a*": "A*", "a": "A", "b": "B", "c": "C",
    "unranked": "Unranked", "not ranked": "Unranked", "": "Unranked",
    "journal published": "Journal Published", "multiconference": "Multiconference",
    "tbr": "TBR", "new": "TBR",
}

# A letter grade with a note in brackets, such as "B (needs review)".
GRADE_WITH_NOTE = re.compile(r"(a\*|a|b|c)\s*\(.*\)")
# "national" in any case followed by anything ("National: China",
# "National(Spain)", "National/Regional"). "nationai" is a typo seen in CORE 2018.
NATIONAL = re.compile(r"nationa[li]")
# "unranked" followed by a reason ("unranked: merged", "unranked: not primarily CS").
# "unranked: NEW" says the series is new and waits for a rank, like "NEW".
UNRANKED_NEW = re.compile(r"unranked\s*:?\s*new")
# "unranked: merged" says the series was folded into another event, not that
# it was judged; SenSys, A* in every CORE table, is listed so in ICORE 2026.
UNRANKED_MERGED = re.compile(r"unranked\s*:?\s*merged.*")

# Labels that say nothing about quality: the series is a multiconference
# umbrella, or it waits for a rank. ``latest_rank`` looks past them.
NON_VERDICT = frozenset({"Multiconference", "TBR", "Merged", ""})


def normalize_rank(rank):
    """Canonical spelling of a rank value.

    The CORE and ICORE tables write the same label in many ways. Labels are
    folded by pattern, not by a list of countries:

    - ``A*``, ``A``, ``B``, ``C`` in any case, also with a note in brackets
      (``B (needs review)`` becomes ``B``).
    - Anything starting with ``national`` (``National: China``,
      ``National:China``, ``National(Spain)``, ``National/Regional``) becomes
      ``National``. The country is dropped: the tables spell it too
      inconsistently to be useful.
    - Anything starting with ``regional`` (``Regional - Baltic``,
      ``Regional:Scandinavia``) becomes ``Regional``.
    - ``Australasian`` with or without a letter (``Australasian B``) becomes
      ``Australasian``.
    - ``unranked`` with any reason becomes ``Unranked``, except
      ``unranked: NEW``, which like ``NEW`` becomes ``TBR``, and
      ``unranked: merged``, which becomes ``Merged`` (not a verdict).
    - ``journal published``, ``Multi-conference`` and ``TBR`` get one spelling:
      ``Journal Published``, ``Multiconference``, ``TBR``.

    Parameters
    ----------
    rank
        Rank as written in the table, for example ``a*`` or ``National: korea``.

    Returns
    -------
    The canonical label, or the value as written (spaces collapsed) for other
    schemes such as Qualis ``A1`` or CORE 2008 ``L``.
    """
    text = " ".join((rank or "").split())
    key = text.lower()
    if key in RANK_ALIASES:
        return RANK_ALIASES[key]
    grade = GRADE_WITH_NOTE.fullmatch(key)
    if grade:
        return RANK_ALIASES[grade.group(1)]
    if NATIONAL.match(key):
        return "National"
    if key.startswith("regional"):
        return "Regional"
    if key.startswith("australas"):
        return "Australasian"
    if UNRANKED_NEW.fullmatch(key):
        return "TBR"
    if UNRANKED_MERGED.fullmatch(key):
        return "Merged"
    if key.startswith("unranked"):
        return "Unranked"
    if key.replace("-", "").replace(" ", "") == "multiconference":
        return "Multiconference"
    return text


def is_verdict(rank):
    """Whether a rank says something about the series' standing.

    Parameters
    ----------
    rank
        Canonical rank from :func:`normalize_rank`, or ``None``.

    Returns
    -------
    False for ``None``, the empty string, ``Multiconference`` and ``TBR``;
    True for every other label, including ``Unranked``, ``National``,
    ``Regional``, ``Australasian`` and ``Journal Published``.
    """
    return rank is not None and rank not in NON_VERDICT


def load_table(path):
    """Read one ranking CSV.

    Two layouts are accepted: a header row with ``title``, ``acronym`` and
    ``rank`` columns in any case, or the CORE portal export without a header
    whose columns are id, title, acronym, source, rank and so on.

    Parameters
    ----------
    path
        Path to ``data/raw/rankings/<source>.csv``.

    Returns
    -------
    A list of dicts with ``title``, ``acronym``, ``acronym_norm``, ``rank``
    and ``for_codes``: the Field of Research codes of the row, as written
    (``4603``, ``0801``, ``46``, ``CSE``), primary first. A header table
    gives them in columns named ``for``, ``for1``, ``primary for`` and the
    like; the CORE export has them in the three columns after the has-data
    flag.
    """
    rows = []
    with open(path, encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle)
        first_row = next(reader, None)
        if first_row is None:
            return rows
        lowered = [cell.strip().lower() for cell in first_row]
        if "title" in lowered and "rank" in lowered:
            title_at, rank_at = lowered.index("title"), lowered.index("rank")
            acronym_at = lowered.index("acronym") if "acronym" in lowered else None
            # Field of Research columns: for, for1, primary for, for code and the like.
            for_at = [index for index, cell in enumerate(lowered)
                      if re.match(r"^(?:primary |secondary |third )?for(?: ?code)?(?: ?\d)?$", cell)]
            body = reader
        else:
            title_at, acronym_at, rank_at = 1, 2, 4
            for_at = [6, 7, 8]
            body = [first_row] + list(reader)
        for row in body:
            if len(row) <= max(title_at, rank_at):
                continue
            acronym = row[acronym_at].strip() if acronym_at is not None and len(row) > acronym_at else ""
            rows.append({
                "title": row[title_at].strip(),
                "acronym": acronym,
                "acronym_norm": normalize_acronym(acronym),
                "rank": normalize_rank(row[rank_at]),
                "for_codes": [row[index].strip() for index in for_at if index < len(row) and row[index].strip()],
            })
    return rows


def load_tables(folder, sources):
    """Read every ranking table listed in ``ranking_sources.yaml``.

    Parameters
    ----------
    folder
        Folder holding ``<source>.csv`` files.
    sources
        List of source dicts with ``id``.

    Returns
    -------
    A dict from source id to its rows. Sources without a file are left out.
    """
    tables = {}
    for source in sources:
        path = Path(folder) / f"{source['id']}.csv"
        if path.exists():
            tables[source["id"]] = load_table(path)
    return tables


def related_acronyms(left, right):
    """Whether a series acronym and a table row's acronym may name one event.

    They may when either is missing, when they spell the same letters
    (``S&P`` and ``SP``), when they are the same once the words that
    sources add are taken off (:func:`~pipeline.normalize.dedupe.same_acronym`:
    ``IEEE/ACM CGO`` and ``CGO``), or when one starts or ends with the other
    and that one has three letters or more (``ICSE-CHASE`` and ``CHASE``,
    ``CORIA-TALN`` and ``CORIA``).

    Parameters
    ----------
    left, right
        Normalized acronyms.

    Returns
    -------
    A bool.
    """
    if not left or not right or same_acronym(left, right):
        return True
    left, right = re.sub(r"[^A-Z0-9]", "", left.upper()), re.sub(r"[^A-Z0-9]", "", right.upper())
    if left == right:
        return True
    short, long_ = sorted((left, right), key=len)
    return len(short) >= 3 and (long_.startswith(short) or long_.endswith(short))


def title_check(acronym_norm, name, row, strict=False):
    """Whether a ranking row's title confirms the series it is joined to.

    Parameters
    ----------
    acronym_norm
        Normalized acronym of the series.
    name
        Full name of the series' edition.
    row
        Ranking-table row.
    strict
        True for a series that shares its acronym with another series (see
        :func:`match_series`): a name or title with no distinctive words
        then confirms nothing.

    Returns
    -------
    A dict with ``ok``, ``status`` and ``score`` from
    :func:`~pipeline.normalize.dedupe.title_agreement`. When the acronyms
    agree (:func:`related_acronyms`), the title must hold the series' words
    or the other way round, or each most of the other's; a name with no
    distinctive words ("Interspeech") is taken on the acronym unless
    ``strict``. When they do not agree, the row stands for the series only
    when the series' acronym spells the row's title
    (:func:`~pipeline.normalize.dedupe.spells_acronym`: ``ISCAS`` and
    CORE 2008's ``CIRSYS`` "International Symposium on Circuits and
    Systems") and the two hold the same distinctive words.

    Unless the acronyms are alike (:func:`alike_acronyms`), two more things
    count against a row: a name or title with only field words
    (:func:`~pipeline.normalize.dedupe.generic_title`: CICAI's "CAAI
    International Conference on Artificial Intelligence" and the generic
    ``IC-AI`` row), and names that say they are different kinds of event
    (:func:`~pipeline.normalize.dedupe.event_types`: ITA's "International
    Congress on Information, Technology and Applications" and ICITA's
    "International Conference on Information Technology and
    Applications"). Such a check carries a ``reason``.
    """
    agreement = title_agreement(name, row["title"], acronym_norm)
    status = agreement["status"]
    if related_acronyms(acronym_norm, row["acronym_norm"]):
        ok = status in ("same", "subset", "overlap") or (status == "acronym_only" and not strict)
    else:
        ok = status == "same" and spells_acronym(acronym_norm, row["title"])
    check = {"ok": ok, "status": status, "score": agreement["score"]}
    if ok and not alike_acronyms(acronym_norm, row["acronym_norm"]):
        if generic_title(row["title"], acronym_norm) or generic_title(name, acronym_norm):
            check.update(ok=False, reason="the title holds only field words and the acronyms differ")
        else:
            ours, theirs = event_types(name), event_types(row["title"])
            if ours and theirs and not ours & theirs:
                check.update(ok=False, reason="the titles name different kinds of event and the acronyms differ")
    return check


def alike_acronyms(left, right):
    """Whether two acronyms are the same event's, not only related.

    Stricter than :func:`related_acronyms`: both must be given and be the
    same once the words that sources add are taken off, or spell the same
    letters. ``ITA`` and ``ICITA`` are related (one ends with the other) but
    not alike, and neither are a missing acronym and any other.

    Parameters
    ----------
    left, right
        Normalized acronyms.

    Returns
    -------
    A bool.
    """
    if not left or not right:
        return False
    if same_acronym(left, right):
        return True
    return re.sub(r"[^A-Z0-9]", "", left.upper()) == re.sub(r"[^A-Z0-9]", "", right.upper())


def _candidate(row, score, check=None):
    found = {"title": row["title"], "acronym": row["acronym"], "rank": row["rank"], "score": score}
    if check is not None:
        found["agreement"] = check["status"]
        if check.get("reason"):
            found["reason"] = check["reason"]
    return found


_TABLE_INDEX = {}


def table_index(rows):
    """Rows of one table by acronym, and their folded titles, built once.

    :func:`rank_series` asks each table for every series, often several
    times; scanning and folding the whole table each time made the ranking
    join most of the normalize run.

    Parameters
    ----------
    rows
        Rows of one ranking table.

    Returns
    -------
    A tuple ``(by_acronym, folded_titles)``: a dict from normalized acronym
    to the rows that carry it, in table order, and the folded title of each
    row, in table order.
    """
    cached = _TABLE_INDEX.get(id(rows))
    if cached is not None and cached[0] is rows and cached[1] == len(rows):
        return cached[2]
    by_acronym = {}
    for row in rows:
        if row["acronym_norm"]:
            by_acronym.setdefault(row["acronym_norm"], []).append(row)
    index = (by_acronym, [fold(row["title"]) for row in rows])
    # The rows are kept with the index, so their id is not reused while it
    # is cached.
    _TABLE_INDEX[id(rows)] = (rows, len(rows), index)
    return index


def match_series(acronym_norm, name, rows, override=None, strict=False):
    """Find the ranking row of one series in one table.

    A row is joined only when the acronym and the full title both agree
    (:func:`title_check`). A row with the series' acronym whose title names
    another event, such as CORE's ATC "International Conference on Advanced
    and Trusted Computing" for the "International Conference on Advanced
    Technologies for Communications", gives no rank; the result keeps it in
    ``rejected`` so that the audit can list it.

    Parameters
    ----------
    acronym_norm
        Normalized acronym of the series.
    name
        Full name of the series' latest edition.
    rows
        Rows of one ranking table.
    override
        Reviewer decision for this table: ``"none"``, or a dict with
        ``acronym`` and/or ``title`` pointing at a row, or with ``rank`` to set
        the rank directly.
    strict
        True for a series that shares its acronym with another series and
        does not keep the plain acronym as its id: a lone row with that
        acronym then counts only when its title matches the name on
        distinctive words, never on the acronym alone.

    Returns
    -------
    A dict with ``rank``, ``match`` (``exact_acronym``, ``fuzzy_title``,
    ``override``, ``ambiguous`` or ``none``), ``title`` of the matched row,
    ``score``, ``agreement`` (how the titles agree, see
    :func:`~pipeline.normalize.dedupe.title_agreement`), ``candidates`` (for
    the review queue) and ``rejected`` (rows with the acronym whose title
    disagrees).
    """
    if override is not None:
        if override == "none" or override is False:
            return {"rank": None, "match": "override", "title": None, "score": None, "candidates": []}
        if isinstance(override, dict) and override.get("rank"):
            return {"rank": normalize_rank(override["rank"]), "match": "override",
                    "title": override.get("title"), "score": None, "candidates": []}
        if isinstance(override, dict):
            for row in rows:
                if override.get("acronym") and normalize_acronym(override["acronym"]) != row["acronym_norm"]:
                    continue
                if override.get("title") and fold(override["title"]) != fold(row["title"]):
                    continue
                return {"rank": row["rank"], "match": "override", "title": row["title"], "score": None, "candidates": []}
    folded_name = fold(name)
    by_acronym, folded_titles = table_index(rows)
    same_acronym_rows = list(by_acronym.get(acronym_norm, ())) if acronym_norm else []
    if same_acronym_rows:
        checks = [(row, title_check(acronym_norm, name, row, strict)) for row in same_acronym_rows]
        rejected = [_candidate(row, round(check["score"] * 100) if check["score"] is not None else None, check)
                    for row, check in checks if not check["ok"]][:5]
        # One event listed under one title more than once (MSAR's field
        # ratings, rows copied twice) is one row (settle.collapse_rows).
        agreeing = [(row, check) for row, check, _ in settle.collapse_rows(
            [(row, check) for row, check in checks if check["ok"]])]
        if not agreeing:
            reason = ("the acronym matches but the title names another event" if folded_name
                      else "several rows share the acronym and the edition has no name to compare")
            if not folded_name and len(same_acronym_rows) > 1:
                return {"rank": None, "match": "ambiguous", "title": None, "score": None,
                        "candidates": [_candidate(row, None) for row in same_acronym_rows[:5]], "reason": reason}
            return {"rank": None, "match": "none", "title": None, "score": rejected[0]["score"] if rejected else None,
                    "candidates": [], "rejected": rejected, "reason": reason}
        if len(agreeing) == 1:
            row, check = agreeing[0]
            score = fuzz.token_set_ratio(folded_name, fold(row["title"])) if folded_name else 100
            match = "exact_acronym" if len(same_acronym_rows) == 1 else "fuzzy_title"
            return {"rank": row["rank"], "match": match, "title": row["title"], "score": score,
                    "agreement": check["status"], "candidates": [], "rejected": rejected}
        if not folded_name:
            return {"rank": None, "match": "ambiguous", "title": None, "score": None,
                    "candidates": [_candidate(row, None) for row, _ in agreeing[:5]],
                    "reason": "several rows share the acronym and the edition has no name to compare"}
        # Among rows that share the acronym, a lenient score is enough.
        scored = sorted(((fuzz.token_set_ratio(folded_name, fold(row["title"])), index, row, check)
                         for index, (row, check) in enumerate(agreeing)), key=lambda item: (-item[0], item[1]))
        if scored[0][0] >= TITLE_MATCH and len(scored) > 1 and scored[0][0] - scored[1][0] < MARGIN:
            tied = [(score, row, check) for score, _, row, check in scored if scored[0][0] - score < MARGIN]
            settled = settle.break_tie(name, acronym_norm, tied)
            if settled:
                score, row, check, how = settled
                return {"rank": row["rank"], "match": "fuzzy_title", "title": row["title"], "score": score,
                        "agreement": check["status"], "candidates": [], "rejected": rejected, "tie_break": how}
        if scored[0][0] < TITLE_MATCH or (len(scored) > 1 and scored[0][0] - scored[1][0] < MARGIN):
            reason = ("several rows share the acronym and no title is close enough" if scored[0][0] < TITLE_MATCH
                      else "two rows are almost equally close")
            return {"rank": None, "match": "ambiguous", "title": None, "score": scored[0][0],
                    "candidates": [_candidate(row, score, check) for score, _, row, check in scored[:5]],
                    "reason": reason}
        score, _, row, check = scored[0]
        return {"rank": row["rank"], "match": "fuzzy_title", "title": row["title"], "score": score,
                "agreement": check["status"], "candidates": [], "rejected": rejected}
    if not folded_name:
        return {"rank": None, "match": "none", "title": None, "score": None, "candidates": []}
    # Without the acronym, extra words must count against a row, or a short
    # generic title such as "International Conference on Artificial
    # Intelligence" would match every longer name that contains it.
    # Only rows that reach TITLE_MATCH can be kept, so the others are not
    # sorted; ties go to the later row, as they always have.
    found = process.extract(folded_name, folded_titles, scorer=fuzz.token_sort_ratio,
                            score_cutoff=TITLE_MATCH, limit=None)
    scored = sorted(((score, index) for _, score, index in found), reverse=True)
    scored = [(score, rows[index]) for score, index in scored[:5]]
    checked = [(score, row, title_check(acronym_norm, name, row, strict)) for score, row in scored]
    passing = [(score, row, check) for score, row, check in checked if check["ok"]]
    rejected = [_candidate(row, score, check) for score, row, check in checked if not check["ok"]]
    if not passing:
        return {"rank": None, "match": "none", "title": None, "score": scored[0][0] if scored else None,
                "candidates": [], "rejected": rejected}
    if len(passing) > 1 and passing[0][0] - passing[1][0] < MARGIN:
        # Without the acronym only rows that give the same rank are settled
        # (CORE's "AI" and "AusAI" for AJCAI): the rank does not depend on
        # the choice, while rows with other ranks may be two events.
        tied = [item for item in passing if passing[0][0] - item[0] < MARGIN]
        settled = settle.break_tie(name, acronym_norm, tied)
        if settled and settled[3] == "same_rank":
            score, row, check, how = settled
            return {"rank": row["rank"], "match": "fuzzy_title", "title": row["title"], "score": score,
                    "agreement": check["status"], "candidates": [], "rejected": rejected, "tie_break": how}
        return {"rank": None, "match": "ambiguous", "title": None, "score": passing[0][0],
                "candidates": [_candidate(row, score, check) for score, row, check in passing],
                "reason": "two rows are almost equally close"}
    best_score, best, check = passing[0]
    return {"rank": best["rank"], "match": "fuzzy_title", "title": best["title"], "score": best_score,
            "agreement": check["status"], "candidates": [], "rejected": rejected}


def rank_series(series_list, tables, sources, overrides):
    """Ranks of every series in every table.

    Parameters
    ----------
    series_list
        List of dicts with ``id``, ``acronym_norm``, ``name`` (the newest
        edition's) and optionally ``names``, the names of all editions,
        newest first. When the newest name finds no row in a table, the
        older names are tried in turn.
    tables
        Output of :func:`load_tables`.
    sources
        Ranking sources in order of preference for ``rank_latest``.
    overrides
        Dict from series id to a dict from table id to an override.

    Returns
    -------
    A dict from series id to a dict from table id to a match result.
    """
    sharing = {}
    for series in series_list:
        sharing[series["acronym_norm"]] = sharing.get(series["acronym_norm"], 0) + 1
    result = {}
    for series in series_list:
        strict = sharing[series["acronym_norm"]] > 1 and series["id"] != slugify(series["acronym_norm"] or "")
        per_table = {}
        for source in sources:
            rows = tables.get(source["id"])
            if rows is None:
                continue
            override = overrides.get(series["id"], {}).get(source["id"])
            result_here = match_series(series["acronym_norm"], series["name"], rows, override, strict)
            if override is None and result_here["match"] in ("none", "ambiguous"):
                # A renamed series ("International World Wide Web Conference",
                # now "The Web Conference") is found by an older edition's name.
                for other in series.get("names") or []:
                    if other == series["name"]:
                        continue
                    found = match_series(series["acronym_norm"], other, rows, None, strict)
                    if found["match"] in ("exact_acronym", "fuzzy_title"):
                        result_here = found
                        break
            per_table[source["id"]] = result_here
        result[series["id"]] = per_table
    return result


def latest_rank(per_table, sources):
    """The ``rank_latest`` value of section 3.1.

    Sources marked ``latest`` are walked in the order of
    ``ranking_sources.yaml``, newest table first. The first one whose matched
    row carries a verdict (see :func:`is_verdict`) gives the value. A match
    whose label is not a verdict, such as ICASSP listed as ``Multiconference``
    in ICORE 2026, is passed over for the next older table that ranks the
    series (``B`` in CORE 2023). ``source`` always names the table the rank
    came from.

    When no table has a verdict, the first matched table is used even though
    its label is not a verdict. When none matched, the first available source
    is reported with ``match`` ``none`` or ``ambiguous``.

    Parameters
    ----------
    per_table
        Results of :func:`rank_series` for one series.
    sources
        Ranking sources in order of preference, only those marked
        ``latest: true`` are used.

    Returns
    -------
    A dict with ``source``, ``rank`` and ``match``, or ``None`` when no
    ranking table is loaded.
    """
    candidates = [source for source in sources if source.get("latest") and source["id"] in per_table]
    matched = [(source["id"], per_table[source["id"]]) for source in candidates
               if per_table[source["id"]]["match"] in ("exact_acronym", "fuzzy_title", "override")
               and per_table[source["id"]]["rank"]]
    chosen = next(((source_id, result) for source_id, result in matched if is_verdict(result["rank"])),
                  matched[0] if matched else None)
    if chosen:
        source_id, result = chosen
        return {"source": source_id, "rank": result["rank"], "match": result["match"]}
    if not candidates:
        return None
    first_source = candidates[0]["id"]
    result = per_table[first_source]
    match = "ambiguous" if any(per_table[s["id"]]["match"] == "ambiguous" for s in candidates) else result["match"]
    return {"source": first_source, "rank": None, "match": match}


def in_table(acronym_norm, rows):
    """Whether an acronym appears in a ranking table at all.

    Parameters
    ----------
    acronym_norm
        Normalized acronym.
    rows
        Table rows.

    Returns
    -------
    True when at least one row has this acronym.
    """
    return bool(acronym_norm) and any(row["acronym_norm"] == acronym_norm for row in rows)


"""Join series with ranking tables such as ICORE and CORE (section 4.5)."""

import csv
import re
from pathlib import Path

from rapidfuzz import fuzz

from .dedupe import same_series_name
from .text import fold, normalize_acronym, slugify

TITLE_MATCH = 92
MARGIN = 3
# A unique acronym match whose title has almost nothing in common with the
# series name is not trusted. ICCA, for example, names several unrelated series.
ACRONYM_SANITY = 60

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


def match_series(acronym_norm, name, rows, override=None, strict=False):
    """Find the ranking row of one series in one table.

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
        does not keep the plain acronym as its id: the acronym alone then
        does not say which row is its own, so a lone row with that acronym
        counts only when its title matches the name on distinctive words
        (:func:`~pipeline.normalize.dedupe.same_series_name`).

    Returns
    -------
    A dict with ``rank``, ``match`` (``exact_acronym``, ``fuzzy_title``,
    ``override``, ``ambiguous`` or ``none``), ``title`` of the matched row,
    ``score`` and ``candidates`` (for the review queue).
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
    same_acronym = [row for row in rows if acronym_norm and row["acronym_norm"] == acronym_norm]
    if len(same_acronym) == 1:
        row = same_acronym[0]
        score = fuzz.token_set_ratio(folded_name, fold(row["title"])) if folded_name else 100
        trusted = same_series_name(name, row["title"], acronym_norm) if strict else score >= ACRONYM_SANITY
        if trusted:
            return {"rank": row["rank"], "match": "exact_acronym", "title": row["title"], "score": score, "candidates": []}
        return {"rank": None, "match": "ambiguous", "title": None, "score": score,
                "candidates": [{"title": row["title"], "acronym": row["acronym"], "rank": row["rank"], "score": score}],
                "reason": "the acronym matches but the titles are very different"}
    pool = same_acronym if same_acronym else rows
    if not folded_name:
        if same_acronym:
            return {"rank": None, "match": "ambiguous", "title": None, "score": None,
                    "candidates": [{"title": row["title"], "acronym": row["acronym"], "rank": row["rank"], "score": None}
                                   for row in same_acronym[:5]],
                    "reason": "several rows share the acronym and the edition has no name to compare"}
        return {"rank": None, "match": "none", "title": None, "score": None, "candidates": []}
    # When the acronym agrees, a lenient score is enough. Without it, extra
    # words must count against a row, or a short generic title such as
    # "International Conference on Artificial Intelligence" would match every
    # longer name that contains it.
    score_of = fuzz.token_set_ratio if same_acronym else fuzz.token_sort_ratio
    scored = sorted(((score_of(folded_name, fold(row["title"])), index)
                     for index, row in enumerate(pool)), reverse=True)
    scored = [(score, pool[index]) for score, index in scored[:5]]
    if not scored or scored[0][0] < TITLE_MATCH:
        if same_acronym:
            return {"rank": None, "match": "ambiguous", "title": None, "score": scored[0][0] if scored else None,
                    "candidates": [{"title": row["title"], "acronym": row["acronym"], "rank": row["rank"], "score": score}
                                   for score, row in scored],
                    "reason": "several rows share the acronym and no title is close enough"}
        return {"rank": None, "match": "none", "title": None, "score": scored[0][0] if scored else None, "candidates": []}
    if len(scored) > 1 and scored[0][0] - scored[1][0] < MARGIN and scored[1][0] >= TITLE_MATCH:
        return {"rank": None, "match": "ambiguous", "title": None, "score": scored[0][0],
                "candidates": [{"title": row["title"], "acronym": row["acronym"], "rank": row["rank"], "score": score}
                               for score, row in scored if score >= TITLE_MATCH],
                "reason": "two rows are almost equally close"}
    best_score, best = scored[0]
    return {"rank": best["rank"], "match": "fuzzy_title", "title": best["title"], "score": best_score, "candidates": []}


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


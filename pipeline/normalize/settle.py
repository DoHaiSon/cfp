"""Settle in code the cases that used to wait in the review queue.

The review queue (issue #1) asked a person to decide pairs and rows that the
rules here decide the same way every year, so the weekly run needs nobody:

- two records that share only their event site, or only their acronym and
  year while one of them is a workshop, challenge or other satellite of the
  event, are two events (:func:`one_signal`);
- ranking rows that tie for a series are the same event listed more than
  once, or are told apart by the full name (:func:`collapse_rows`,
  :func:`break_tie`);
- a name that names several publishers ("IEEE/ACM") keeps them all
  (:func:`publisher_labels`);
- a series is listed in a ranking table only when a row with its acronym
  does not name another event (:func:`listed_in`), which is what the ICORE
  join metric counts.
"""

import re

from rapidfuzz import fuzz

from .text import YEAR_RE, fold

# Words that say a record is a satellite of an event rather than the event:
# a workshop, challenge, tutorial or track held at it ("SynthOCT Challenge
# 2026" at MICCAI, "2nd Streaming Continual Learning AAAI Bridge 2027").
SATELLITE_RE = re.compile(
    r"\b(?:workshops?|challenges?|competitions?|bridges?|tutorials?|hackathons?|doctoral consortium|"
    r"student research|shared tasks?|demos?|demonstrations?|satellite|summer school|poster track|"
    r"artifact evaluation)\b")
# Below this score the names of a satellite and of the other record have
# little in common. A series that one source calls a workshop and another a
# conference keeps most of its words in both names and stays reported.
SATELLITE_NAME_MATCH = 70
URL_RE = re.compile(r"^\s*(?:https?://|www\.)", re.I)
ORDINAL_RE = re.compile(r"\b\d+(?:st|nd|rd|th)\b")
NUMBER_RE = re.compile(r"^\d+(?:\.\d+)?$")
# Two titles closer than this, by the strict whole-string score, do not
# tell their rows apart.
NAME_MARGIN = 3


def readable_name(name):
    """Whether a record gives a name that can be compared with another.

    Parameters
    ----------
    name
        Full name of a record.

    Returns
    -------
    ``False`` for no name and for a web address given as the name
    (``https://saiconference.com/IntelliSys``).
    """
    return bool(name and name.strip() and not URL_RE.match(name))


def _plain(name):
    text = fold(name or "")
    text = YEAR_RE.sub(" ", text)
    text = ORDINAL_RE.sub(" ", text)
    return " ".join(re.findall(r"[a-z]+", text))


def is_satellite(item):
    """Whether a record is a satellite of an event, not the event itself.

    Parameters
    ----------
    item
        Candidate record.

    Returns
    -------
    ``True`` when the record names a track other than ``main``, is a track
    of another venue (``track_of``), or its name says it is a workshop,
    challenge, tutorial, bridge and the like (``SATELLITE_RE``).
    """
    if item.get("track_of"):
        return True
    if str(item.get("track_raw") or "main").strip().lower() != "main":
        return True
    return bool(SATELLITE_RE.search(fold(item.get("name") or "")))


def one_signal(left, right, shared, acronyms_agree):
    """Whether two records that share one signal are two events.

    Two cases are settled without a person:

    - Only the event site (``host``). Organisers that run many events from
      one site (SAI's Computing, IntelliSys, FTC and CVC; the 25th ICBM,
      IGAED, ICABT and ICDMT on one site) share it, and so do a conference
      and its workshops. The site alone is never enough: the pair is two
      events when both give a name (their names did not match, or the pair
      would share the ``name`` signal too) or both give acronyms that do not
      name the same event.
    - Only the acronym and year (``acronym_year``), when one record is a
      satellite of the event (:func:`is_satellite`: "SynthOCT Challenge
      2026" and MICCAI, "International FrameNet Workshop 2027" and EACL) and
      the two names have little in common.

    Parameters
    ----------
    left, right
        Representative candidates of the two groups.
    shared
        Signals the two share (:func:`~pipeline.normalize.dedupe.signals`).
    acronyms_agree
        Whether the two acronyms name the same event
        (:func:`~pipeline.normalize.dedupe.same_acronym`; a missing acronym
        agrees).

    Returns
    -------
    ``"different"`` or ``None`` (not settled here).
    """
    if shared == ["host"]:
        both_named = readable_name(left.get("name")) and readable_name(right.get("name"))
        both_acronyms = bool(left.get("acronym_norm") and right.get("acronym_norm"))
        if both_named or (both_acronyms and not acronyms_agree):
            return "different"
        return None
    if shared == ["acronym_year"]:
        if not (is_satellite(left) or is_satellite(right)):
            return None
        if not (readable_name(left.get("name")) and readable_name(right.get("name"))):
            return None
        score = fuzz.token_sort_ratio(_plain(left["name"]), _plain(right["name"]))
        if score < SATELLITE_NAME_MATCH:
            return "different"
    return None


def numeric_rank(rank):
    """A rank that is a number, such as an MSAR field rating, as a float.

    Parameters
    ----------
    rank
        Canonical rank.

    Returns
    -------
    The number, or ``None`` for a letter grade or a label.
    """
    text = str(rank or "").strip()
    return float(text) if NUMBER_RE.match(text) else None


def pick_rank(rows):
    """One row for rows that list the same event under one title.

    A table can list one event several times: MSAR 2014 gives a field
    rating for each field the conference is filed under (PIMRC 43 and 14,
    CDC 84 and 30), and some copies hold the same row twice (AIED, ICML).

    Parameters
    ----------
    rows
        Ranking rows with the same folded title.

    Returns
    -------
    A tuple ``(row, how)``: the row whose rank stands for the event and
    ``"same_rank"`` when every row gives the same rank, or
    ``"highest_field_rating"`` when the ranks are numbers (the event's
    rating in its strongest field). ``(None, None)`` when the rows give
    different letter grades.
    """
    ranks = [row["rank"] for row in rows]
    if len(set(ranks)) == 1:
        return rows[0], "same_rank"
    numbers = [numeric_rank(rank) for rank in ranks]
    if all(number is not None for number in numbers):
        best = max(range(len(rows)), key=lambda index: (numbers[index], -index))
        return rows[best], "highest_field_rating"
    return None, None


def collapse_rows(pairs):
    """Fold rows that repeat one title into one row.

    Parameters
    ----------
    pairs
        ``(row, check)`` tuples of the rows that agree with a series, in
        table order.

    Returns
    -------
    A list of ``(row, check, how)`` tuples, one per distinct folded title,
    in table order. ``how`` is ``None`` for a title listed once, otherwise
    the way :func:`pick_rank` chose the row. A title whose rows give
    different letter grades is kept as all its rows, each with ``how``
    ``None``.
    """
    groups = {}
    order = []
    for row, check in pairs:
        key = " ".join(fold(row["title"]).split())
        if key not in groups:
            groups[key] = []
            order.append(key)
        groups[key].append((row, check))
    result = []
    for key in order:
        members = groups[key]
        if len(members) == 1:
            result.append((members[0][0], members[0][1], None))
            continue
        row, how = pick_rank([row for row, _ in members])
        if row is None:
            result.extend((row, check, None) for row, check in members)
            continue
        check = next(check for member, check in members if member is row)
        result.append((row, check, how))
    return result


def break_tie(name, acronym_norm, tied):
    """Choose among rows that are almost equally close to a series' name.

    Parameters
    ----------
    name
        Full name of the series' edition.
    acronym_norm
        Normalized acronym of the series.
    tied
        ``(score, row, check)`` tuples of the rows within the margin of the
        best score, best first. Every row agrees with the series
        (:func:`~pipeline.normalize.ranking.title_check`).

    Returns
    -------
    A tuple ``(score, row, check, how)`` or ``None`` when the rows stay
    ambiguous. In order:

    1. Every row gives the same rank (CORE's "AI" and "AusAI" for the
       Australasian Joint Conference on AI, both "Australasian"): the rank
       does not depend on the choice; the row closest to the full name is
       kept (``"same_rank"``).
    2. The ranks are numbers (MSAR field ratings) and the rows carry the
       series' acronym: they list one event under several fields, and the
       highest rating stands (``"highest_field_rating"``).
    3. One title is closer to the whole name than the others by the strict
       whole-string score, by at least ``NAME_MARGIN``
       (``"closest_full_name"``).
    """
    plain_name = _plain(name)

    def closeness(item):
        return fuzz.ratio(plain_name, _plain(item[1]["title"]))

    ranks = {row["rank"] for _, row, _ in tied}
    by_closeness = sorted(tied, key=lambda item: (-closeness(item), -item[0]))
    if len(ranks) == 1:
        score, row, check = by_closeness[0]
        return score, row, check, "same_rank"
    numbers = [numeric_rank(row["rank"]) for _, row, _ in tied]
    if all(number is not None for number in numbers) and all(
            row["acronym_norm"] == acronym_norm for _, row, _ in tied) and acronym_norm:
        best = max(range(len(tied)), key=lambda index: (numbers[index], -index))
        score, row, check = tied[best]
        return score, row, check, "highest_field_rating"
    first, second = closeness(by_closeness[0]), closeness(by_closeness[1])
    if first - second >= NAME_MARGIN:
        score, row, check = by_closeness[0]
        return score, row, check, "closest_full_name"
    return None


def publisher_labels(text, rules, extra=()):
    """Every publisher a text names, in the order it names them.

    Parameters
    ----------
    text
        Folded text (publisher field, name and acronym).
    rules
        ``(label, pattern)`` pairs.
    extra
        ``(label, position)`` pairs found another way (an ACM SIG name).

    Returns
    -------
    A list of labels, each once: "IEEE/ACM International Conference on
    Automated Software Engineering" gives ``["IEEE", "ACM"]``, "ACM/IEEE
    ..." gives ``["ACM", "IEEE"]``.
    """
    found = {}
    for label, pattern in rules:
        match = re.search(pattern, text)
        if match:
            found.setdefault(label, match.start())
    for label, position in extra:
        found.setdefault(label, position)
    return [label for label, _ in sorted(found.items(), key=lambda item: item[1])]


def listed_in(result):
    """Whether a ranking table lists the series a match result is for.

    A row with the series' acronym whose title names another event (CORE's
    ATC "Advanced and Trusted Computing" for the "International Conference
    on Advanced Technologies for Communications", ICORE's SAS "Static
    Analysis Symposium" for the IEEE Sensors Applications Symposium) does
    not list the series; a joined row, an ambiguous result and a row turned
    down for any other reason do.

    Parameters
    ----------
    result
        Output of :func:`~pipeline.normalize.ranking.match_series` for a
        series whose acronym the table carries.

    Returns
    -------
    A bool.
    """
    if result.get("match") != "none":
        return True
    rejected = result.get("rejected") or []
    return any(entry.get("agreement") != "different" for entry in rejected) or not rejected

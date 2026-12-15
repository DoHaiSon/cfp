"""Classes of track names and the track an edition is shown by.

Sources split an edition into tracks: rounds of the main papers (``cycle
2``), a call for abstracts (``abstracts``) and programmes beside the papers
(``tutorials``, ``workshops``, ``industry``). The index, which the calendar
draws, holds the milestones of one track per edition, so which track that is
decides which deadline the site shows. The classes of track names are rules
in ``data/taxonomy/tracks.yaml``, not code.
"""

import re
from datetime import timedelta

from .dates import to_utc

TRACK_WORD_RE = re.compile(r"[a-z0-9]+")
CLASSES = ("main", "cycle", "abstracts", "secondary", "other")
# Milestone types whose date is a deadline for papers.
DEADLINES = ("abstract", "submission")
# Calls of two tracks that close less than this apart are one call, written
# by two sources in different time zones.
SAME_CALL = timedelta(days=1)
NUMBER_WORDS = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6}


def track_key(track):
    """Key under which two spellings of one track name are the same track.

    Parameters
    ----------
    track
        Track name as extracted (lower case).

    Returns
    -------
    The words of the name without separators, the word "track" and a
    plural "s", so that ``industry`` and ``Industry Track``, or
    ``system-demonstrations`` and ``System Demonstration``, give one key.
    """
    words = []
    for word in TRACK_WORD_RE.findall(str(track).lower()):
        if word == "track":
            continue
        if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
            word = word[:-1]
        words.append(word)
    return " ".join(words) or str(track)


def natural_key(track):
    """Sort key that puts ``cycle 2`` before ``cycle 10``.

    Parameters
    ----------
    track
        Track name.

    Returns
    -------
    A tuple usable as a sort key.
    """
    return tuple((0, int(part), "") if part.isdigit() else (1, 0, part)
                 for part in re.split(r"(\d+)", str(track)) if part)


class TrackRules:
    """Track name classes read from ``data/taxonomy/tracks.yaml``.

    Parameters
    ----------
    rules
        The parsed file: ``main`` and ``abstracts`` (lists of keys),
        ``cycle`` (patterns with an optional ``prefix`` group and a
        ``number`` group) and ``secondary`` (patterns searched in the key).
        A missing file gives only ``main`` as a main track.
    """

    def __init__(self, rules=None):
        rules = rules or {}
        self.main = {track_key(name) for name in rules.get("main") or []} | {"main"}
        self.abstracts = {track_key(name) for name in rules.get("abstracts") or []}
        self.cycle = [re.compile(pattern) for pattern in rules.get("cycle") or []]
        self.secondary = [re.compile(pattern) for pattern in rules.get("secondary") or []]

    def classify(self, track):
        """Class of a track name.

        Parameters
        ----------
        track
            Track name.

        Returns
        -------
        One of :data:`CLASSES`.
        """
        return self.describe(track)[0]

    def describe(self, track):
        """Class of a track name and its round number.

        Parameters
        ----------
        track
            Track name.

        Returns
        -------
        ``(class, number)``. ``number`` is the round of a ``cycle`` track,
        else ``None``.
        """
        key = track_key(track)
        if key in self.main:
            return "main", None
        for pattern in self.cycle:
            match = pattern.match(key)
            if not match:
                continue
            prefix = (match.groupdict().get("prefix") or "").strip()
            word = match.group("number")
            number = NUMBER_WORDS.get(word) or int(word)
            if not prefix or prefix in self.main:
                return "cycle", number
            kind = self.classify(prefix)
            return ("other" if kind in ("main", "cycle") else kind), None
        if key in self.abstracts:
            return "abstracts", None
        if any(pattern.search(key) for pattern in self.secondary):
            return "secondary", None
        return "other", None


def closing(milestones):
    """Moment a track's call closes: its submission deadline, else its abstract deadline.

    Parameters
    ----------
    milestones
        Milestones of the track with ``type`` and ``at``.

    Returns
    -------
    A UTC datetime or ``None`` when the track has no dated deadline.
    """
    for milestone_type in ("submission", "abstract"):
        moments = [to_utc(item["at"]) for item in milestones if item["type"] == milestone_type and item.get("at")]
        moments = [moment for moment in moments if moment]
        if moments:
            return max(moments)
    return None


def headline_track(tracks, rules, now):
    """Track whose milestones stand for an edition in the index.

    The main track, unless the papers come in rounds: then the round (or
    the main track, which often repeats one round) whose call closes next
    after ``now``, or the last to close when every call has closed. Without
    a main or round track, the first other track in natural order (EDAS
    ``earliest track``). A programme beside the papers (``secondary``) or a
    call for abstracts is never chosen, so a tutorial deadline is never
    shown as the edition's deadline.

    Parameters
    ----------
    tracks
        Dict from track name to its milestones (``type``, ``at``).
    rules
        :class:`TrackRules`.
    now
        Generation time of the data, as a UTC datetime.

    Returns
    -------
    The track name, or ``None`` when no track may stand for the edition.
    """
    kinds = {track: rules.classify(track) for track in tracks}
    cycles = [track for track in tracks if kinds[track] == "cycle"]
    mains = sorted((track for track in tracks if kinds[track] == "main"),
                   key=lambda track: (track != "main", natural_key(track)))
    if cycles:
        pool = [(closing(tracks[track]), track) for track in mains + sorted(cycles, key=natural_key)]
        dated = [(moment, track) for moment, track in pool if moment]
        if dated:
            upcoming = [entry for entry in dated if now is not None and entry[0] >= now]
            if upcoming:
                moment, track = min(upcoming, key=lambda entry: entry[0])
            else:
                moment, track = max(dated, key=lambda entry: entry[0])
            # A main track that closes with the chosen round repeats it, and
            # is kept for its name.
            for main_moment, main_track in dated:
                if kinds[main_track] == "main" and abs(main_moment - moment) <= SAME_CALL:
                    return main_track
            return track
        return (mains or sorted(cycles, key=natural_key))[0]
    if mains:
        return mains[0]
    others = sorted((track for track in tracks if kinds[track] == "other"), key=natural_key)
    return others[0] if others else None


def fold_abstract_tracks(grouped, rules):
    """Move the deadline of a call for abstracts to the main track's abstract deadline.

    Some sources put an abstract-only deadline on a track of its own
    (OpenReview ``Conference_Abstracts``, an official page's "2-page
    abstract submission"). It is the main papers' abstract deadline when the
    main track has no submission deadline (the event takes abstracts only),
    or when it falls on or before the main submission deadline and the main
    track has no abstract deadline on another day. Then its abstract and
    submission dates become ``abstract`` dates of ``main``; when the main
    track has no submission deadline, its other milestones move to ``main``
    as well. A call for abstracts after the paper deadline (late-breaking
    abstracts) stays a track of its own.

    Parameters
    ----------
    grouped
        Dict from ``(track, type)`` to observations, from
        :func:`~pipeline.normalize.build.merge_track_spellings`.
    rules
        :class:`TrackRules`.

    Returns
    -------
    ``(grouped, moved)``. ``grouped`` is a new mapping; ``moved`` lists each
    moved date once with ``track``, ``type``, ``new_track`` (``main``),
    ``new_type``, ``at``, ``reason`` (``abstract_track``), ``refs`` and
    ``sources``.
    """
    result = {key: list(items) for key, items in grouped.items()}
    moved = {}
    tracks = sorted({track for track, _ in grouped if track != "main" and rules.classify(track) == "abstracts"})
    for track in tracks:
        own = [item for milestone_type in DEADLINES for item in result.get((track, milestone_type), []) if item["at"]]
        if not own:
            continue
        papers = [to_utc(item["at"]) for item in result.get(("main", "submission"), []) if item["at"]]
        papers = [moment for moment in papers if moment]
        abstracts = [to_utc(item["at"]) for item in result.get(("main", "abstract"), []) if item["at"]]
        abstracts = [moment for moment in abstracts if moment]
        first = min(to_utc(item["at"]) for item in own)
        if papers:
            if first > max(papers):
                continue
            if abstracts and not any(abs((moment - first).total_seconds()) <= 86400 for moment in abstracts):
                continue
            types = DEADLINES
        else:
            types = tuple({milestone_type for key_track, milestone_type in result if key_track == track})
        for milestone_type in sorted(types):
            items = result.pop((track, milestone_type), [])
            new_type = "abstract" if milestone_type in DEADLINES else milestone_type
            for item in items:
                label = item.get("raw_type") or ""
                if new_type == "abstract" and "abstract" not in str(label).lower():
                    label = "Abstract submission"
                result.setdefault(("main", new_type), []).append(dict(item, raw_type=label))
                if not item["at"]:
                    continue
                entry = moved.setdefault((track, milestone_type, item["at"]), {
                    "track": track, "type": milestone_type, "new_track": "main", "new_type": new_type,
                    "at": item["at"], "reason": "abstract_track", "refs": [], "sources": []})
                if item["ref"] not in entry["refs"]:
                    entry["refs"].append(item["ref"])
                if item["source"] not in entry["sources"]:
                    entry["sources"].append(item["source"])
    result = {key: items for key, items in result.items() if items}
    for items in result.values():
        items.sort(key=lambda item: (item["observed_at"], not item["official"], item["ref"]))
    entries = sorted(moved.values(), key=lambda entry: (entry["track"], entry["type"], entry["at"]))
    for entry in entries:
        entry["refs"].sort()
        entry["sources"].sort()
    return result, entries

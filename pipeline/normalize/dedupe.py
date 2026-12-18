"""Merge duplicate records within a source and across sources (section 4.2)."""

import re
from datetime import date
from functools import lru_cache
from pathlib import Path

import yaml
from rapidfuzz import fuzz, process

from . import settle
from .text import (GENERIC_WORDS, ORDINAL_WORDS, YEAR_RE, fold, is_shared_host, normalize_acronym, series_words,
                   short_hash, site_stem, slugify, strip_accents)

NAME_MATCH = 90
SERIES_NAME_MATCH = 80
START_WINDOW_DAYS = 3
# Two records whose start dates are further apart than this describe two
# events, not one listed with slightly different dates.
CONFLICT_DAYS = 7
# Words of a place that name no city.
PLACE_NOISE = {"online", "virtual", "hybrid", "tba", "tbd", "to", "be", "updated", "announced", "city",
               "unknown", "n", "a", "na", "none", "various", "multiple", "locations", "remote"}
AFFIXES_FILE = Path(__file__).resolve().parents[2] / "data" / "taxonomy" / "acronym_affixes.yaml"
TRACKS_FILE = Path(__file__).resolve().parents[2] / "data" / "taxonomy" / "tracks.yaml"
ORDINAL_RE = re.compile(r"\b\d+(?:st|nd|rd|th)\b")
# The event a workshop is held at, written after its name: "Vision for
# Biomedical Discovery (CVPath + Vision4Neuro) @ WACV2027".
HELD_AT_RE = re.compile(r"\s+@\s*\S+$")


class UnionFind:
    """Disjoint sets over integer ids, used to group records."""

    def __init__(self, size):
        """Create ``size`` singleton sets.

        Parameters
        ----------
        size
            Number of elements.
        """
        self.parent = list(range(size))

    def find(self, item):
        """Representative of the set holding ``item``.

        Parameters
        ----------
        item
            Element id.

        Returns
        -------
        The representative id.
        """
        while self.parent[item] != item:
            self.parent[item] = self.parent[self.parent[item]]
            item = self.parent[item]
        return item

    def union(self, left, right):
        """Join the sets holding two elements.

        Parameters
        ----------
        left
            First element id.
        right
            Second element id.
        """
        root_left, root_right = self.find(left), self.find(right)
        if root_left != root_right:
            self.parent[max(root_left, root_right)] = min(root_left, root_right)

    def groups(self):
        """All sets as lists of element ids, in order of their smallest id.

        Returns
        -------
        A list of lists.
        """
        buckets = {}
        for item in range(len(self.parent)):
            buckets.setdefault(self.find(item), []).append(item)
        return [buckets[key] for key in sorted(buckets)]


def source_key(candidate):
    """Identity of a record inside its source.

    EasyChair identifiers preserve case; distinct URLs can identify different
    conferences. Other sources remain tolerant to slug variants.

    Parameters
    ----------
    candidate
        Candidate record.

    Returns
    -------
    A string key.
    """
    if candidate["source"] == "easychair":
        return "easychair:" + candidate["source_id"]
    return candidate["source"] + ":" + re.sub(r"[^a-z0-9]", "", candidate["source_id"].lower())


def _days_apart(left, right):
    """Absolute number of days between two ISO dates.

    Parameters
    ----------
    left
        ISO date string or ``None``.
    right
        ISO date string or ``None``.

    Returns
    -------
    The distance in days, or ``None`` when a date is missing.
    """
    if not left or not right:
        return None
    return abs((date.fromisoformat(left) - date.fromisoformat(right)).days)


def site(item):
    """Event site of a record (:func:`~pipeline.normalize.text.site_of`).

    Parameters
    ----------
    item
        Candidate record.

    Returns
    -------
    The site, or an empty string when the record's homepage names no
    event's site. A record built without ``site`` falls back to its host
    when that host is not shared.
    """
    if "site" in item:
        return item["site"] or ""
    host = item.get("host") or ""
    return "" if is_shared_host(host) else host


@lru_cache(maxsize=None)
def acronym_affixes(path=AFFIXES_FILE):
    """Prefixes and suffixes of ``acronym_affixes.yaml``, longest first.

    Parameters
    ----------
    path
        YAML file, see ``data/taxonomy/acronym_affixes.yaml``.

    Returns
    -------
    A tuple ``(prefixes, suffixes)`` of tuples of normalized words.
    """
    with open(path, encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}

    def words(key):
        found = {normalize_acronym(str(word)) for word in data.get(key) or []} - {""}
        return tuple(sorted(found, key=lambda word: (-len(word), word)))

    return words("prefixes"), words("suffixes")


def acronym_core(acronym_norm):
    """Normalized acronym without the words sources add to it.

    Parameters
    ----------
    acronym_norm
        Acronym from :func:`~pipeline.normalize.text.normalize_acronym`.

    Returns
    -------
    The acronym with the prefixes and suffixes of ``acronym_affixes.yaml``
    taken off while at least two characters are left: ``SIGKDD`` gives
    ``KDD``, ``MEREEI`` gives ``MERE``, ``ICSECHASE`` stays as it is.
    """
    prefixes, suffixes = acronym_affixes()
    core = acronym_norm or ""
    changed = True
    while changed:
        changed = False
        for word in prefixes:
            if core.startswith(word) and len(core) - len(word) >= 2:
                core, changed = core[len(word):], True
                break
        for word in suffixes:
            if core.endswith(word) and len(core) - len(word) >= 2:
                core, changed = core[:-len(word)], True
                break
    return core


def same_acronym(left, right):
    """Whether two normalized acronyms name the same event.

    They do when they are equal, also once :func:`acronym_core` took off
    the words that sources add (``ACMMM`` and ``MM``). ``ICSE`` and
    ``ICSECHASE`` do not, though one holds the other: CHASE is held with
    ICSE but is another event. A missing acronym says nothing against.

    Parameters
    ----------
    left, right
        Acronyms from :func:`~pipeline.normalize.text.normalize_acronym`.

    Returns
    -------
    A bool.
    """
    if not left or not right or left == right:
        return True
    return acronym_core(left) == acronym_core(right)


def whole_name(name, track=None):
    """Words of a full name without years, ordinals, numbers and its track.

    Parameters
    ----------
    name
        Full name of an edition or a ranking-table title.
    track
        Track the record lists (``track_raw``); its words are taken out of
        the name, so that "The Web Conference 2027 - Resource Papers" is
        "the web conference".

    Returns
    -------
    The lower-case words joined by single spaces.
    """
    text = fold(name)
    text = YEAR_RE.sub(" ", text)
    text = ORDINAL_RE.sub(" ", text)
    text = " ".join(re.findall(r"[a-z]+", text))
    track = " ".join(re.findall(r"[a-z]+", fold(track))) if track else ""
    if track and track != "main":
        text = re.sub(r"(?:^| )" + re.escape(track) + r"(?= |$)", " ", text)
    return " ".join(text.split())


def same_whole_name(left, right):
    """Whether two records' full names match as a whole, not as a subset.

    Parameters
    ----------
    left, right
        Candidate records.

    Returns
    -------
    ``True`` when :func:`whole_name` of both match at ``NAME_MATCH`` or
    more with ``token_sort_ratio``: "International Conference on Software
    Engineering" does not match "International Conference on Cooperative
    and Human Aspects of Software Engineering".
    """
    names = [whole_name(item["name"], item.get("track_raw")) for item in (left, right)]
    return bool(all(names) and fuzz.token_sort_ratio(*names) >= NAME_MATCH)


def name_parts(name):
    """The names a joint event's full name is made of.

    Parameters
    ----------
    name
        Full name of an edition.

    Returns
    -------
    The parts of the name between `` & ``, `` / ``, ``;``, `` and the ``
    and dashes set off by spaces, the whole name first: "International Joint
    Conference on Natural Language Processing & Asia-Pacific Chapter of the
    ACL" gives the name and its two halves. "Machine Learning and Soft
    Computing" is not split.
    """
    parts = [name] + re.split(r"\s*(?:&|/|;|\|)\s*|\s+and the\s+|\s+[-\u2013\u2014]+\s+|\s*--\s*", name)
    return [part for part in dict.fromkeys(part.strip() for part in parts) if part]


@lru_cache(maxsize=None)
def track_rules(path=TRACKS_FILE):
    """Track name classes of ``tracks.yaml``, read once.

    Parameters
    ----------
    path
        YAML file, see ``data/taxonomy/tracks.yaml``.

    Returns
    -------
    A :class:`~pipeline.normalize.tracks.TrackRules`.
    """
    from .tracks import TrackRules

    with open(path, encoding="utf-8") as handle:
        return TrackRules(yaml.safe_load(handle) or {})


def _names_title(item, title):
    """Whether a record's name, or one part of it, is a ranking title.

    A name with a part that ``tracks.yaml`` classes as secondary ("IEEE
    WCNC | International Workshop on ...") names a workshop or another
    programme held with the ranked event, not the event.
    """
    parts = name_parts(item["name"])
    if any(track_rules().classify(part) == "secondary" for part in parts[1:]):
        return False
    for part in parts:
        words = whole_name(part, item.get("track_raw"))
        if words and fuzz.token_sort_ratio(words, title) >= NAME_MATCH:
            return True
    return False


def ranking_link(left, right, titles):
    """Whether a ranking table lists one record's name under the other's acronym.

    Parameters
    ----------
    left, right
        Candidate records.
    titles
        Ranking-table titles by normalized acronym (:func:`ranking_titles`).

    Returns
    -------
    ``True`` when a table gives one record's acronym a title that both
    records' names give, whole or as one part of a joint event's name
    (:func:`name_parts`, compared on :func:`whole_name`). "International
    Joint Conference on Natural Language Processing & Asia-Pacific Chapter
    of the ACL" (IJCNLP & AACL) gives IJCNLP's title; "International
    Conference on Cooperative and Human Aspects of Software Engineering"
    (ICSE-CHASE) does not give ICSE's, nor "International Conference on
    Machine Learning and Soft Computing" (MLSC) ICML's.
    """
    if not left["name"] or not right["name"]:
        return False
    for other in (left, right):
        for title in (titles or {}).get(other["acronym_norm"], ()):
            title = whole_name(title)
            if title and _names_title(left, title) and _names_title(right, title):
                return True
    return False


def one_event(left, right, shared):
    """Whether two records that share signals may describe one edition.

    Records with the same acronym (:func:`same_acronym`) may. Records with
    different acronyms describe one edition only when an explicit signal
    says one is the other: the ``name`` signal, which for them asks for the
    whole names to match or a ranking-table title that both names give
    (see :func:`signals`). A shared site and dates are no such signal: ICSE
    and CHASE share both.

    Parameters
    ----------
    left, right
        Candidate records.
    shared
        Output of :func:`signals` for the pair.

    Returns
    -------
    A bool.
    """
    return same_acronym(left["acronym_norm"], right["acronym_norm"]) or "name" in shared


def track_only(item):
    """Whether a record describes only a track of an event, not the event.

    OpenReview lists a poster track, a student workshop or a challenge of an
    event under the event's acronym (``AIRES/2027/Poster_Track``,
    ``MICCAI.org/2026/Challenge/SynthOCT``); the extract step names that
    track in ``track_raw``.

    Parameters
    ----------
    item
        Candidate record.

    Returns
    -------
    ``True`` when the record names a track other than ``main`` or is a
    track of another venue (``track_of``, see :func:`attach_tracks`).
    """
    if item.get("track_of"):
        return True
    return str(item.get("track_raw") or "main").strip().lower() != "main"


def preference(item):
    """Sort key of a record, best last: official, event, main event, newest.

    This key picks the record that identifies an edition: its acronym, year
    and ref (:func:`latest`). Among records of one source, one of the event
    itself comes before one of its tracks (see :func:`track_only`), and a
    record that its source marks as a conference comes before the source's
    other records of the same edition, so that a track or competition of a
    conference (OpenReview's ``NeurIPS.cc/2026/Competition/...``) does not
    stand for the edition.

    Parameters
    ----------
    item
        Candidate record.

    Returns
    -------
    A tuple to sort or compare by.
    """
    main = str(item.get("kind_raw") or "").strip().lower() == "conference"
    return (item["official"], not track_only(item), main, item["fetched_at"])


def display_order(group):
    """Records of a group in the order their values are shown, best first.

    Records that give the edition's own acronym (that of :func:`latest`)
    come first, so that ETAPS, the umbrella that an aggregator lists, does
    not name TACAS. Among them a record of the event itself comes before a
    record of one of its tracks (see :func:`track_only`) even from a less
    official source, so that the name, site and dates of a challenge listed
    under MICCAI on OpenReview do not stand for the conference that an
    aggregator lists. Ties go by :func:`preference`, then keep their order.

    Parameters
    ----------
    group
        List of candidate records.

    Returns
    -------
    The records, sorted.
    """
    acronym = latest(group)["acronym_norm"]
    return sorted(group, key=lambda item: (item["acronym_norm"] == acronym, not track_only(item),
                                           *preference(item)), reverse=True)


def representative(group):
    """Record whose name and site describe a group best.

    Parameters
    ----------
    group
        List of candidate records.

    Returns
    -------
    The first record of :func:`display_order`.
    """
    return display_order(group)[0]


def latest(group):
    """Most recent snapshot of a group, preferring official sources.

    Parameters
    ----------
    group
        List of candidate records.

    Returns
    -------
    The candidate whose fields represent the group.
    """
    return max(group, key=lambda item: (*preference(item), item["ref"]))


def merge_within_source(candidates):
    """Group the records of each source that describe the same event.

    Records with the same source id across snapshots are one event seen at
    several times. Records of one source with different ids are also merged
    when they share the normalized acronym and year and either their names
    match at 90 or more, they start on the same day, or they point to the
    same event site (:func:`site`: on a shared host the event in the path,
    see :func:`~pipeline.normalize.text.site_of`) and do not start more
    than ``START_WINDOW_DAYS`` apart. This catches an event listed twice by
    the same source and the tracks of one event (OpenReview's
    ``AIRES/2027/Symposium`` and ``AIRES/2027/Poster_Track``). Two workshops
    of one series held months apart at different conferences keep apart even
    when they share a site.

    Parameters
    ----------
    candidates
        All candidate records.

    Returns
    -------
    A list of groups, each a list of candidates from one source.
    """
    by_key = {}
    for candidate in candidates:
        by_key.setdefault(source_key(candidate), []).append(candidate)
    groups = list(by_key.values())
    by_source = {}
    for index, group in enumerate(groups):
        by_source.setdefault(group[0]["source"], []).append(index)
    finder = UnionFind(len(groups))
    for indexes in by_source.values():
        buckets = {}
        for index in indexes:
            head = latest(groups[index])
            if head["acronym_norm"] and head["year"]:
                buckets.setdefault((head["acronym_norm"], head["year"]), []).append(index)
        for bucket in buckets.values():
            for position, left in enumerate(bucket):
                for right in bucket[position + 1:]:
                    a, b = latest(groups[left]), latest(groups[right])
                    same_start = a["start"] and a["start"] == b["start"]
                    names = fuzz.token_set_ratio(fold(a["name"]), fold(b["name"])) if a["name"] and b["name"] else 0
                    apart = _days_apart(a["start"], b["start"])
                    same_site = (site(a) and site(a) == site(b)
                                 and (apart is None or apart <= START_WINDOW_DAYS))
                    if same_start or names >= NAME_MATCH or same_site:
                        finder.union(left, right)
    merged = []
    for members in finder.groups():
        merged.append([item for index in members for item in groups[index]])
    return merged


def unrelated_acronyms(left, right):
    """Whether two normalized acronyms are both known and unrelated.

    Parameters
    ----------
    left, right
        Acronyms from :func:`~pipeline.normalize.text.normalize_acronym`.

    Returns
    -------
    ``True`` when both are non-empty and neither contains the other.
    """
    return bool(left and right and left not in right and right not in left)


def signals(left, right, titles=None):
    """Which of the four matching signals two records share.

    Parameters
    ----------
    left
        Representative candidate of the first group.
    right
        Representative candidate of the second group.
    titles
        Ranking-table titles by normalized acronym (:func:`ranking_titles`).

    Returns
    -------
    A list of signal names among ``acronym_year``, ``host``, ``start`` and
    ``name``. Records whose years are both known and differ share nothing.
    ``host`` is a shared event site (:func:`site`), so two events on one
    conference platform (``conf.researchr.org/home/icse-2027`` and
    ``/home/chase-2027``) do not share it.
    """
    if left["year"] and right["year"] and left["year"] != right["year"]:
        return []
    found = []
    if left["acronym_norm"] and left["acronym_norm"] == right["acronym_norm"] and left["year"] == right["year"]:
        found.append("acronym_year")
    if site(left) and site(left) == site(right):
        found.append("host")
    apart = _days_apart(left["start"], right["start"])
    if apart is not None and apart <= START_WINDOW_DAYS:
        found.append("start")
    if left["name"] and right["name"]:
        # token_set_ratio scores 100 when one name's words are a subset of the
        # other's, so "International Conference on Software Engineering" would
        # match "... on Cooperative and Human Aspects of Software Engineering"
        # (ICSE and CHASE). When the two records give acronyms that do not
        # name the same event (see same_acronym), ask for the whole names to
        # match, or for both to give the title that a ranking table lists
        # under one of the acronyms.
        # The whole names must then also hold the same distinctive words
        # (same_title with exact): "Signal and Image Processing" (ICSIP) is
        # not "Biomedical Signal and Image Processing" (ICBIP), though the
        # two whole names score 90.
        if same_acronym(left["acronym_norm"], right["acronym_norm"]):
            # Years, ordinals and the acronym written into one name ("2027
            # 11th International Conference on ... (ICISPC 2027)") must not
            # keep two spellings of one name apart: whole_name drops them.
            match = (fuzz.token_set_ratio(fold(left["name"]), fold(right["name"])) >= NAME_MATCH
                     or same_whole_name(left, right))
        else:
            match = ((same_whole_name(left, right)
                      and same_title(whole_name(HELD_AT_RE.sub("", left["name"]), left.get("track_raw")),
                                     whole_name(HELD_AT_RE.sub("", right["name"]), right.get("track_raw")),
                                     exact=True))
                     or ranking_link(left, right, titles))
        if match:
            found.append("name")
    return found


def city_words(item):
    """Words of the city a record gives, the first part of its location.

    Parameters
    ----------
    item
        Candidate record.

    Returns
    -------
    A set of lower-case words, empty when the record gives no place or only
    "Online", "TBA" and the like.
    """
    location = item.get("location") or ""
    first_part = fold(str(location)).split(",")[0]
    return {word for word in re.findall(r"[a-z]+", first_part) if word not in PLACE_NOISE}


def place_agreement(left, right):
    """Whether two records give the same city.

    Parameters
    ----------
    left, right
        Candidate records.

    Returns
    -------
    ``True`` when both give a city and the two share a word ("Seoul, South
    Korea" and "Seoul, Republic of Korea"), ``False`` when both give a city
    and share none, ``None`` when either gives none.
    """
    mine, theirs = city_words(left), city_words(right)
    if not mine or not theirs:
        return None
    return bool(mine & theirs)


def date_conflict(left, right):
    """Whether two records give start dates too far apart for one event.

    Parameters
    ----------
    left, right
        Candidate records.

    Returns
    -------
    ``True`` when both give a start date and the two are more than
    ``CONFLICT_DAYS`` apart.
    """
    apart = _days_apart(left["start"], right["start"])
    return apart is not None and apart > CONFLICT_DAYS


def different_events(left, right, signal):
    """Whether place and date show that two records are two events.

    Parameters
    ----------
    left, right
        Candidate records.
    signal
        The one signal the two share.

    Returns
    -------
    ``True`` when, for the ``name`` signal between acronyms that do not
    name the same event, the records give different cities or start dates
    more than ``CONFLICT_DAYS`` apart; or, for the ``acronym_year`` signal
    (the names already disagree), they give both.
    """
    place = place_agreement(left, right)
    if signal == "name" and not same_acronym(left["acronym_norm"], right["acronym_norm"]):
        return place is False or date_conflict(left, right)
    if signal == "acronym_year":
        return place is False and date_conflict(left, right)
    return False


def one_signal_verdict(left, right, shared):
    """What to do with two records that share only one signal.

    Records from an aggregator such as Conference Partner give no homepage,
    so they never share the ``host`` signal, and those that give no date
    near the other record's never share ``start``. When the two records
    share only the ``name`` signal under acronyms that do not name the same
    event (their whole names match, which is what ``name`` asks then), give
    the same city and no conflicting date, and one of them gives no event
    site, they are one edition: "IEEE Computer Security Foundations
    Symposium" (CSF, Tokyo) and the same name under CSFW (Tokyo). When place
    and date show two events (:func:`different_events`), as for "... on
    Robotics and Automation" in Seoul and "... on Robotics and Automation
    Sciences" in Nagoya, or the European Conference on Artificial
    Intelligence in Athens in October and the ECAI on electronics in
    Ploiesti in July, the pair is not reported.

    Parameters
    ----------
    left, right
        Representative candidates of the two groups.
    shared
        Output of :func:`signals` for the pair.

    Returns
    -------
    ``"merge"``, ``"different"`` or ``None`` (the usual rule applies).
    A pair that shares only the event site, or only the acronym and year
    while one record is a satellite of the event, is settled in
    :func:`~pipeline.normalize.settle.one_signal`.
    """
    if len(shared) != 1:
        return None
    if settle.one_signal(left, right, shared, same_acronym(left["acronym_norm"], right["acronym_norm"])):
        return "different"
    if different_events(left, right, shared[0]):
        return "different"
    if (shared == ["name"] and not same_acronym(left["acronym_norm"], right["acronym_norm"])
            and place_agreement(left, right) and (not site(left) or not site(right))):
        return "merge"
    return None


def ranking_titles(tables):
    """Titles that ranking tables give each normalized acronym.

    Parameters
    ----------
    tables
        Output of :func:`~pipeline.normalize.ranking.load_tables`, or ``None``.

    Returns
    -------
    A dict from normalized acronym to a sorted list of titles.
    """
    found = {}
    for rows in (tables or {}).values():
        for row in rows:
            if row.get("acronym_norm") and row.get("title"):
                found.setdefault(row["acronym_norm"], set()).add(row["title"])
    return {acronym: sorted(values) for acronym, values in found.items()}


def merge_across_sources(groups, same_pairs=(), different_pairs=(), titles=None):
    """Merge groups from different sources that describe the same edition.

    Two groups are merged when they share at least two of the four signals of
    section 4.2 and, when their acronyms differ, an explicit signal says they
    are one event (:func:`one_event`). A pair that shares exactly one
    signal is settled by place and date when they say enough
    (:func:`one_signal_verdict`), also when another record merged into
    either side says it; otherwise, unless that signal is the start date,
    it is reported as a possible duplicate. A shared
    start date alone is not reported, because many unrelated events start on
    the same day.

    Parameters
    ----------
    groups
        Output of :func:`merge_within_source`.
    same_pairs
        Pairs of source refs that a reviewer marked as the same edition.
    different_pairs
        Pairs of source refs that a reviewer marked as different editions.
    titles
        Ranking-table titles by normalized acronym (:func:`ranking_titles`).

    Returns
    -------
    A tuple ``(clusters, possible_duplicates)``. ``clusters`` is a list of
    lists of candidates. ``possible_duplicates`` is a list of dicts with the
    two groups' refs and the signal they share.
    """
    heads = [latest(group) for group in groups]
    refs_of = [sorted({item["ref"] for item in group}) for group in groups]
    index_of_ref = {ref: index for index, refs in enumerate(refs_of) for ref in refs}
    blocked = set()
    for left_ref, right_ref in different_pairs:
        if left_ref in index_of_ref and right_ref in index_of_ref:
            blocked.add(frozenset((index_of_ref[left_ref], index_of_ref[right_ref])))
    pairs = set()
    buckets = {}
    for index, head in enumerate(heads):
        if head["acronym_norm"]:
            buckets.setdefault(("acr", head["acronym_norm"], head["year"]), []).append(index)
        if site(head):
            buckets.setdefault(("host", site(head)), []).append(index)
    for bucket in buckets.values():
        for position, left in enumerate(bucket):
            for right in bucket[position + 1:]:
                pairs.add((left, right))
    by_year = {}
    for index, head in enumerate(heads):
        if head["name"]:
            by_year.setdefault(head["year"], []).append(index)
    for year, indexes in by_year.items():
        others = indexes + (by_year.get(None, []) if year is not None else [])
        choices = {index: fold(heads[index]["name"]) for index in others}
        for index in indexes:
            matches = process.extract(choices[index], choices, scorer=fuzz.token_set_ratio,
                                      score_cutoff=NAME_MATCH, limit=None)
            for _, _, other in matches:
                if other != index:
                    pairs.add((min(index, other), max(index, other)))
    finder = UnionFind(len(groups))
    possible = []
    for left, right in sorted(pairs):
        if heads[left]["source"] == heads[right]["source"]:
            continue
        if frozenset((left, right)) in blocked:
            continue
        shared = signals(heads[left], heads[right], titles)
        verdict = one_signal_verdict(heads[left], heads[right], shared)
        if verdict == "different":
            continue
        if verdict == "merge" or (len(shared) >= 2 and one_event(heads[left], heads[right], shared)):
            finder.union(left, right)
        elif len(shared) == 1 and shared[0] != "start":
            possible.append({"refs": [refs_of[left], refs_of[right]], "signal": shared[0],
                             "names": [heads[left]["name"], heads[right]["name"]],
                             "acronyms": [heads[left]["acronym"], heads[right]["acronym"]]})
    for left_ref, right_ref in same_pairs:
        if left_ref in index_of_ref and right_ref in index_of_ref:
            finder.union(index_of_ref[left_ref], index_of_ref[right_ref])
    clusters = [[item for index in members for item in groups[index]] for members in finder.groups()]
    merged_refs = []
    for members in finder.groups():
        merged_refs.append({ref for index in members for ref in refs_of[index]})
    cluster_of_ref = {ref: number for number, refs in enumerate(merged_refs) for ref in refs}
    still_possible = []
    for entry in possible:
        left_ref, right_ref = entry["refs"][0][0], entry["refs"][1][0]
        if cluster_of_ref.get(left_ref) == cluster_of_ref.get(right_ref):
            continue
        # A record merged into either side may give the place or date that
        # the two heads lack: ICSE's official page gives no city, but the
        # deadline list merged with it does.
        if any(different_events(mine, theirs, entry["signal"])
               for mine in clusters[cluster_of_ref[left_ref]]
               for theirs in clusters[cluster_of_ref[right_ref]]):
            continue
        still_possible.append(entry)
    return clusters, still_possible


def _acronym_key(acronym_norm):
    """Letters and digits of a normalized acronym, to compare spellings."""
    return re.sub(r"[^A-Z0-9]", "", str(acronym_norm or "").upper())


def _parent_signals(track, item, parent_key):
    """Signals that a record describes the event a track record belongs to.

    These are the signals of :func:`signals`, except that the acronym counts
    when one spelling holds the other: the track record names the event as
    its venue id does (``CVPath-Vision4Neuro``), another record may add the
    host (``CVPath+Vision4Neuro@WACV``).

    Parameters
    ----------
    track
        Candidate record with ``track_of``.
    item
        Candidate record of another cluster.
    parent_key
        :func:`_acronym_key` of the parent's acronym.

    Returns
    -------
    A list of signal names.
    """
    found = [signal for signal in signals(track, item) if signal != "acronym_year"]
    other = _acronym_key(item["acronym_norm"])
    if parent_key and other and track["year"] == item["year"] and (parent_key in other or other in parent_key):
        found.insert(0, "acronym_year")
    return found


def attach_tracks(clusters, different_pairs=()):
    """Join the records of track venues to the edition of their event.

    An OpenReview venue named after an event with a suffix is a track of that
    event; when the event's own record was not read in the same run, the
    adapter keeps the track's record under the event's acronym and names the
    event's venue id in ``extra.track_of`` (see
    :func:`pipeline.normalize.extract.track_of`). The event may still be in
    the build: its OpenReview record from another snapshot, or a record from
    another source. Such a record is found, best first, by

    1. ``venue_id``: an OpenReview record of the parent venue itself;
    2. ``acronym_year``: records whose acronym is the parent's, in its year;
    3. ``signals``: records that share the acronym (one spelling holding the
       other) and the year, and at least one more of the host, start date
       and name signals of :func:`merge_across_sources`.

    The cluster of the track record then joins that of the parent; when no
    cluster or more than one fits, the track record stays its own edition.
    A pair a reviewer marked as different editions is never joined.

    Parameters
    ----------
    clusters
        Output of :func:`merge_across_sources`.
    different_pairs
        Pairs of source refs that a reviewer marked as different editions.

    Returns
    -------
    The clusters, with each track record's cluster merged into its parent's.
    Each record with ``track_of`` gets ``track_attach``: a dict with
    ``ref``, ``track_of``, ``tracks`` (its track names), ``method`` (one of
    the three above, ``same_cluster`` when the parent was already in its
    cluster, ``none`` or ``ambiguous``) and ``parent_refs``.
    """
    from pipeline.adapters.openreview import parse_venue_id

    blocked = {frozenset(pair) for pair in different_pairs}
    finder = UnionFind(len(clusters))
    venues = {}
    for index, cluster in enumerate(clusters):
        for item in cluster:
            if item.get("venue_id") and not item.get("track_of"):
                venues.setdefault(item["venue_id"], set()).add(index)

    def own(index):
        return [item for item in clusters[index] if not item.get("track_of")]

    def fits(track, other, parent_venue, parent_key, year):
        """How the records of cluster ``other`` show the parent, or ``None``."""
        items = own(other)
        if other in venues.get(parent_venue, set()):
            return "venue_id"
        if any(_acronym_key(item["acronym_norm"]) == parent_key and item["year"] == year for item in items):
            return "acronym_year"
        for item in items:
            if item["year"] != year:
                continue
            shared = _parent_signals(track, item, parent_key)
            if len(shared) >= 2 and shared[0] == "acronym_year":
                return "signals"
        return None

    order = ("venue_id", "acronym_year", "signals")
    for index, cluster in enumerate(clusters):
        refs = {item["ref"] for item in cluster}
        for track in cluster:
            parent_venue = track.get("track_of")
            if not parent_venue:
                continue
            parsed = parse_venue_id(parent_venue)
            year = parsed["year"] or track["year"]
            parent_key = _acronym_key(normalize_acronym(parsed["acronym"]) if parsed["acronym"] else "")
            parent_key = parent_key or _acronym_key(track["acronym_norm"])
            tracks = sorted({milestone["track"] for milestone in track["milestones"]})
            entry = {"ref": track["ref"], "track_of": parent_venue, "tracks": tracks, "method": "none",
                     "parent_refs": []}
            track["track_attach"] = entry
            if fits(track, index, parent_venue, parent_key, year):
                entry["method"] = "same_cluster"
                entry["parent_refs"] = sorted({item["ref"] for item in own(index)})
                continue
            found = {}
            for other in range(len(clusters)):
                if other == index or any(frozenset((ref, item["ref"])) in blocked
                                         for ref in refs for item in clusters[other]):
                    continue
                method = fits(track, other, parent_venue, parent_key, year)
                if method:
                    found.setdefault(method, []).append(other)
            best = next((method for method in order if method in found), None)
            if best is None:
                continue
            if len(found[best]) > 1:
                entry["method"] = "ambiguous"
                continue
            target = found[best][0]
            finder.union(target, index)
            entry["method"] = best
            entry["parent_refs"] = sorted({item["ref"] for item in own(target)})
    return [[item for index in members for item in clusters[index]] for members in finder.groups()]


def same_series_name(left, right, acronym_norm=""):
    """Whether two names describe the same series.

    The names are compared on their :func:`~pipeline.normalize.text.series_words`,
    so years, ordinals and generic words neither help nor hurt:
    "2027 IFIP Networking Conference (IFIP Networking)" and "IFIP
    International Conference on Networking" match, "International Conference
    on Software Engineering" and "3rd International Conference on Intelligent
    Communication, Sensing and Electromagnetics" do not.

    Parameters
    ----------
    left, right
        Names, or ranking-table titles.
    acronym_norm
        Normalized acronym shared by both, dropped from the words.

    Returns
    -------
    ``True`` when both names keep some words and these match at
    ``SERIES_NAME_MATCH`` or more.
    """
    left_words, right_words = series_words(left, acronym_norm), series_words(right, acronym_norm)
    if not left_words or not right_words:
        return False
    return fuzz.token_set_ratio(left_words, right_words) >= SERIES_NAME_MATCH


# Words that say what part of an event or which kind of meeting a name is
# about, not which event: "Trade Show" in "IEEE RFID and Trade Show",
# "long papers" in a track of The Web Conference. Like GENERIC_WORDS they
# neither help nor hurt when two names are compared.
FILLER_WORDS = frozenset("""
    int intl conf symp proc proceedings joint forum series colloquium summit seminar
    trade show expo exhibition track tracks doctoral consortium paper papers
    long short demo demos demonstration demonstrations poster posters cycle deadline
""".split())
# A former name that a ranking table keeps in brackets after the title:
# "(was International Conference on Autonomic and Trusted Computing)".
FORMER_NAME_RE = re.compile(r"\(\s*(?:was|formerly|previously|earlier|renamed from|known as)\b\s*:?\s*([^)]*)\)", re.I)
# Share of the distinctive words of each name that the other name must hold
# when neither name holds all the words of the other. Tuned on the whole
# join: true pairs such as CCGRID ("Cluster, Cloud and Internet Computing"
# and "... Grid Computing", 0.75) and IEA/AIE (0.71) pass, while different
# events that share two of three words, such as ICISS ("Information Science
# and Systems" and "Information Systems Security", 0.67), do not.
TITLE_OVERLAP = 0.7
# What "SIG" stands for in a ranking title such as "ACM Special Interest
# Group on Computer Science Education Conference" (SIGCSE): part of the
# acronym, not of the event's name.
SIG_RE = re.compile(r"\bspecial interest groups? (?:on |in |for )?")


def _stem(word):
    """A word without its plural ending: ``technologies`` gives ``technology``."""
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 3 and word.endswith("s") and not word.endswith(("ss", "us", "is")):
        return word[:-1]
    return word


# Words that name a broad field rather than one event. A title whose
# distinctive words are all field words ("International Conference on
# Artificial Intelligence", "International Conference on Information
# Technology and Applications") fits many events, so it confirms a ranking
# row only together with the same acronym (see
# :func:`~pipeline.normalize.ranking.title_check`). Words are in the form
# :func:`title_words` gives them, without plural endings.
FIELD_WORDS = frozenset("""
    artificial intelligence intelligent ai computing computer computation computational
    information it ict technology science engineering application system network networking
    communication data software electronic electrical digital advanced advance recent trend
    emerging innovation innovative applied research development
""".split())
# Kinds of event. Two names that each say what kind of event they are and
# share no kind ("International Congress on ..." and "International
# Conference on ...") name different events unless the acronyms agree.
EVENT_TYPE_WORDS = {
    "conference": "conference", "conferences": "conference", "congress": "congress",
    "symposium": "symposium", "symposia": "symposium", "workshop": "workshop", "workshops": "workshop",
    "colloquium": "colloquium", "summit": "summit", "forum": "forum",
}


def generic_title(text, acronym_norm=""):
    """Whether a name or ranking title holds only field words.

    Parameters
    ----------
    text
        Full name of an edition, or a ranking-table title.
    acronym_norm
        Normalized acronym of the series.

    Returns
    -------
    True when every distinctive word (:func:`title_words`) is one of the
    ``FIELD_WORDS``, or there is none: "International Conference on
    Artificial Intelligence" is generic, "CAAI International Conference on
    Artificial Intelligence" and "Eurosys Conference" are not (an empty
    list that comes from the acronym spelled as a word is not generic).
    A title that keeps a former name in brackets is generic only when that
    name is too.
    """
    if not fold(text):
        return False
    for name in title_names(text):
        words = title_words(name, acronym_norm)
        if not words:
            plain = [word for word in re.split(r"[^a-z0-9]+", fold(name))
                     if len(word) > 1 and not any(ch.isdigit() for ch in word)
                     and word not in GENERIC_WORDS and word not in FILLER_WORDS]
            if plain:
                return False
        elif not all(word in FIELD_WORDS for word in words):
            return False
    return True


def event_types(text):
    """Kinds of event a name says it is, from ``EVENT_TYPE_WORDS``.

    Parameters
    ----------
    text
        Full name of an edition, or a ranking-table title.

    Returns
    -------
    A set such as ``{"congress"}``; empty when the name says no kind.
    """
    folded = re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", fold(text))
    return {EVENT_TYPE_WORDS[word] for word in re.split(r"[^a-z0-9]+", folded) if word in EVENT_TYPE_WORDS}


def title_words(text, acronym_norm=""):
    """Distinctive words of a name or ranking title, to compare one with another.

    Like :func:`~pipeline.normalize.text.series_words`, years, ordinals,
    numbers, text in brackets and generic words go, and so do the
    ``FILLER_WORDS``. Plural endings are dropped. A word written in capitals
    that is part of the acronym goes too ("RFID" in "IEEE International
    Conference on RFID", "AAAI" in "AAAI Conference on Artificial
    Intelligence"), while a plain word that happens to be the acronym stays
    ("Cloud" in "IEEE International Conference on Cloud Computing"). A name
    left with only the acronym spelled as a word ("Eurosys Conference") has
    no distinctive words.

    Parameters
    ----------
    text
        Full name of an edition, or a ranking-table title.
    acronym_norm
        Normalized acronym of the series.

    Returns
    -------
    A list of words, in the order of the name.
    """
    acronym = re.sub(r"[^a-z0-9]", "", (acronym_norm or "").lower())
    capitals = {token.lower() for token in re.findall(r"[A-Za-z0-9]+", strip_accents(text or ""))
                if len(token) > 1 and token.isupper()}
    folded = fold(text)
    folded = re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", folded)
    folded = ORDINAL_WORDS.sub(" ", folded)
    folded = SIG_RE.sub(" ", folded)
    words, plain = [], []
    for word in re.split(r"[^a-z0-9]+", folded):
        if len(word) < 2 or any(ch.isdigit() for ch in word) or word in GENERIC_WORDS or word in FILLER_WORDS:
            continue
        if acronym and word in capitals and word in acronym:
            continue
        words.append(_stem(word))
        plain.append(word)
    if acronym and all(word == acronym for word in plain):
        return []
    return words


def _same_word(left, right):
    """Whether two stemmed words are one word in two spellings.

    ``geometric`` and ``geometry``, ``data`` and ``databases``,
    ``modelling`` and ``modeling``, ``communications`` and
    ``telecommunications`` are; ``computing`` and ``communications`` or
    ``science`` and ``security`` are not.
    """
    if left == right:
        return True
    short, long_ = sorted((left, right), key=len)
    if len(short) >= 4 and long_.startswith(short):
        return True
    if len(short) >= 6 and long_.endswith(short):
        return True
    common = 0
    for a, b in zip(left, right):
        if a != b:
            break
        common += 1
    if common >= 6 or (common >= 5 and common >= 0.7 * len(short)):
        return True
    return len(short) > 4 and fuzz.ratio(left, right) >= 88


def _covered(words, other):
    """Which of ``words`` the list ``other`` holds, compounds included.

    "Very Large Data Bases" and "Very Large Databases", "Multi Agent" and
    "MultiAgent" hold each other's words.
    """
    hits = [any(_same_word(word, item) for item in other) for word in words]
    joined = {other[index] + other[index + 1] for index in range(len(other) - 1)}
    for index, word in enumerate(words):
        if word in joined:
            hits[index] = True
        if index + 1 < len(words) and words[index] + words[index + 1] in other:
            hits[index] = hits[index + 1] = True
    return hits


def title_names(title):
    """A ranking title and the former names it keeps in brackets.

    Parameters
    ----------
    title
        Title as written in the table.

    Returns
    -------
    A list of names, the title first.
    """
    return [title] + [match.group(1) for match in FORMER_NAME_RE.finditer(title or "") if match.group(1).strip()]


def title_agreement(name, title, acronym_norm=""):
    """How well a series name and a ranking title, or two names, agree.

    The names are compared on :func:`title_words`. Each former name that a
    ranking title keeps in brackets (:func:`title_names`) is tried too.

    Parameters
    ----------
    name
        Full name of an edition.
    title
        Ranking-table title, or another edition's name.
    acronym_norm
        Normalized acronym shared by both.

    Returns
    -------
    A dict with ``status`` and ``score``. ``status`` is ``same`` when both
    names hold the same distinctive words, ``subset`` when one name holds
    all the words of the other ("ACM Conference on Management of Data" and
    "ACM Special Interest Group on Management of Data Conference"),
    ``overlap`` when each holds at least ``TITLE_OVERLAP`` of the other's
    words, ``acronym_only`` when one of the names has no distinctive words
    ("Interspeech"), and ``different`` otherwise ("Advanced Technologies for
    Communications" and "Advanced and Trusted Computing"). ``score`` is the
    smaller of the two shares of words held, ``None`` for ``acronym_only``.
    """
    name_words = title_words(name, acronym_norm)
    best = None
    for candidate in title_names(title):
        other = title_words(candidate, acronym_norm)
        if not name_words or not other:
            found = {"status": "acronym_only", "score": None}
        else:
            left = sum(_covered(name_words, other)) / len(name_words)
            right = sum(_covered(other, name_words)) / len(other)
            score = min(left, right)
            if left == 1 and right == 1:
                status = "same"
            elif left == 1 or right == 1:
                status = "subset"
            elif score >= TITLE_OVERLAP:
                status = "overlap"
            else:
                status = "different"
            found = {"status": status, "score": score}
        rank = ("different", "acronym_only", "overlap", "subset", "same").index(found["status"])
        if best is None or (rank, found["score"] or 0) > best[0]:
            best = ((rank, found["score"] or 0), found)
    return best[1]


def missing_words(name, other, acronym_norm=""):
    """Distinctive words of one name that another name lacks.

    Parameters
    ----------
    name, other
        Two names.
    acronym_norm
        Normalized acronym, whose letters are not counted as words.

    Returns
    -------
    The :func:`title_words` of ``name`` that no word of ``other`` matches,
    in order. "Biomedical Signal and Image Processing" lacks nothing of
    "Signal and Image Processing"; the other way round it lacks
    ``biomedical``.
    """
    words = title_words(name, acronym_norm)
    others = title_words(other, acronym_norm)
    return [word for word, covered in zip(words, _covered(words, others)) if not covered]


def same_title(name, title, acronym_norm="", exact=False):
    """Whether a series name and a ranking title name the same event.

    Parameters
    ----------
    name
        Full name of an edition.
    title
        Ranking-table title, or another edition's name.
    acronym_norm
        Normalized acronym shared by both.
    exact
        Ask for the same distinctive words on both sides. Used when the
        acronyms do not already say the two are one event.

    Returns
    -------
    ``True`` for :func:`title_agreement` ``same``, ``subset`` and
    ``overlap`` (only ``same`` when ``exact``). ``acronym_only`` is not a
    title match: the caller decides whether the acronym is enough.
    """
    status = title_agreement(name, title, acronym_norm)["status"]
    if exact:
        return status == "same"
    return status in ("same", "subset", "overlap")


def spells_acronym(acronym_norm, title):
    """Whether an acronym is made of the initials of a title's words.

    ``ISCAS`` spells "International Symposium on Circuits and Systems",
    ``AJCAI`` "Australasian Joint Conference on Artificial Intelligence";
    ``ARIN`` does not spell "International Conference on Artificial
    Intelligence". Each distinctive word gives its initial; generic words
    ("International", "Conference", "on", "and") may give theirs or not.

    Parameters
    ----------
    acronym_norm
        Normalized acronym.
    title
        Ranking-table title.

    Returns
    -------
    A bool.
    """
    letters = re.sub(r"[^a-z]", "", (acronym_norm or "").lower())
    text = re.sub(r"\([^)]*\)", " ", fold(title))
    words = [word for word in re.split(r"[^a-z]+", text) if word]
    if len(letters) < 2 or not words:
        return False
    optional = [word in GENERIC_WORDS or word in FILLER_WORDS for word in words]

    @lru_cache(maxsize=None)
    def fits(position, at):
        if at == len(words):
            return position == len(letters)
        if position < len(letters) and words[at][0] == letters[position] and fits(position + 1, at + 1):
            return True
        return optional[at] and fits(position, at + 1)

    return fits(0, 0)


RANK_ORDER = ("A*", "A", "B", "C")


def ranking_rows(tables, sources, acronym_norm):
    """Ranking-table rows of one acronym, newest table first.

    Parameters
    ----------
    tables
        Output of :func:`~pipeline.normalize.ranking.load_tables`, or ``None``.
    sources
        Ranking sources in order of preference.
    acronym_norm
        Normalized acronym.

    Returns
    -------
    A list of ``(source, row)`` pairs.
    """
    found = []
    for source in sources or []:
        for row in (tables or {}).get(source["id"], []):
            if row["acronym_norm"] == acronym_norm:
                found.append((source, row))
    return found


def ranked_tier(names, rows, acronym_norm):
    """How well a group of editions is ranked under its acronym.

    A group is ranked when one of its names matches the title of a ranking
    row with the same acronym (see :func:`same_title`), as the ranking join
    asks. The tier is the
    rank in the newest ``latest`` table that gives a verdict, as
    ``rank_latest`` does.

    Parameters
    ----------
    names
        Names of the group's editions.
    rows
        Output of :func:`ranking_rows` for the acronym.
    acronym_norm
        Normalized acronym.

    Returns
    -------
    ``None`` when no row matches, else the position of the tier in
    ``RANK_ORDER`` (``len(RANK_ORDER)`` for any other label).
    """
    matched = [(source, row) for source, row in rows
               if any(same_title(name, row["title"], acronym_norm) for name in names if name)]
    if not matched:
        return None
    for source, row in matched:
        if source.get("latest") and row["rank"] in RANK_ORDER:
            return RANK_ORDER.index(row["rank"])
    return len(RANK_ORDER)


def assign_series(clusters, tables=None, sources=None):
    """Give every cluster a series id that links editions across years.

    Clusters with the same normalized acronym are one series when their
    names match on their distinctive words (:func:`same_series_name`) or
    their event sites are the same once the year is taken out
    (:func:`~pipeline.normalize.text.site_stem`: ``www2025.thewebconf.org``
    and ``www2026.thewebconf.org``, ``conf.researchr.org/home/icse-2026``
    and ``/home/icse-2027``). A cluster whose name has no distinctive
    words ("Interspeech") and no shared site joins the series that keeps the
    plain acronym.

    When one acronym covers several series, the plain acronym goes to the
    series that a ranking table lists under that acronym with a matching
    title, the best ranked first, so that ``ccs`` is ACM CCS and ``icse`` the
    International Conference on Software Engineering whatever else uses the
    acronym. Among series no table ranks, the one with most editions keeps
    it. The others get a short hash of their distinctive words, which do not
    change with the year or the edition's number, so the id stays the same
    from one edition to the next.

    Parameters
    ----------
    clusters
        Clusters from :func:`merge_across_sources`.
    tables
        Ranking tables from :func:`~pipeline.normalize.ranking.load_tables`.
    sources
        Ranking sources in order of preference (``ranking_sources.yaml``).

    Returns
    -------
    A list of series ids, one per cluster, or ``None`` for a cluster without
    an acronym.
    """
    heads = [latest(cluster) for cluster in clusters]
    by_acronym = {}
    for index, head in enumerate(heads):
        if head["acronym_norm"]:
            by_acronym.setdefault(head["acronym_norm"], []).append(index)
    series = [None] * len(clusters)
    for acronym, indexes in by_acronym.items():
        indexes = sorted(indexes, key=lambda item: (heads[item]["year"] or 0, heads[item]["ref"]))
        names = {index: representative(clusters[index])["name"] for index in indexes}
        words = {index: series_words(names[index], acronym) for index in indexes}
        stems = {index: {site_stem(site(item)) for item in clusters[index]} - {""} for index in indexes}
        finder = UnionFind(len(indexes))
        for position, left in enumerate(indexes):
            for offset, right in enumerate(indexes[position + 1:], start=position + 1):
                if stems[left] & stems[right] or same_series_name(names[left], names[right], acronym):
                    finder.union(position, offset)
        groups, loose = [], []
        for members in finder.groups():
            members = [indexes[position] for position in members]
            if len(members) == 1 and not words[members[0]]:
                loose.append(members[0])
                continue
            named = [index for index in members if words[index]]
            groups.append({"members": members, "words": words[named[0]] if named else ""})
        if not groups:
            groups.append({"members": [], "words": ""})
        rows = ranking_rows(tables, sources, acronym)
        for group in groups:
            tier = ranked_tier([names[index] for index in group["members"]], rows, acronym)
            group["key"] = (tier is None, tier if tier is not None else 0, -len(group["members"]), group["words"])
        groups.sort(key=lambda group: group["key"])
        groups[0]["members"].extend(loose)
        base = slugify(acronym)
        for position, group in enumerate(groups):
            series_id = base if position == 0 else f"{base}-{short_hash(group['words'])}"
            for index in group["members"]:
                series[index] = series_id
    return series


def assign_edition_ids(series_ids, clusters):
    """Stable edition ids such as ``icassp-2027``.

    Parameters
    ----------
    series_ids
        Output of :func:`assign_series`.
    clusters
        Clusters from :func:`merge_across_sources`.

    Returns
    -------
    A list of edition ids, ``None`` where the cluster has no series or year.
    """
    ids = [None] * len(clusters)
    by_base = {}
    for index, (series_id, cluster) in enumerate(zip(series_ids, clusters)):
        head = latest(cluster)
        if series_id and head["year"]:
            by_base.setdefault(f"{series_id}-{head['year']}", []).append(index)
    for base, indexes in by_base.items():
        # Two editions of one series in one year (a workshop held at two
        # conferences): the plain id goes to the event rather than a track,
        # then to the smallest source ref, which does not depend on the order
        # the records were read in.
        indexes.sort(key=lambda index: (all(track_only(item) for item in clusters[index]),
                                        min(item["ref"] for item in clusters[index])))
        for position, index in enumerate(indexes):
            if position == 0:
                ids[index] = base
            else:
                refs = sorted(item["ref"] for item in clusters[index])
                ids[index] = f"{base}-{short_hash(refs[0])}"
    return ids


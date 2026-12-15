"""Merge duplicate records within a source and across sources (section 4.2)."""

import re
from datetime import date

from rapidfuzz import fuzz, process

from .text import fold, is_shared_host, short_hash, slugify

NAME_MATCH = 90
SERIES_NAME_MATCH = 80
START_WINDOW_DAYS = 3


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
    """Identity of a record inside its source, tolerant to slug variants.

    ``tritonnext2027`` and ``tritonnext-2027`` on EasyChair give the same key.

    Parameters
    ----------
    candidate
        Candidate record.

    Returns
    -------
    A string key.
    """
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


def preference(item):
    """Sort key of a record, best last: official, then main event, then newest.

    A record that its source marks as a conference comes before the source's
    other records of the same edition, so that a track or competition of a
    conference (OpenReview's ``NeurIPS.cc/2026/Competition/...``) does not
    give the edition its name.

    Parameters
    ----------
    item
        Candidate record.

    Returns
    -------
    A tuple to sort or compare by.
    """
    main = str(item.get("kind_raw") or "").strip().lower() == "conference"
    return (item["official"], main, item["fetched_at"])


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
    match at 90 or more or they start on the same day, which catches an event
    listed twice by the same source.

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
                    if same_start or names >= NAME_MATCH:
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


def signals(left, right):
    """Which of the four matching signals two records share.

    Parameters
    ----------
    left
        Representative candidate of the first group.
    right
        Representative candidate of the second group.

    Returns
    -------
    A list of signal names among ``acronym_year``, ``host``, ``start`` and
    ``name``. Records whose years are both known and differ share nothing.
    """
    if left["year"] and right["year"] and left["year"] != right["year"]:
        return []
    found = []
    if left["acronym_norm"] and left["acronym_norm"] == right["acronym_norm"] and left["year"] == right["year"]:
        found.append("acronym_year")
    if left["host"] and left["host"] == right["host"] and not is_shared_host(left["host"]):
        found.append("host")
    apart = _days_apart(left["start"], right["start"])
    if apart is not None and apart <= START_WINDOW_DAYS:
        found.append("start")
    if left["name"] and right["name"]:
        # token_set_ratio scores 100 when one name's words are a subset of the
        # other's, so "International Conference on Machine Learning" would match
        # "... Conference on Machine Learning and Soft Computing". When the two
        # records give unrelated acronyms (neither holds the other, as KDD and
        # SIGKDD or IJCNLP and IJCNLP-AACL do), ask for the whole names to
        # match.
        scorer = fuzz.token_set_ratio
        if unrelated_acronyms(left["acronym_norm"], right["acronym_norm"]):
            scorer = fuzz.token_sort_ratio
        if scorer(fold(left["name"]), fold(right["name"])) >= NAME_MATCH:
            found.append("name")
    return found


def merge_across_sources(groups, same_pairs=(), different_pairs=()):
    """Merge groups from different sources that describe the same edition.

    Two groups are merged when they share at least two of the four signals of
    section 4.2. A pair that shares exactly one signal other than the start
    date is reported as a possible duplicate. A shared start date alone is not
    reported, because many unrelated events start on the same day.

    Parameters
    ----------
    groups
        Output of :func:`merge_within_source`.
    same_pairs
        Pairs of source refs that a reviewer marked as the same edition.
    different_pairs
        Pairs of source refs that a reviewer marked as different editions.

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
        if head["host"] and not is_shared_host(head["host"]):
            buckets.setdefault(("host", head["host"]), []).append(index)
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
        shared = signals(heads[left], heads[right])
        if len(shared) >= 2:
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
    still_possible = []
    for entry in possible:
        left_ref, right_ref = entry["refs"][0][0], entry["refs"][1][0]
        if any(left_ref in refs and right_ref in refs for refs in merged_refs):
            continue
        still_possible.append(entry)
    return clusters, still_possible


def assign_series(clusters):
    """Give every cluster a series id that links editions across years.

    Editions share a series when their normalized acronyms are equal and their
    full names match at 80 or more. When one acronym covers several unrelated
    names, the largest group keeps the plain acronym as its id and the others
    get a short hash of their name added.

    Parameters
    ----------
    clusters
        Clusters from :func:`merge_across_sources`.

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
        groups = []
        for index in sorted(indexes, key=lambda item: (heads[item]["year"] or 0, heads[item]["ref"])):
            name = fold(heads[index]["name"])
            placed = False
            for group in groups:
                if not name or not group["name"] or fuzz.token_set_ratio(name, group["name"]) >= SERIES_NAME_MATCH:
                    group["members"].append(index)
                    group["name"] = group["name"] or name
                    placed = True
                    break
            if not placed:
                groups.append({"name": name, "members": [index]})
        groups.sort(key=lambda group: (-len(group["members"]), group["name"]))
        base = slugify(acronym)
        for position, group in enumerate(groups):
            series_id = base if position == 0 else f"{base}-{short_hash(group['name'])}"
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
    ids = []
    taken = {}
    for series_id, cluster in zip(series_ids, clusters):
        head = latest(cluster)
        if not series_id or not head["year"]:
            ids.append(None)
            continue
        edition_id = f"{series_id}-{head['year']}"
        if edition_id in taken:
            refs = sorted(item["ref"] for item in cluster)
            edition_id = f"{edition_id}-{short_hash(refs[0])}"
        taken[edition_id] = True
        ids.append(edition_id)
    return ids


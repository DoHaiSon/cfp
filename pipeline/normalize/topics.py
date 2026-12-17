"""Assign topics from the fixed taxonomy (section 4.4). No AI model is used."""

import re

from .label_topics import LabelRules
from .text import fold

#: Unicode hyphens and dashes read as ``-`` (``Event‐Based`` is ``event-based``).
_DASHES = re.compile("[\u2010\u2011\u2012\u2013]")


class Taxonomy:
    """Topic ids, labels and keyword rules loaded from ``topics.yaml``."""

    def __init__(self, topics, source_map=None, for_map=None, fallback=None, label_rules=None):
        """Build the keyword patterns.

        Parameters
        ----------
        topics
            List of dicts with ``id``, ``en``, ``vi``, ``keywords`` and an
            optional ``exclude`` list of phrases removed before matching, so
            that ``neural networks`` does not count as networking.
        source_map
            Dict from a source's topic label to a list of topic ids, or to a
            dict with ``topics``, ``allowed`` and ``fallback`` for a coarse
            category, read from ``source_topic_map.yaml``. Labels are
            compared folded.
        for_map
            Dict with ``codes`` (Field of Research code to a dict with
            ``allowed`` and ``fallback``) and ``cross_cutting`` (topic ids),
            read from ``for_topic_map.yaml``.
        fallback
            Dict with ``tag_anchors``, read from ``topic_fallback.yaml``:
            words of an edition name that show the event is in a field the
            taxonomy covers, so that weak source tags may be trusted (see
            :func:`assign_topics`).

        label_rules
            Dict read from ``source_label_rules.yaml``, for source labels that
            ``source_map`` does not list (see :mod:`label_topics`).

        Each topic may also have ``fallback_keywords``: broader words that
        are matched, together with ``keywords``, only for an edition that no
        stronger signal gives a topic, and ``general_keywords``: words of a
        general topic (``computer science``, ``engineering``), given only to
        an edition that nothing else gives a topic.
        """
        self.topics = topics
        self.ids = [topic["id"] for topic in topics]
        self.patterns = []
        self.fallback_patterns = []
        for topic in topics:
            excluded = [fold(phrase) for phrase in topic.get("exclude", []) if phrase]
            words = [fold(word) for word in topic.get("keywords", []) if word]
            if words:
                self.patterns.append((topic["id"], self._pattern(words), excluded))
            words += [fold(word) for word in topic.get("fallback_keywords", []) if word]
            if words:
                self.fallback_patterns.append((topic["id"], self._pattern(words), excluded))
        anchors = [fold(word) for word in (fallback or {}).get("tag_anchors", []) if word]
        self.anchor_pattern = self._pattern(anchors) if anchors else None
        self.source_map = {fold(label): self._entry(value) for label, value in (source_map or {}).items()}
        for_map = for_map or {}
        self.for_codes = {str(code).strip().upper(): self._entry(value)
                          for code, value in (for_map.get("codes") or {}).items()}
        self.cross_cutting = set(self._ids(for_map.get("cross_cutting")))
        self.labels = LabelRules(self, label_rules)

    @staticmethod
    def _pattern(words):
        """Regular expression matching any of the words as a whole word."""
        return re.compile(r"\b(?:" + "|".join(re.escape(word) for word in sorted(set(words), key=len, reverse=True))
                          + r")\b")

    def _ids(self, value):
        """Known topic ids of a list, a single id or ``all``."""
        if value == "all":
            return list(self.ids)
        value = [value] if isinstance(value, str) else list(value or [])
        return [item for item in value if item in self.ids]

    def _entry(self, value):
        """A mapping entry as a dict of id sets ``topics``, ``allowed`` and ``fallback``.

        A plain list means ids that are always assigned. ``fallback`` ids are
        also ``allowed``.
        """
        if not isinstance(value, dict):
            return {"topics": set(self._ids(value)), "allowed": set(), "fallback": set()}
        fallback = set(self._ids(value.get("fallback")))
        return {"topics": set(self._ids(value.get("topics"))),
                "allowed": set(self._ids(value.get("allowed"))) | fallback, "fallback": fallback}

    def ordered(self, found):
        """Topic ids of a set in taxonomy order."""
        return [topic for topic in self.ids if topic in found]

    def from_source(self, labels, named=()):
        """Topic ids for topic labels given by a source.

        Parameters
        ----------
        labels
            Labels as written by the source.
        named
            Topic ids named by the edition name (:meth:`from_name`). A coarse
            category gives those of its ``allowed`` ids, or its ``fallback``
            when the name names none of them.

        Returns
        -------
        A tuple ``(ids, unmapped)``: mapped topic ids in taxonomy order and the
        labels that have no mapping yet.
        """
        found, _, unmapped = self.source_topics(labels, named)
        return self.ordered(found), unmapped

    def source_topics(self, labels, named):
        """Source topics as ``(all ids, ids not taken from a fallback, unmapped labels)``."""
        named = set(named)
        found, firm = set(), set()
        unmapped = []

        def add(entry):
            nonlocal found, firm
            hits = named & entry["allowed"]
            firm |= entry["topics"] | hits
            found |= entry["topics"] | hits | (set() if hits else entry["fallback"])

        for label in labels or []:
            key = fold(label)
            if key in self.source_map:
                add(self.source_map[key])
            elif key in self.ids:
                found.add(key)
                firm.add(key)
            else:
                kind, value = self.labels.resolve(label)
                if kind == "mapped":
                    add(value)
                elif kind == "unmapped":
                    unmapped.append(label)
        return found, firm, unmapped

    def unlisted_labels(self, labels):
        """Labels that the source map does not list as written, nor as a topic id."""
        return [label for label in labels or [] if fold(label) not in self.source_map and fold(label) not in self.ids
                and self.labels.resolve(label)[0] != "mapped"]

    def from_codes(self, codes, named, by_name=()):
        """Topic ids for the Field of Research codes of a ranking row.

        Parameters
        ----------
        codes
            Codes as written in the table, primary first (``4603``, ``0801``,
            ``46``, ``CSE``).
        named
            Topic ids named by the edition name or by source labels.
        by_name
            Topic ids named by the edition name alone. When the name names
            topics (other than cross-cutting ones) and no code allows any of
            them, the row is not trusted and nothing is returned: the ranking
            match is then often a different series with the same acronym, or
            the code is too far from what the conference is about.

        Returns
        -------
        Topic ids in taxonomy order: the named ids that some code allows, or,
        when none is named, the fallback of the first code that has one; plus
        named cross-cutting ids. Empty when no code is known, none gives a
        topic or the codes disagree with the name.
        """
        named = set(named)
        entries = []
        for code in codes or []:
            code = str(code).strip().upper()
            entry = self.for_codes.get(code) or (self.for_codes.get(code[:2]) if code[:2].isdigit() else None)
            if entry is not None:
                entries.append(entry)
        if not entries:
            return []
        allowed = set().union(*(entry["topics"] | entry["allowed"] for entry in entries))
        field_by_name = set(by_name) - self.cross_cutting
        if field_by_name and not field_by_name & allowed:
            return []
        found = (named & allowed) - self.cross_cutting
        if not found:
            found = set(next((entry["fallback"] for entry in entries if entry["fallback"]), ()))
        found |= set().union(*(entry["topics"] for entry in entries))
        if found:
            found |= named & self.cross_cutting
        return self.ordered(found)

    def from_name(self, name):
        """Topic ids whose keywords appear as whole words in a name.

        Parameters
        ----------
        name
            Full name of the event.

        Returns
        -------
        Topic ids in taxonomy order.
        """
        return self._match(name, self.patterns)

    def from_text(self, text):
        """Topic ids whose keywords or fallback keywords appear in a text.

        Parameters
        ----------
        text
            Name of the event and any other text about it.

        Returns
        -------
        Topic ids in taxonomy order.
        """
        return self._match(text, self.fallback_patterns)

    def anchored(self, name):
        """Whether a name has one of the ``tag_anchors`` words."""
        return bool(self.anchor_pattern and self.anchor_pattern.search(fold(name)))

    @staticmethod
    def _match(text, patterns):
        """Topic ids of the patterns found in a folded text."""
        text = _DASHES.sub("-", fold(text))
        if not text:
            return []
        found = []
        for topic, pattern, excluded in patterns:
            checked = text
            for phrase in excluded:
                checked = checked.replace(phrase, " ")
            if pattern.search(checked):
                found.append(topic)
        return found

def assign_topics(name, source_labels, taxonomy, previous=None, override=None, for_codes=None, about=None,
                  listed=None, related=None, parent=None):
    """Topics for one edition, following the order of section 4.4.

    The order is: reviewer override, Field of Research codes of the series'
    ranking row, source labels, keyword rules on the name, the previous
    edition of the series. Ranking codes come first because aggregator
    categories are coarse and sometimes wrong (ccfddl files ICASSP under
    graphics), while CORE gives each conference its own field. A code names
    a field, not a topic, so the name and the source labels pick topics
    inside the field (see ``data/taxonomy/for_topic_map.yaml``).

    An edition that none of these gives a topic falls back, in order, to:
    the nearest other edition of the series (``related``); keyword rules,
    with the broader ``fallback_keywords``, over the name, the text the
    sources give about the event and the source labels that have no mapping;
    the conference a workshop is held at (``parent``); the category tags
    of the source listings the edition was found in; the topics that source
    labels outside the map give by keyword (:mod:`label_topics`); and, last,
    a general topic named by ``general_keywords`` in the name or a label.
    Source labels without a
    mapping and listing tags are often added by organizers to every call they
    post (WikiCFP files civil engineering calls under telecommunications), so
    they count only when the name has one of the ``tag_anchors`` words of
    ``topic_fallback.yaml``. A fallback never changes an edition that a
    stronger signal already gives a topic.

    Parameters
    ----------
    name
        Full name.
    source_labels
        Topic labels from all sources of the edition.
    taxonomy
        A :class:`Taxonomy`.
    previous
        Resolved topic ids of the previous edition of the same series.
    override
        Topic ids set by a reviewer, or ``None``.
    for_codes
        Field of Research codes of the ranking row matched to the series, or
        ``None``.
    about
        Other text the sources give about the event, or ``None``.
    listed
        Category tags of the source listings, or ``None``.
    related
        Topic ids of the nearest other edition of the series that has topics
        from a stronger signal, or ``None``.
    parent
        Topic ids of the edition of the conference a workshop is held at, or
        ``None``.

    Returns
    -------
    A dict with ``value`` (list of ids), ``status``, ``method``
    (``override``, ``ranking_for``, ``source_topic``, ``keyword_rule``,
    ``inherited`` or ``none``), ``reason``, ``unmapped`` (source labels
    without a mapping) and ``fallback`` (true when the value comes from a
    fallback, so that it may change once ``related`` or ``parent`` is known).
    """
    def result(value, method, weak=False):
        return {"value": list(value), "status": "resolved", "method": method, "reason": None, "unmapped": unmapped,
                "fallback": weak}

    if override is not None:
        unmapped = []
        return result([topic for topic in override if topic in taxonomy.ids], "override")
    by_name = taxonomy.from_name(name)
    found, firm, unmapped = taxonomy.source_topics(source_labels, by_name)
    if for_codes:
        by_code = taxonomy.from_codes(for_codes, set(by_name) | firm, by_name)
        if by_code:
            return result(by_code, "ranking_for")
    if found:
        return result(taxonomy.ordered(found), "source_topic")
    if by_name:
        return result(by_name, "keyword_rule")
    if previous:
        return result(previous, "inherited")
    if related:
        return result(related, "inherited", True)
    anchored = taxonomy.anchored(name)
    unlisted = taxonomy.unlisted_labels(source_labels)
    text = " ; ".join([name or "", about or ""] + (unlisted if anchored else []))
    by_text = taxonomy.from_text(text)
    if by_text:
        return result(by_text, "keyword_rule", True)
    if parent:
        return result(parent, "inherited", True)
    if listed and anchored:
        by_tag = taxonomy.from_source(listed, by_text)[0]
        if by_tag:
            return result(by_tag, "source_topic", True)
    _, by_label, general_labels, _ = taxonomy.labels.label_topics(source_labels)
    if by_label:
        return result(taxonomy.ordered(by_label), "source_topic", True)
    general = taxonomy.labels.general(name) or taxonomy.ordered(general_labels)
    if general:
        return result(general, "keyword_rule", True)
    reason = "no topic keyword in the name"
    if unmapped:
        reason += ". Source topics without a mapping: " + ", ".join(unmapped[:5])
    return {"value": [], "status": "unknown", "method": "none", "reason": reason, "unmapped": unmapped,
            "fallback": True}

def ranking_codes(per_table, tables, sources, acronym_norm):
    """Field of Research codes of the ranking row matched to a series.

    The match is the one :func:`ranking.rank_series` already made; this only
    finds the matched row again by its title. The newest table whose matched
    row has codes wins.

    Parameters
    ----------
    per_table
        Results of ``ranking.rank_series`` for the series (table id to match).
    tables
        Output of ``ranking.load_tables``.
    sources
        Ranking sources from ``ranking_sources.yaml`` with ``id`` and ``year``.
    acronym_norm
        Normalized acronym of the series, to choose between rows with the same
        title.

    Returns
    -------
    A dict with ``source`` and ``codes``, or ``None``.
    """
    order = sorted(sources, key=lambda source: -int(source.get("year") or 0))
    for source in order:
        result = per_table.get(source["id"])
        if not result or result["match"] not in ("exact_acronym", "fuzzy_title", "override") or not result.get("title"):
            continue
        title = fold(result["title"])
        rows = [row for row in tables.get(source["id"], []) if fold(row["title"]) == title]
        rows = [row for row in rows if row["acronym_norm"] == acronym_norm] or rows
        if rows and rows[0].get("for_codes"):
            return {"source": source["id"], "codes": list(rows[0]["for_codes"])}
    return None

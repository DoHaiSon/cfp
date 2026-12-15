"""Assign topics from the fixed taxonomy (section 4.4). No AI model is used."""

import re

from .text import fold


class Taxonomy:
    """Topic ids, labels and keyword rules loaded from ``topics.yaml``."""

    def __init__(self, topics, source_map=None):
        """Build the keyword patterns.

        Parameters
        ----------
        topics
            List of dicts with ``id``, ``en``, ``vi``, ``keywords`` and an
            optional ``exclude`` list of phrases removed before matching, so
            that ``neural networks`` does not count as networking.
        source_map
            Dict from a source's topic label to a list of topic ids, read from
            ``source_topic_map.yaml``. Labels are compared folded.
        """
        self.topics = topics
        self.ids = [topic["id"] for topic in topics]
        self.patterns = []
        for topic in topics:
            words = [fold(word) for word in topic.get("keywords", []) if word]
            if not words:
                continue
            pattern = r"\b(?:" + "|".join(re.escape(word) for word in sorted(words, key=len, reverse=True)) + r")\b"
            excluded = [fold(phrase) for phrase in topic.get("exclude", []) if phrase]
            self.patterns.append((topic["id"], re.compile(pattern), excluded))
        self.source_map = {}
        for label, ids in (source_map or {}).items():
            ids = [ids] if isinstance(ids, str) else list(ids or [])
            self.source_map[fold(label)] = [item for item in ids if item in self.ids]

    def from_source(self, labels):
        """Topic ids for topic labels given by a source.

        Parameters
        ----------
        labels
            Labels as written by the source.

        Returns
        -------
        A tuple ``(ids, unmapped)``: mapped topic ids in taxonomy order and the
        labels that have no mapping yet.
        """
        found = set()
        unmapped = []
        for label in labels or []:
            key = fold(label)
            if key in self.source_map:
                found.update(self.source_map[key])
            elif key in self.ids:
                found.add(key)
            else:
                unmapped.append(label)
        return [topic for topic in self.ids if topic in found], unmapped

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
        text = fold(name)
        if not text:
            return []
        found = []
        for topic, pattern, excluded in self.patterns:
            checked = text
            for phrase in excluded:
                checked = checked.replace(phrase, " ")
            if pattern.search(checked):
                found.append(topic)
        return found


def assign_topics(name, source_labels, taxonomy, previous=None, override=None):
    """Topics for one edition, following the order of section 4.4.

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

    Returns
    -------
    A dict with ``value`` (list of ids), ``status``, ``method``, ``reason``
    and ``unmapped`` (source labels without a mapping).
    """
    if override is not None:
        ids = [topic for topic in override if topic in taxonomy.ids]
        return {"value": ids, "status": "resolved", "method": "override", "reason": None, "unmapped": []}
    mapped, unmapped = taxonomy.from_source(source_labels)
    if mapped:
        return {"value": mapped, "status": "resolved", "method": "source_topic", "reason": None, "unmapped": unmapped}
    by_name = taxonomy.from_name(name)
    if by_name:
        return {"value": by_name, "status": "resolved", "method": "keyword_rule", "reason": None, "unmapped": unmapped}
    if previous:
        return {"value": list(previous), "status": "resolved", "method": "inherited", "reason": None, "unmapped": unmapped}
    reason = "no topic keyword in the name"
    if unmapped:
        reason += ". Source topics without a mapping: " + ", ".join(unmapped[:5])
    return {"value": [], "status": "unknown", "method": "none", "reason": reason, "unmapped": unmapped}

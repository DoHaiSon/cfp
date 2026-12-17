"""Read the topic of a source label that ``source_topic_map.yaml`` does not list.

Sources write their own topic labels, and WikiCFP alone has hundreds of
them, typed by the organizers of each call: ``networks``, ``6G``,
``computer-graphics``, ``1. multi-agent systems``, ``artificial intelligene``,
``signal processing for communic`` (cut by the listing). Listing every one in
``source_topic_map.yaml`` by hand never ends, so a label that the map does not
list is read with the same keyword rules that ``topics.yaml`` gives for names:

1. The label is cleaned: list numbers, slashes, dashes and stray punctuation
   go, so ``natural-language-processing`` reads ``natural language
   processing``; the cleaned label is looked up in the map and as a topic id.
2. Keywords of ``topics.yaml`` (then the broader ``fallback_keywords``) found
   as whole words in the cleaned label give its topics.
3. A label that differs from one keyword or topic name by a typing slip (same
   first letter, similarity of at least ``FUZZY_MIN``) takes that topic.
4. Words of a general topic (``general_keywords``: ``computer science``,
   ``engineering``) give that general topic.
5. Labels listed under ``ignore`` in ``source_label_rules.yaml`` name no field
   (``applications``, ``workshop``) and give nothing.

What is left stays unmapped and goes to the review queue as before.

Topics read this way are weaker than a mapped label: organizers tick many
popular categories on a listing site, so these topics count only for an
edition that no ranking code, mapped label, name keyword or earlier edition
gives a topic (see :func:`topics.assign_topics`).
"""

import re

from rapidfuzz import fuzz

from .text import fold

#: Smallest similarity (0 to 100) for a label to count as a misspelt keyword.
FUZZY_MIN = 90
#: Labels and keywords shorter than this are never matched by similarity.
FUZZY_MIN_LENGTH = 8

_NUMBERING = re.compile(r"^\s*(?:\(?\d{1,2}|\(?[a-z])[.)]\s+")
_DECIMAL = re.compile(r"(?<=\d)[.,](?=\d)")
_SEPARATORS = re.compile(r"[\-_/\\|&+;:,()\[\]{}'\"*!?#\u2010-\u2015\u200b]+|\.(?!\d)")


def clean_label(label):
    """Folded label without list numbers, separators or stray punctuation.

    Parameters
    ----------
    label
        Topic label as written by a source.

    Returns
    -------
    The cleaned label, ``""`` when nothing is left.

    Examples
    --------
    ``"1. multi-agent systems"`` gives ``"multi agent systems"`` and
    ``"security/ defence studies/"`` gives ``"security defence studies"``.
    """
    text = fold(label)
    text = _NUMBERING.sub("", text)
    text = _DECIMAL.sub(".", text)
    text = _SEPARATORS.sub(" ", text)
    return re.sub(r"\s+", " ", text).strip()


class LabelRules:
    """Keyword reading of source labels (see the module documentation)."""

    def __init__(self, taxonomy, rules=None):
        """Prepare the rules.

        Parameters
        ----------
        taxonomy
            The :class:`topics.Taxonomy` whose keywords and maps are used.
        rules
            Dict read from ``source_label_rules.yaml`` with an ``ignore``
            list of labels that name no field.
        """
        self.taxonomy = taxonomy
        rules = rules or {}
        self.ignore = {clean_label(label) for label in rules.get("ignore") or [] if label}
        self.cleaned_map = {}
        for key, entry in taxonomy.source_map.items():
            self.cleaned_map.setdefault(clean_label(key), entry)
        self.id_by_words = {topic_id.replace("-", " "): topic_id for topic_id in taxonomy.ids}
        self.general_patterns = []
        keywords = {}
        for topic in taxonomy.topics:
            general = [fold(word) for word in topic.get("general_keywords", []) if word]
            if general:
                self.general_patterns.append((topic["id"], taxonomy._pattern(general), []))
            for kind in ("en", "keywords", "fallback_keywords", "general_keywords"):
                words = topic.get(kind) or []
                for word in [words] if isinstance(words, str) else words:
                    word = clean_label(word)
                    if len(word) >= FUZZY_MIN_LENGTH:
                        keywords.setdefault(word, set()).add(topic["id"])
        self.fuzzy_keywords = sorted(keywords.items())
        self.general_ids = [topic_id for topic_id, _, _ in self.general_patterns]
        self._cache = {}

    def resolve(self, label):
        """How a label not found in the map as written gives topics.

        Parameters
        ----------
        label
            Topic label as written by a source.

        Returns
        -------
        A tuple ``(kind, value)``. ``kind`` is ``mapped`` (``value`` is an
        entry of the source map, used as a mapped label), ``keyword`` or
        ``general`` (``value`` is a list of topic ids), ``ignored`` (an empty
        list) or ``unmapped`` (``None``).
        """
        if label in self._cache:
            return self._cache[label]
        self._cache[label] = result = self._resolve(label)
        return result

    def _resolve(self, label):
        cleaned = clean_label(label)
        if not cleaned:
            return "ignored", []
        if cleaned in self.cleaned_map:
            return "mapped", self.cleaned_map[cleaned]
        if cleaned in self.id_by_words:
            return "keyword", [self.id_by_words[cleaned]]
        if cleaned in self.ignore:
            return "ignored", []
        text = cleaned + " ; " + _NUMBERING.sub("", fold(label))
        found = self.taxonomy.from_name(text) or self.taxonomy.from_text(text)
        if found:
            return "keyword", found
        found = self._fuzzy(cleaned)
        if found:
            return "keyword", found
        found = self.general(text)
        if found:
            return "general", found
        return "unmapped", None

    def _fuzzy(self, cleaned):
        """Topic ids of the keyword that a misspelt label stands for."""
        if len(cleaned) < FUZZY_MIN_LENGTH:
            return []
        best, ids = 0, set()
        for word, topic_ids in self.fuzzy_keywords:
            if word[0] != cleaned[0] or abs(len(word) - len(cleaned)) > 3:
                continue
            score = fuzz.ratio(cleaned, word)
            if score > best:
                best, ids = score, set(topic_ids)
            elif score == best:
                ids |= topic_ids
        # General words are read by :meth:`general`, after every field.
        ids -= set(self.general_ids)
        if best < FUZZY_MIN or not ids:
            return []
        return self.taxonomy.ordered(ids)

    def general(self, text):
        """General topic ids whose ``general_keywords`` appear in a text.

        Parameters
        ----------
        text
            Name of an event, or a label.

        Returns
        -------
        Topic ids in taxonomy order. Words already read for an earlier general
        topic are not read again, so ``information technology`` gives
        computing alone and not also engineering for ``technology``.
        """
        found = []
        for topic_id, pattern, excluded in self.general_patterns:
            if self.taxonomy._match(text, [(topic_id, pattern, excluded)]):
                found.append(topic_id)
                text = pattern.sub(" ; ", fold(text))
        return found

    def label_topics(self, labels):
        """Topics that labels outside the source map give.

        Parameters
        ----------
        labels
            Labels as written by the sources, mapped ones included: those
            found in the source map as written are skipped here.

        Returns
        -------
        A tuple ``(mapped, keyword, general, unmapped)``: entries of the
        source map found for cleaned labels, topic ids read from keywords,
        general topic ids, and the labels nothing reads.
        """
        mapped, keyword, general, unmapped = [], set(), set(), []
        for label in labels or []:
            if fold(label) in self.taxonomy.source_map or fold(label) in self.taxonomy.ids:
                continue
            kind, value = self.resolve(label)
            if kind == "mapped":
                mapped.append(value)
            elif kind == "keyword":
                keyword |= set(value)
            elif kind == "general":
                general |= set(value)
            elif kind == "unmapped":
                unmapped.append(label)
        return mapped, keyword, general, unmapped

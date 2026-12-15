"""Small text helpers shared by the normalization steps."""

import hashlib
import re
import unicodedata
from urllib.parse import urlparse

# Hosts that many unrelated events share. Matching on them says nothing about
# whether two records describe the same event.
SHARED_HOSTS = {
    "easychair.org", "www.easychair.org", "edas.info", "www.edas.info",
    "sites.google.com", "www.wikicfp.com", "wikicfp.com", "conferences.ieee.org",
    "www.ieee.org", "ieee.org", "www.acm.org", "acm.org", "www.springer.com",
    "openreview.net", "cmt3.research.microsoft.com", "www.conftool.net",
    "www.conftool.org", "linklings.net", "www.linklings.net", "github.io",
    "www.researchgate.net", "conference-service.com", "www.conference-service.com",
    # Challenge platform: one page per challenge, many challenges per event.
    "synapse.org", "challenges.synapse.org",
}

YEAR_RE = re.compile(r"(?<!\d)(19[5-9]\d|20\d\d)(?!\d)")
SHORT_YEAR_RE = re.compile(r"['’](\d\d)\b")

# Words that say what kind of event a name describes, not which one. Two
# names that share only these words ("International Conference on ...") are
# not the same series.
GENERIC_WORDS = frozenset("""
    international conference conferences symposium symposia workshop workshops
    meeting annual congress edition on of the and in for at to with
    ieee acm ifip iapr isca
""".split())
ORDINAL_WORDS = re.compile(
    r"\b(?:(?:twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)[-\s]?)?"
    r"(?:first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|eleventh|twelfth|"
    r"thirteenth|fourteenth|fifteenth|sixteenth|seventeenth|eighteenth|nineteenth|"
    r"twentieth|thirtieth|fortieth|fiftieth|sixtieth)\b")


def strip_accents(text):
    """Remove diacritics so that comparisons ignore them.

    Parameters
    ----------
    text
        Any string. ``None`` is treated as an empty string.

    Returns
    -------
    The string without combining marks. The Vietnamese letters đ and Đ become
    d and D.
    """
    if not text:
        return ""
    text = text.replace("đ", "d").replace("Đ", "D")
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


def fold(text):
    """Lower-case, accent-free, single-spaced form of a string.

    Parameters
    ----------
    text
        Any string or ``None``.

    Returns
    -------
    The folded string, empty when the input is empty.
    """
    text = strip_accents(text).lower()
    return re.sub(r"\s+", " ", text).strip()


def normalize_acronym(acronym):
    """Canonical acronym used for matching across sources and years.

    The year, a short year such as ``'26``, punctuation and spaces are removed
    and the result is upper-cased, so ``"IEEE ICC'26"``, ``"ICC 2026"`` and
    ``"icc-2026"`` all become ``"ICC"`` once a leading ``IEEE`` or ``ACM`` is
    dropped.

    Parameters
    ----------
    acronym
        Acronym as written by the source.

    Returns
    -------
    The canonical acronym, or an empty string when nothing is left.
    """
    if not acronym:
        return ""
    text = strip_accents(acronym).upper()
    text = YEAR_RE.sub(" ", text)
    text = SHORT_YEAR_RE.sub(" ", text)
    text = re.sub(r"^(IEEE|ACM|IFIP|IAPR|ISCA)[\s/-]+(?=\w)", "", text.strip())
    text = re.sub(r"[^A-Z0-9*+&]", "", text)
    return text


def slugify(text):
    """Lower-case ASCII slug made of letters, digits and dashes.

    Parameters
    ----------
    text
        Any string.

    Returns
    -------
    The slug, for example ``"icassp"`` for ``"ICASSP"``.
    """
    text = strip_accents(text).lower()
    text = re.sub(r"[*]", "star", text)
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-")


def short_hash(text, length=4):
    """Short, stable hexadecimal hash of a string.

    Parameters
    ----------
    text
        Input string.
    length
        Number of hexadecimal characters to keep.

    Returns
    -------
    The first ``length`` characters of the SHA-1 digest.
    """
    return hashlib.sha1((text or "").encode("utf-8")).hexdigest()[:length]


def host_of(url):
    """Host name of a URL without a leading ``www.``.

    Parameters
    ----------
    url
        URL string, with or without a scheme.

    Returns
    -------
    The lower-case host, or an empty string when the URL has none.
    """
    if not url or not isinstance(url, str):
        return ""
    url = url.strip()
    if "://" not in url:
        url = "http://" + url
    try:
        host = urlparse(url).hostname or ""
    except ValueError:
        return ""
    host = host.lower()
    return host[4:] if host.startswith("www.") else host


def is_shared_host(host):
    """Whether a host is a platform shared by many unrelated events.

    Parameters
    ----------
    host
        Host name as returned by :func:`host_of`.

    Returns
    -------
    True for submission systems, aggregators and generic hosting.
    """
    if not host:
        return True
    if host in SHARED_HOSTS or ("www." + host) in SHARED_HOSTS:
        return True
    return host.endswith((".easychair.org", ".edas.info", ".synapse.org"))


def series_words(name, acronym_norm=""):
    """Words of an event name that tell its series apart from others.

    Years, ordinals ("19th", "Forty-First"), numbers, text in brackets, the
    acronym itself and generic words such as "International Conference on"
    are dropped, because they change from one edition to the next or are
    shared by unrelated events. ``"2027 9th International Conference on
    Computer Communication and the Internet (ICCCI 2027)"`` gives
    ``"computer communication internet"``.

    Parameters
    ----------
    name
        Full name of an edition or a ranking-table title.
    acronym_norm
        Normalized acronym of the series, dropped from the words.

    Returns
    -------
    The words joined by single spaces, empty when nothing distinctive is left.
    """
    text = fold(name)
    text = re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", text)
    text = ORDINAL_WORDS.sub(" ", text)
    words = []
    acronym = (acronym_norm or "").lower()
    for word in re.split(r"[^a-z0-9]+", text):
        if not word or any(ch.isdigit() for ch in word) or word in GENERIC_WORDS:
            continue
        if acronym and re.sub(r"[^a-z0-9]", "", word) == re.sub(r"[^a-z0-9]", "", acronym):
            continue
        words.append(word)
    return " ".join(words)


def host_stem(host):
    """Host of an event site with the year taken out of its labels.

    Many series put the year in the host name of each edition's site:
    ``www2026.thewebconf.org``, ``2027.eacl.org``, ``interspeech2026.org``.
    Without the year these become ``thewebconf.org``, ``eacl.org`` and
    ``interspeech.org``, the same for every edition of the series.

    Parameters
    ----------
    host
        Host name as returned by :func:`host_of`.

    Returns
    -------
    The host without years and without a leading ``www``, or an empty
    string for a missing or shared host (see :func:`is_shared_host`).
    """
    if is_shared_host(host):
        return ""
    labels = []
    for label in host.split("."):
        label = YEAR_RE.sub("", label).strip("-")
        if label:
            labels.append(label)
    if labels and labels[0] == "www":
        labels = labels[1:]
    stem = ".".join(labels)
    return "" if stem.count(".") == 0 or is_shared_host(stem) else stem


def find_year(text):
    """First four-digit year in a string.

    Parameters
    ----------
    text
        Any string.

    Returns
    -------
    The year as an int, or ``None``.
    """
    if not text:
        return None
    match = YEAR_RE.search(str(text))
    return int(match.group(1)) if match else None


def stable_json_key(*parts):
    """Join parts into a key used for sorting and hashing.

    Parameters
    ----------
    *parts
        Values converted to strings, ``None`` becomes an empty string.

    Returns
    -------
    The joined key.
    """
    return "|".join("" if part is None else str(part) for part in parts)

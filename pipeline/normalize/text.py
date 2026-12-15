"""Small text helpers shared by the normalization steps."""

import hashlib
import re
import unicodedata
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlparse

import yaml

# Hosts that many unrelated events share, with where each puts the event in
# its URLs. Matching on the host alone says nothing about whether two records
# describe the same event. The list is a taxonomy rule, not code.
SHARED_HOSTS_FILE = Path(__file__).resolve().parents[2] / "data" / "taxonomy" / "shared_hosts.yaml"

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


@lru_cache(maxsize=None)
def shared_host_rules(path=SHARED_HOSTS_FILE):
    """Rules of ``shared_hosts.yaml``, read once.

    Parameters
    ----------
    path
        YAML file, see ``data/taxonomy/shared_hosts.yaml``.

    Returns
    -------
    A dict with ``hosts`` (host name to a dict with ``subdomains`` and
    ``events``, a list of compiled patterns) and ``any_host`` (the patterns
    tried on every other host).
    """
    with open(path, encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    hosts = {}
    for entry in data.get("hosts") or []:
        hosts[str(entry["host"]).lower()] = {
            "subdomains": bool(entry.get("subdomains")),
            "events": [re.compile(pattern) for pattern in entry.get("events") or []],
        }
    any_host = [re.compile(pattern) for pattern in (data.get("any_host") or {}).get("events") or []]
    return {"hosts": hosts, "any_host": any_host}


def shared_host_rule(host):
    """Rule of the shared host that ``host`` is, or is a subdomain of.

    Parameters
    ----------
    host
        Host name as returned by :func:`host_of`.

    Returns
    -------
    The rule dict of :func:`shared_host_rules`, or ``None``.
    """
    hosts = shared_host_rules()["hosts"]
    host = host[4:] if host.startswith("www.") else host
    if host in hosts:
        return hosts[host]
    for name, rule in hosts.items():
        if rule["subdomains"] and host.endswith("." + name):
            return rule
    return None


def is_shared_host(host):
    """Whether a host is a platform shared by many unrelated events.

    Parameters
    ----------
    host
        Host name as returned by :func:`host_of`.

    Returns
    -------
    True for conference platforms, submission systems, aggregators and
    generic hosting listed in ``shared_hosts.yaml``, and for no host.
    """
    if not host:
        return True
    return shared_host_rule(host) is not None


def site_of(url):
    """Event site of a URL: its host and the part of the path naming the event.

    On a host that many events share (:func:`is_shared_host`) the event is
    in the path: ``https://conf.researchr.org/home/icse-2027`` and
    ``https://conf.researchr.org/track/icse-2027/icse-2027-research-track``
    are on the site ``conf.researchr.org/icse-2027``, CHASE's
    ``/home/chase-2027`` on another. On any other host the site is the host,
    except a co-located event that the host serves under ``/home/<event>``
    (``popl27.sigplan.org/home/pepm-2027``).

    Parameters
    ----------
    url
        URL string, with or without a scheme.

    Returns
    -------
    The site, or an empty string when the URL names no event's site (no
    URL, or a shared host's page that names no event).
    """
    host = host_of(url)
    if not host:
        return ""
    rule = shared_host_rule(host)
    text = url.strip()
    if "://" not in text:
        text = "http://" + text
    try:
        parts = urlparse(text)
    except ValueError:
        return "" if rule else host
    path = (parts.path or "/").lower()
    if parts.query:
        path += "?" + parts.query.lower()
    for pattern in rule["events"] if rule else shared_host_rules()["any_host"]:
        match = pattern.match(path)
        groups = [group.strip("/") for group in match.groups() if group and group.strip("/")] if match else []
        if groups:
            return host + "/" + "/".join(groups)
    return "" if rule else host


def site_stem(site):
    """Event site with the year taken out, the same for every edition.

    Parameters
    ----------
    site
        Site as returned by :func:`site_of`.

    Returns
    -------
    :func:`host_stem` of the host (the host itself when it is shared), then
    each path part without its year: ``conf.researchr.org/icse-2027`` gives
    ``conf.researchr.org/icse``, ``usenix.org/fast25`` gives
    ``usenix.org/fast``. An empty string for no site.
    """
    if not site:
        return ""
    host, _, path = site.partition("/")
    stem = host if is_shared_host(host) else host_stem(host)
    if not stem:
        return ""
    parts = []
    for part in path.split("/") if path else []:
        part = YEAR_RE.sub("", part)
        part = re.sub(r"(?<=[a-z_-])\d{2}$", "", part).strip("-_")
        if part:
            parts.append(part)
    return "/".join([stem] + parts)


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

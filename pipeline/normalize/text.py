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
# Indexing and publisher tags that organisers append to an acronym or a name
# ("ICTC--SCI", "MERE--EI", "(Scopus)"). The list is a taxonomy rule, not code.
INDEX_TAGS_FILE = Path(__file__).resolve().parents[2] / "data" / "taxonomy" / "index_tags.yaml"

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
    dropped. Indexing tags (:func:`strip_index_tags`) are taken off first,
    so ``"ICTC--SCI"`` is ``"ICTC"``.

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
    text = strip_accents(strip_index_tags(acronym, "acronym")).upper()
    text = YEAR_RE.sub(" ", text)
    text = SHORT_YEAR_RE.sub(" ", text)
    text = re.sub(r"^(IEEE|ACM|IFIP|IAPR|ISCA)[\s/-]+(?=\w)", "", text.strip())
    text = re.sub(r"[^A-Z0-9*+&]", "", text)
    return text


def _phrase_pattern(phrase, any_case):
    """Regex for one tag phrase: its words apart by spaces or a dash."""
    words = [re.escape(word) for word in re.split(r"[\s-]+", phrase.strip()) if word]
    body = r"[\s-]*".join(words)
    return f"(?i:{body})" if any_case else body


def _alternation(phrases, any_case):
    """Regex matching any of ``phrases``, longest first, as whole words."""
    forms = set()
    for phrase in phrases:
        phrase = str(phrase).strip()
        if phrase:
            forms.add(phrase)
            if not any_case:
                forms.add(phrase.upper())
    ordered = sorted(forms, key=lambda form: (-len(form), form))
    return r"(?<![A-Za-z0-9])(?:" + "|".join(_phrase_pattern(form, any_case) for form in ordered) + r")(?![A-Za-z0-9])"


@lru_cache(maxsize=None)
def index_tag_rules(path=INDEX_TAGS_FILE):
    """Compiled patterns of ``index_tags.yaml``, read once.

    Parameters
    ----------
    path
        YAML file, see ``data/taxonomy/index_tags.yaml``.

    Returns
    -------
    A dict of compiled patterns: ``acronym_end`` and ``name_end`` match the
    tags at the end of an acronym or a name, before an optional year, with
    the tags in the group ``tags``; ``acronym_start`` matches index tags at
    the start of an acronym; ``publisher`` matches one publisher word.
    """
    with open(path, encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    indexing = _alternation(data.get("indexing") or [], False)
    publishers = _alternation(data.get("publishers") or [], False)
    qualifier = _alternation(data.get("qualifiers") or [], True)
    filler = _alternation(data.get("fillers") or [], True)

    def chain(tag):
        item = rf"(?:{qualifier}\s+)?{tag}(?:\s+{qualifier})?"
        joiner = r"(?:\s*(?:[/,&+;|]|-{1,2}|\band\b)\s*|\s+)"
        return rf"{item}(?:{joiner}{item})*(?:{joiner}{filler})?"

    any_tag = chain(f"(?:{indexing}|{publishers})")
    # Brackets need an index name: "RADAR (IET)" names the organiser.
    bracketed = rf"\s*[(\[](?=[^)\]]*?{indexing})\s*{any_tag}\s*[)\]]"
    year = r"(?P<year>\s*(?:(?:19|20)\d\d|['’]\d\d))?\s*$"
    acronym_sep = r"(?:\s*(?:-{1,2}|[–—_/:|,])\s*|\s+)"
    name_sep = r"\s*(?:-{1,2}|[–—/:|,])\s*"
    return {
        "acronym_end": re.compile(rf"(?P<tags>(?:{acronym_sep}{any_tag}|{bracketed})+){year}"),
        "name_end": re.compile(rf"(?P<tags>(?:{name_sep}{any_tag}|{bracketed})+){year}"),
        "acronym_start": re.compile(rf"^\s*(?P<tags>{chain(indexing)})\s*(?:-{{1,2}}|[–—:|])\s*(?=[A-Za-z0-9])"),
        "name_start": re.compile(rf"^\s*(?P<tags>{any_tag})\s*--\s*(?=[A-Za-z0-9])"),
        "publisher": re.compile(publishers),
    }


def strip_index_tags(text, kind="name", keep=None):
    """Text without the indexing or publisher tags an organiser appended.

    ``"ICTC--SCI"`` gives ``"ICTC"``, ``"MERE--EI 2027"`` gives
    ``"MERE 2027"``, ``"Ei/Scopus-CDIVP"`` gives ``"CDIVP"`` and
    ``"... Conference (ICTC 2027)--SCI"`` gives ``"... Conference (ICTC
    2027)"``. The tags are listed in ``data/taxonomy/index_tags.yaml``.

    Parameters
    ----------
    text
        Acronym or full name as written by the source.
    kind
        ``"acronym"`` or ``"name"``. In a name a tag needs punctuation or
        brackets before it, and at its start a double dash after it.
    keep
        The event's own acronym: a tag equal to it is no tag (``"Electronic
        Imaging (EI)"``).

    Returns
    -------
    The text without the tags, or the input when nothing would be left but
    publisher words and fewer than two letters or digits.
    """
    if not text or not isinstance(text, str):
        return text
    rules = index_tag_rules()
    keep_norm = re.sub(r"[^A-Z0-9]", "", YEAR_RE.sub(" ", strip_accents(keep or "").upper()))

    def enough(rest):
        rest = rules["publisher"].sub(" ", rest)
        return len(re.findall(r"[A-Za-z0-9]", rest)) >= 2

    result = text
    end = rules["acronym_end" if kind == "acronym" else "name_end"]
    match = end.search(result)
    if match and match.start() > 0:
        tags = re.sub(r"[^A-Z0-9]", "", strip_accents(match.group("tags")).upper())
        rest = result[:match.start()]
        if enough(rest) and not (keep_norm and tags == keep_norm):
            year = (match.group("year") or "").strip()
            result = (rest.rstrip() + (" " + year if year else "")).strip()
    match = rules["acronym_start" if kind == "acronym" else "name_start"].match(result)
    if match and enough(result[match.end():]):
        result = result[match.end():].strip()
    return result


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


YEAR_IN_URL_RE = re.compile(r"(?<!\d)(?:19[89]\d|20\d\d)(?!\d)(?!/\d{1,2}(?:/|$))")


def url_years(url, acronym=None, near=None):
    """Years an address names, as in ``pimrc2026.ieee-pimrc.org``.

    Four-digit years from 1980 to 2099 in the host and path count, except the
    date of a blog post (``/2026/06/25/``), which says when a call was posted.
    A two-digit year counts only right after the acronym (``icassp26``,
    ``pimrc-26``), so ``web3`` or a page number is not read as one. The query
    and fragment are left out, as they often hold dates of a calendar or a
    session.

    Many series number their editions in the address (``micro58``,
    ``sub32``, ``LCN50``). With ``near`` given, a number counts as a year only
    within three years of it (two for two digits), so an edition number or an
    event id is not taken for a year.

    Parameters
    ----------
    url
        Address, or ``None``.
    acronym
        Acronym of the event, used for two-digit years.
    near
        Edition year, or ``None`` to count every year found.

    Returns
    -------
    A set of years, empty when the address names none.
    """
    if not url:
        return set()
    parsed = urlparse(url if "://" in url else f"//{url}")
    text = f"{parsed.netloc}{parsed.path}".lower()
    found = {(int(item), 3) for item in YEAR_IN_URL_RE.findall(text)}
    letters = re.sub(r"[^a-z]", "", fold(normalize_acronym(acronym) if acronym else "") or "")
    if len(letters) >= 2:
        for match in re.finditer(rf"(?<![a-z]){re.escape(letters)}[-_]?(\d\d)(?!\d)", text):
            found.add((2000 + int(match.group(1)), 2))
    if near is None:
        return {year for year, _ in found}
    return {year for year, window in found if abs(year - int(near)) <= window}


def names_other_year(url, year, acronym=None):
    """Whether an address names a year and none of them is the edition year.

    Parameters
    ----------
    url
        Address, or ``None``.
    year
        Edition year, or ``None`` (then nothing is another year).
    acronym
        Acronym of the event, see :func:`url_years`.

    Returns
    -------
    True for ``pimrc2026.ieee-pimrc.org`` given 2027, False for
    ``microarch.org/micro58`` given 2025.
    """
    if not year:
        return False
    years = url_years(url, acronym, near=year)
    return bool(years) and int(year) not in years


# A news line that a date heads ("Aug. 19, 2026 : Call for Papers and
# Submission have been updated") tells when a page changed, never a deadline.
# "Details are modified : Call for Contributions" is one too. "has been
# extended" is no news line: it is the deadline moving.
NEWS_RE = re.compile(r"\b(?:has|have)\s+been\s+(?:up\w*dated|modified|changed|posted|announced|added|uploaded|released"
                     r"|published|revised|joined|launched)\b|\bhas\s+joined\b"
                     r"|\b(?:is|are|was|were)\s+(?:now\s+)?(?:up\w*dated|modified|changed|revised|posted|uploaded|added)\b",
                     re.I)


def is_news_line(label):
    """Whether a dated label is a news line, not a deadline."""
    return bool(NEWS_RE.search(label or ""))

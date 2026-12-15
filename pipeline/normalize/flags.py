"""Flags that mark suspicious editions without deleting them (section 4.6)."""

import re

from .dates import to_date
from .text import fold, host_of

# A milestone dated this many years or more after both the edition year and
# the year the source was read is a placeholder such as 2037-12-31 or
# 2099-01-01, not a real date. Real deadlines, camera-ready and registration
# dates fall at most a year after either. The cutoff is relative to the data,
# so it moves on by itself each year, and judging it against the fetch date
# as well catches an edition whose own year is far off too (a test listing
# for 2030 with a 2037 deadline).
PLACEHOLDER_LEAD_YEARS = 4
JOURNAL_RE = re.compile(r"\b(journal|transactions)\b", re.I)
TEST_RE = re.compile(
    r"\b(test|testing conference|mock-?up|mock|dummy|sample conference|demo conference|do not use|"
    r"lorem ipsum)\b",
    re.I,
)
DEADLINE_TYPES = ("abstract", "submission")


def edition_base_year(edition):
    """Year a milestone of the edition is judged against.

    Parameters
    ----------
    edition
        Edition dict with ``year`` and ``end``.

    Returns
    -------
    The edition year, else the year of ``end``, else ``None``.
    """
    if isinstance(edition.get("year"), int):
        return edition["year"]
    end = to_date(edition.get("end")) if edition.get("end") else None
    return end.year if end else None


def is_placeholder(at, base_year, observed_at=None):
    """Whether a milestone date is a far-future placeholder.

    Parameters
    ----------
    at
        ISO date or date-time of the milestone.
    base_year
        Edition year (see :func:`edition_base_year`), or ``None``.
    observed_at
        ISO time the source was fetched, or ``None``.

    Returns
    -------
    True when the date is :data:`PLACEHOLDER_LEAD_YEARS` or more years after
    both the edition year and the fetch year. With neither known, False.
    """
    day = to_date(at) if at else None
    if day is None:
        return False
    seen = to_date(observed_at) if observed_at else None
    years = [year for year in (base_year, seen.year if seen else None) if year]
    return bool(years) and day.year >= max(years) + PLACEHOLDER_LEAD_YEARS


def blocked_host(homepage, blocked_domains):
    """Whether a homepage is on a domain from the reviewers' block list.

    Parameters
    ----------
    homepage
        Homepage URL.
    blocked_domains
        Domains from ``blocked_domains.yaml``. A domain also blocks its
        subdomains.

    Returns
    -------
    True when the host is blocked.
    """
    host = host_of(homepage)
    if not host:
        return False
    return any(host == domain or host.endswith("." + domain) for domain in blocked_domains)


def compute_flags(edition, milestones, blocked_domains, extra_test_patterns=()):
    """Flags for one edition.

    Parameters
    ----------
    edition
        Edition dict with ``name``, ``acronym``, ``year``, ``end``, ``homepage`` and
        ``event_dates_dropped`` (true when every event date the sources gave
        was implausible, see ``event_dates.py``).
    milestones
        All milestones of the edition, with ISO ``at`` values. Placeholder
        dates are dropped before this (see :func:`is_placeholder`), so they
        do not flag the edition.
    blocked_domains
        Domains from ``blocked_domains.yaml``.
    extra_test_patterns
        More regular expressions that mark test listings, from
        ``flag_rules.yaml``, for cases a source is known to publish.

    Returns
    -------
    A sorted list among ``journal``, ``test_or_mockup``,
    ``deadline_after_event``,
    ``event_dates_dropped`` and ``untrusted_domain``.
    """
    flags = set()
    text = " ".join(part for part in (edition.get("name"), edition.get("acronym")) if part)
    if JOURNAL_RE.search(text):
        flags.add("journal")
    if TEST_RE.search(fold(text)) or any(re.search(pattern, fold(text), re.I) for pattern in extra_test_patterns):
        flags.add("test_or_mockup")
    end = to_date(edition.get("end")) if edition.get("end") else None
    for milestone in milestones:
        day = to_date(milestone.get("at"))
        if day is None:
            continue
        if end and milestone["type"] in DEADLINE_TYPES and day > end:
            flags.add("deadline_after_event")
    if edition.get("event_dates_dropped"):
        flags.add("event_dates_dropped")
    if blocked_host(edition.get("homepage"), blocked_domains):
        flags.add("untrusted_domain")
    return sorted(flags)

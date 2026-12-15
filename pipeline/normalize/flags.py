"""Flags that mark suspicious editions without deleting them (section 4.6)."""

import re

from .dates import to_date
from .text import fold, host_of

PLACEHOLDER_YEAR = 2035
JOURNAL_RE = re.compile(r"\b(journal|transactions)\b", re.I)
TEST_RE = re.compile(
    r"\b(test|testing conference|mock-?up|mock|dummy|sample conference|demo conference|do not use|"
    r"lorem ipsum)\b",
    re.I,
)
DEADLINE_TYPES = ("abstract", "submission")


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
        Edition dict with ``name``, ``acronym``, ``end``, ``homepage`` and
        ``event_dates_dropped`` (true when every event date the sources gave
        was implausible, see ``event_dates.py``).
    milestones
        All milestones of the edition, with ISO ``at`` values.
    blocked_domains
        Domains from ``blocked_domains.yaml``.
    extra_test_patterns
        More regular expressions that mark test listings, from
        ``flag_rules.yaml``, for cases a source is known to publish.

    Returns
    -------
    A sorted list among ``journal``, ``test_or_mockup``,
    ``placeholder_deadline``, ``deadline_after_event``,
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
        if day.year >= PLACEHOLDER_YEAR:
            flags.add("placeholder_deadline")
        if end and milestone["type"] in DEADLINE_TYPES and day > end:
            flags.add("deadline_after_event")
    if edition.get("event_dates_dropped"):
        flags.add("event_dates_dropped")
    if blocked_host(edition.get("homepage"), blocked_domains):
        flags.add("untrusted_domain")
    return sorted(flags)

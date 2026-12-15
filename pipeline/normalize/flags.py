"""Flags that mark suspicious editions without deleting them (section 4.6)."""

import re

from .dates import to_date
from .text import fold, host_of

# A milestone this many years or more after the edition year is a placeholder
# such as 2037-12-31 or 2099-01-01, not a real date. Relative to the edition,
# so the cutoff moves on by itself each year.
PLACEHOLDER_LEAD_YEARS = 8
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
        Edition dict with ``name``, ``acronym``, ``year``, ``end``, ``homepage`` and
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
    base_year = edition.get("year") if isinstance(edition.get("year"), int) else (end.year if end else None)
    for milestone in milestones:
        day = to_date(milestone.get("at"))
        if day is None:
            continue
        if base_year and day.year >= base_year + PLACEHOLDER_LEAD_YEARS:
            flags.add("placeholder_deadline")
        if end and milestone["type"] in DEADLINE_TYPES and day > end:
            flags.add("deadline_after_event")
    if edition.get("event_dates_dropped"):
        flags.add("event_dates_dropped")
    if blocked_host(edition.get("homepage"), blocked_domains):
        flags.add("untrusted_domain")
    return sorted(flags)

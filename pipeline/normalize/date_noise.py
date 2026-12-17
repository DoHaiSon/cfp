"""Tell dropped event-date readings that a person could act on from source noise.

:func:`event_dates.choose` drops every reading that cannot be the event of
the edition year. Two kinds of dropped reading are known noise of the source,
not a mistake anyone can look up:

* ``too_long``: a span over a month is a call-for-papers or submission window
  (WikiCFP lists "May 21, 2026 - Sep 15, 2026" for a journal special issue)
  or a typo in the listing ("Mar 9, 2023 - Sep 12, 2023").
* ``wrong_year`` on a lone date: OpenReview's venue "start date" is often the
  day the submission site opened or a placeholder such as Jan 1, months away
  from the event (WACV 2027 workshops dated December 2026).

An edition whose dropped readings are all noise gets no dates and no review
item; the normalizer counts it. Other drops (an end before the start, a full
range in another year) stay in the review queue.
"""

NOISE_REASONS = {"too_long"}


def is_noise(reading):
    """Whether a dropped reading is known source noise.

    Parameters
    ----------
    reading
        One entry of ``provenance["rejected"]`` from :func:`event_dates.choose`.

    Returns
    -------
    ``True`` for spans over a month and for lone dates in another year.
    """
    reason = reading.get("reason")
    return reason in NOISE_REASONS or (reason == "wrong_year" and bool(reading.get("lone")))


def only_noise(rejected):
    """Whether every dropped reading of an edition is source noise.

    Parameters
    ----------
    rejected
        ``provenance["rejected"]`` of the edition.

    Returns
    -------
    ``True`` when the list is not empty and every reading is noise.
    """
    return bool(rejected) and all(is_noise(reading) for reading in rejected)

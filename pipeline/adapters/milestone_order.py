"""Check that the deadlines of one track come in a possible order.

Sources make two kinds of date mistakes that the parsers cannot see on one
line: a date typed with the wrong year (``Notification Due: Jan 15, 2026``
for a conference in March 2027) and a date read from the wrong row (a
camera-ready date that is really the paper deadline). Both give a track
whose milestones are in an impossible order: notification before
submission, camera-ready before notification, abstract after submission or
a deadline after the event.

:func:`repair` keeps the dates that fit together. When the source is edited
by hand (WikiCFP) a date one year off is moved to the year that fits, as
long as the result is still a plausible deadline. Dates that do not fit are
taken out of the track and returned, so the adapter can keep them in
``extra`` for the reviewers.
"""

from datetime import date, timedelta

ORDER = ("abstract", "submission", "notification", "camera_ready")
# Longest time from a deadline to the event for a moved date.
MAX_LEAD = timedelta(days=400)
# Longest time from an abstract to the paper deadline for a moved abstract.
MAX_ABSTRACT_LEAD = timedelta(days=90)
# A camera-ready date may follow the event (post-proceedings), up to this.
CAMERA_AFTER_END = timedelta(days=90)


def shift_year(day, years):
    """The same day ``years`` years later (Feb 29 becomes Feb 28)."""
    try:
        return day.replace(year=day.year + years)
    except ValueError:
        return day.replace(year=day.year + years, day=28)


def fits(kind, day, dates, start=None, end=None):
    """Whether one milestone fits the others of its track and the event.

    Parameters
    ----------
    kind
        Milestone type, one of :data:`ORDER`.
    day
        Its date.
    dates
        Dict from type to date of the other milestones of the track.
    start, end
        Event dates, or ``None``.

    Returns
    -------
    True when no order rule is broken.
    """
    rank = ORDER.index(kind)
    for other, other_day in dates.items():
        if other == kind or other_day is None:
            continue
        other_rank = ORDER.index(other)
        if other_rank < rank and other_day > day:
            # An abstract and its paper can close the same day; a
            # notification or camera-ready cannot come before the paper.
            return False
        if other_rank > rank and other_day < day:
            return False
    last = end or start
    if kind == "camera_ready":
        if last and day > last + CAMERA_AFTER_END:
            return False
    elif start and day > start:
        return False
    return True


def in_order(dates, start=None, end=None):
    """Whether every milestone of ``dates`` fits the others."""
    return all(fits(kind, day, dates, start, end) for kind, day in dates.items())


def plausible(kind, day, dates, start):
    """Whether a moved date is still a believable deadline.

    A moved date must not be more than :data:`MAX_LEAD` before the event,
    and a moved abstract not more than :data:`MAX_ABSTRACT_LEAD` before the
    paper deadline.
    """
    if start and start - day > MAX_LEAD:
        return False
    if kind == "abstract" and dates.get("submission") and dates["submission"] - day > MAX_ABSTRACT_LEAD:
        return False
    return True


def repair(dates, start=None, end=None, move_years=False):
    """Put the milestones of one track in a possible order.

    Parameters
    ----------
    dates
        Dict from type (:data:`ORDER`) to date. Other types are not checked.
    start, end
        Event dates, or ``None``.
    move_years
        Try moving dates by one year before dropping them. For sources
        edited by hand, where a wrong year is the usual mistake.

    Returns
    -------
    A tuple ``(kept, moved, dropped)``: ``kept`` the dict of dates that fit,
    ``moved`` a dict from type to ``(old, new)`` for dates moved by a year,
    ``dropped`` a dict from type to the date taken out.
    """
    kept = {kind: day for kind, day in dates.items() if kind in ORDER and isinstance(day, date)}
    moved, dropped = {}, {}
    if in_order(kept, start, end):
        return kept, moved, dropped
    if move_years:
        # The whole track typed with the wrong year (deadlines of 2027 for
        # an event in February 2027).
        for years in (-1, 1):
            shifted = {kind: shift_year(day, years) for kind, day in kept.items()}
            if in_order(shifted, start, end) and all(plausible(kind, day, shifted, start)
                                                      for kind, day in shifted.items()):
                return shifted, {kind: (kept[kind], shifted[kind]) for kind in kept}, dropped
    # The paper deadline anchors the track; each other date is checked
    # against the dates already kept, in the order of the track.
    checked = {}
    for kind in ("submission", "abstract", "notification", "camera_ready"):
        if kind not in kept:
            continue
        day = kept[kind]
        if not fits(kind, day, checked, start, end):
            day = None
            if move_years:
                for years in (1, -1):
                    candidate = shift_year(kept[kind], years)
                    if fits(kind, candidate, checked, start, end) and plausible(kind, candidate, checked, start):
                        day = candidate
                        moved[kind] = (kept[kind], candidate)
                        break
            if day is None:
                dropped[kind] = kept[kind]
                continue
        checked[kind] = day
    return checked, moved, dropped

"""Keep the merged deadlines of one track in a possible order.

Each milestone type of a track is picked on its own from all the sources
(see :func:`pipeline.normalize.history.timeline`). When one source moves a
deadline (an extension on the official page) and another source still shows
the older dates of the other milestones, the merged track can come out in an
impossible order: a notification before the paper deadline, a camera-ready
before the notification, an abstract after the paper.

:func:`settle` repairs such a track toward the most trusted reading. The
picked milestones are ranked: a date that fits the event dates first, then
an extended paper deadline (newer news than any date of another source),
then by :func:`pipeline.normalize.history.confidence`. Going down that rank,
each milestone is kept when it fits the ones kept before it. One that does
not fit takes the value of a kept milestone's own source when that source
gave one that fits; otherwise it is dropped, because an older reading of
another source is stale next to the newer dates. Equal days are in order.

A track already in order is never touched.
"""

from datetime import date, datetime

from pipeline.adapters.milestone_order import ORDER, fits

from .dates import to_utc
from .history import confidence


def day_of(iso_text):
    """Date of an ISO date or date-time in its own time zone, or ``None``."""
    if not iso_text:
        return None
    try:
        return datetime.fromisoformat(str(iso_text).replace("Z", "+00:00")).date()
    except ValueError:
        try:
            return date.fromisoformat(str(iso_text)[:10])
        except ValueError:
            return None


def reader(item):
    """The reading an observation comes from: its source and whether from a listing page."""
    return item["source"], bool(item.get("listing_only"))


def settle(picks, start=None, end=None):
    """Put the picked milestones of one track in a possible order.

    Parameters
    ----------
    picks
        Dict from milestone type to a dict with ``current`` (the chosen
        observation), ``items`` (every observation of that type, oldest
        first) and ``extended`` (whether the chosen date is an extension).
        Types outside :data:`ORDER` and undated picks are left alone.
    start, end
        Event dates (``date``), or ``None``.

    Returns
    -------
    A dict from type to ``{"action": "replaced" | "dropped", "old": obs,
    "new": obs or None}`` for each pick that changes. Empty when the track
    is in order.
    """
    dated = {kind: pick for kind, pick in picks.items()
             if kind in ORDER and pick["current"] and day_of(pick["current"].get("at"))}
    days = {kind: day_of(pick["current"]["at"]) for kind, pick in dated.items()}
    if all(fits(kind, day, days) for kind, day in days.items()):
        return {}

    def rank(kind):
        pick = dated[kind]
        return (fits(kind, days[kind], {}, start, end), kind == "submission" and bool(pick.get("extended")),
                confidence(pick["current"]))

    ranked = sorted(dated, key=rank, reverse=True)
    kept, kept_readers, changes = {}, [], {}
    for kind in ranked:
        current = dated[kind]["current"]
        if fits(kind, days[kind], kept):
            kept[kind] = days[kind]
            kept_readers.append(reader(current))
            continue
        replacement = None
        for wanted in dict.fromkeys(kept_readers):
            own = [item for item in dated[kind]["items"]
                   if reader(item) == wanted and day_of(item.get("at")) and item["at"] != current["at"]]
            if own and fits(kind, day_of(own[-1]["at"]), kept):
                replacement = own[-1]
                break
        if replacement is None:
            changes[kind] = {"action": "dropped", "old": current, "new": None}
            continue
        changes[kind] = {"action": "replaced", "old": current, "new": replacement}
        kept[kind] = day_of(replacement["at"])
        kept_readers.append(reader(replacement))
    return changes


def is_extension(changes, at):
    """Whether a milestone's history shows its date ``at`` as an extension."""
    moment = to_utc(at)
    return bool(moment) and any(change.get("kind") == "extended" and to_utc(change.get("new")) == moment
                                for change in changes)


def dropped_entry(track, kind, change, items):
    """Provenance entry of one changed pick.

    Parameters
    ----------
    track, kind
        Track and milestone type.
    change
        One value of :func:`settle`'s result.
    items
        Every observation of that milestone.

    Returns
    -------
    A dict with ``at``, ``reason`` (``order``), ``refs`` and ``sources`` of
    the observations that gave the left-out date, ``track``, ``type`` and,
    for a replaced date, ``replaced_by``.
    """
    moment = to_utc(change["old"]["at"])
    giving = [item for item in items if to_utc(item.get("at")) == moment] or [change["old"]]
    entry = {"at": change["old"]["at"], "reason": "order",
             "refs": sorted({item["ref"] for item in giving}), "sources": sorted({item["source"] for item in giving}),
             "track": track, "type": kind}
    if change["new"] is not None:
        entry["replaced_by"] = change["new"]["at"]
    return entry

"""Build the change history of each milestone and count deadline extensions.

Each raw snapshot is an observation of a milestone at the time it was
fetched. Walking the observations in time order gives every change of value.
A change counts as an extension only when the same source moved the same
deadline later. A change that comes from a different source is recorded as a
source change, because two sites disagreeing is not an extension.

History from earlier runs is kept in ``data/state/history.json`` so old raw
files can be removed without losing it.
"""

import json
from pathlib import Path

from .dates import to_utc

EXTENDABLE = ("abstract", "submission", "rebuttal", "camera_ready", "registration")


def observations(cluster):
    """Milestone observations of one edition, grouped by track and type.

    Parameters
    ----------
    cluster
        Candidate records of the edition.

    Returns
    -------
    A dict from ``(track, type)`` to a list of observation dicts with
    ``observed_at``, ``at``, ``source``, ``ref``, ``official``, ``status``,
    ``time_assumed``, ``zone_assumed``, ``url``, ``previous`` and
    ``alternatives`` (other dates the same record gave for the milestone).
    """
    grouped = {}
    for candidate in cluster:
        for milestone in candidate["milestones"]:
            key = (milestone["track"], milestone["type"])
            grouped.setdefault(key, []).append({
                "observed_at": candidate["fetched_at"],
                "at": milestone["at"],
                "source": candidate["source"],
                "ref": candidate["ref"],
                "official": candidate["official"],
                "status": milestone["status"],
                "time_assumed": milestone["time_assumed"],
                "zone_assumed": milestone["zone_assumed"],
                "url": candidate.get("source_url"),
                "previous": milestone.get("previous") or [],
                "raw_type": milestone.get("raw_type"),
                "alternatives": milestone.get("alternatives") or [],
            })
    for items in grouped.values():
        items.sort(key=lambda item: (item["observed_at"], not item["official"], item["ref"]))
    return grouped


def _later(new, old):
    """Whether one deadline is later than another.

    Parameters
    ----------
    new
        ISO string.
    old
        ISO string.

    Returns
    -------
    True when both parse and ``new`` is after ``old``.
    """
    new_time, old_time = to_utc(new), to_utc(old)
    return bool(new_time and old_time and new_time > old_time)


def timeline(items, milestone_type):
    """Current value and change history of one milestone.

    Parameters
    ----------
    items
        Observations from :func:`observations`, sorted by time.
    milestone_type
        Milestone type, which decides whether moving later is an extension.

    Returns
    -------
    A dict with ``current`` (the chosen observation), ``history`` (list of
    change dicts with ``old``, ``new``, ``detected_at``, ``source`` and
    ``kind``) and ``extended_count``.
    """
    history = []
    latest_by_source = {}
    chosen = None
    for item in items:
        for old in item["previous"]:
            if old != item["at"] and not any(entry["old"] == old and entry["new"] == item["at"] for entry in history):
                history.append({"old": old, "new": item["at"], "detected_at": item["observed_at"],
                                "source": item["source"], "kind": _kind(old, item["at"], milestone_type, True),
                                "reported_by_source": True})
        latest_by_source[item["source"]] = item
        # A record that gave several dates for the milestone (see
        # extract.one_per_type) yields to one that gave a single date.
        best = max(latest_by_source.values(),
                   key=lambda entry: (entry["official"], not entry.get("alternatives"), entry["observed_at"]))
        if chosen is not None and best["at"] != chosen["at"] and best["at"] and chosen["at"]:
            same_source = best["source"] == chosen["source"]
            history.append({"old": chosen["at"], "new": best["at"], "detected_at": best["observed_at"],
                            "source": best["source"], "kind": _kind(chosen["at"], best["at"], milestone_type, same_source)})
        chosen = best
    extended = sum(1 for entry in history if entry["kind"] == "extended")
    return {"current": chosen, "history": history, "extended_count": extended}


def live_dates(cluster):
    """Dates each source currently lists for one edition.

    Parameters
    ----------
    cluster
        Candidate records of the edition.

    Returns
    -------
    A dict from source name to ``{"dates": {type: set}, "previous": set}``:
    the dates of the source's milestones by type (any track, side dates
    included), and the dates the source shows as replaced.
    """
    live = {}
    for candidate in cluster:
        entry = live.setdefault(candidate["source"], {"dates": {}, "previous": set()})
        for milestone in candidate["milestones"]:
            dates = entry["dates"].setdefault(milestone["type"], set())
            dates.update(at for at in [milestone["at"], *(milestone.get("alternatives") or [])] if at)
            entry["previous"].update(milestone.get("previous") or [])
    return live


def read_together(change, live, milestone_type):
    """Whether a stored change is two dates a source lists side by side.

    Earlier runs read several dates of one milestone as successive values
    (side dates of one record, or rounds and tracks a source has since split)
    and stored the steps as changes. A source that really moved a date no
    longer lists the old one as a live date, so when the same source's
    current records list both dates for that type of milestone, and not the
    old one as replaced, the change never happened.

    Parameters
    ----------
    change
        Change dict from the state file.
    live
        Result of :func:`live_dates` for the edition.
    milestone_type
        Type of the milestone the change is stored under. Dates of that type
        and of ``other`` (where side dates such as supplementary material
        now go) count.

    Returns
    -------
    True for such a same-source change.
    """
    if change.get("kind") in ("source_change", "reported") or change.get("reported_by_source"):
        return False
    entry = live.get(change.get("source"))
    if not entry or change.get("old") in entry["previous"]:
        return False
    dates = entry["dates"].get(milestone_type, set()) | entry["dates"].get("other", set())
    return change.get("old") in dates and change.get("new") in dates


def _kind(old, new, milestone_type, same_source):
    """Classify one change.

    Parameters
    ----------
    old
        Previous ISO value.
    new
        New ISO value.
    milestone_type
        Milestone type.
    same_source
        Whether one source reported both values.

    Returns
    -------
    ``extended``, ``moved_earlier``, ``changed`` or ``source_change``.
    """
    if not same_source:
        return "source_change"
    if _later(new, old):
        return "extended" if milestone_type in EXTENDABLE else "changed"
    if _later(old, new):
        return "moved_earlier"
    return "changed"


def load_state(path):
    """Read stored history.

    Parameters
    ----------
    path
        Path to ``data/state/history.json``.

    Returns
    -------
    A dict from edition id to a dict from ``track/type`` to a list of
    change dicts. Empty when the file is missing.
    """
    path = Path(path)
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def merge_state(stored, computed):
    """Add stored changes that the current raw files no longer show.

    Parameters
    ----------
    stored
        List of change dicts from the state file.
    computed
        List of change dicts from this run.

    Returns
    -------
    The combined list sorted by detection time, without repeats.
    """
    seen = {(entry["old"], entry["new"]) for entry in computed}
    combined = list(computed)
    for entry in stored or []:
        if (entry["old"], entry["new"]) not in seen:
            combined.append(entry)
            seen.add((entry["old"], entry["new"]))
    combined.sort(key=lambda entry: entry["detected_at"])
    return combined

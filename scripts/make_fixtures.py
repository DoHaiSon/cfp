"""Generate the sample data in ``web/fixtures`` (about 50 editions).

The editions are made up but cover every case of plan section 3.5: missing
and ``null`` fields, every milestone type and status, extensions, several
tracks, workshops with and without a known parent, online events, unknown
and ambiguous values, flags, long and non-ASCII names. The output follows
the JSON Schemas in ``schemas/`` and is rebuilt with::

    python scripts/make_fixtures.py
"""

import json
import random
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "web" / "fixtures"
GENERATED_AT = "2026-12-15T03:00:00Z"
TOPICS = ["artificial-intelligence", "machine-learning", "computer-vision", "natural-language-processing",
          "signal-processing", "communications", "wireless", "networking", "security", "control",
          "robotics", "databases", "software-engineering", "speech", "theory"]
COUNTRIES = [("US", "San Diego"), ("CA", "Toronto"), ("VN", "Hà Nội"), ("AU", "Perth"), ("FR", "Paris"),
             ("DE", "Berlin"), ("JP", "Kyoto"), ("SG", "Singapore"), ("IN", "Bengaluru"), ("BR", "São Paulo"),
             ("GB", "London"), ("KR", "Seoul"), ("ES", "Barcelona"), ("IT", "Rome"), ("CN", "Shanghai")]
RANKS = ["A*", "A", "B", "C", "Unranked"]
PUBLISHERS = ["IEEE", "ACM", "Springer", "IFIP", None]
BASE_NAMES = [
    ("ICASSP", "IEEE International Conference on Acoustics, Speech and Signal Processing"),
    ("CVPR", "IEEE/CVF Conference on Computer Vision and Pattern Recognition"),
    ("NeurIPS", "Conference on Neural Information Processing Systems"),
    ("ICML", "International Conference on Machine Learning"),
    ("ACL", "Annual Meeting of the Association for Computational Linguistics"),
    ("SIGCOMM", "ACM SIGCOMM Conference"),
    ("INFOCOM", "IEEE International Conference on Computer Communications"),
    ("GLOBECOM", "IEEE Global Communications Conference"),
    ("ICC", "IEEE International Conference on Communications"),
    ("WCNC", "IEEE Wireless Communications and Networking Conference"),
    ("CCS", "ACM Conference on Computer and Communications Security"),
    ("USENIXSEC", "USENIX Security Symposium"),
    ("ICRA", "IEEE International Conference on Robotics and Automation"),
    ("IROS", "IEEE/RSJ International Conference on Intelligent Robots and Systems"),
    ("CDC", "IEEE Conference on Decision and Control"),
    ("VLDB", "International Conference on Very Large Data Bases"),
    ("ICSE", "International Conference on Software Engineering"),
    ("STOC", "ACM Symposium on Theory of Computing"),
    ("INTERSPEECH", "Annual Conference of the International Speech Communication Association"),
    ("EUSIPCO", "European Signal Processing Conference"),
    ("ATC", "International Conference on Advanced Technologies for Communications"),
    ("SoICT", "International Symposium on Information and Communication Technology"),
    ("RIVF", "International Conference on Computing and Communication Technologies"),
    ("KSE", "International Conference on Knowledge and Systems Engineering"),
    ("APSIPA", "Asia-Pacific Signal and Information Processing Association Annual Summit and Conference"),
    ("SPAWC", "IEEE International Workshop on Signal Processing Advances in Wireless Communications"),
    ("VTC", "IEEE Vehicular Technology Conference"),
    ("ICIP", "IEEE International Conference on Image Processing"),
    ("AAAI", "AAAI Conference on Artificial Intelligence"),
    ("IJCAI", "International Joint Conference on Artificial Intelligence"),
    ("ECCV", "European Conference on Computer Vision"),
    ("EMNLP", "Conference on Empirical Methods in Natural Language Processing"),
    ("MobiCom", "ACM International Conference on Mobile Computing and Networking"),
    ("NDSS", "Network and Distributed System Security Symposium"),
    ("ISIT", "IEEE International Symposium on Information Theory"),
    ("ACC", "American Control Conference"),
]
LABELS = {"artificial-intelligence": ("Artificial intelligence", "Trí tuệ nhân tạo"),
          "machine-learning": ("Machine learning", "Học máy"), "computer-vision": ("Computer vision", "Thị giác máy tính"),
          "natural-language-processing": ("Natural language processing", "Xử lý ngôn ngữ tự nhiên"),
          "signal-processing": ("Signal processing", "Xử lý tín hiệu"), "communications": ("Communications", "Truyền thông"),
          "wireless": ("Wireless", "Vô tuyến"), "networking": ("Networking", "Mạng máy tính"),
          "security": ("Security and privacy", "Bảo mật và quyền riêng tư"), "control": ("Control systems", "Điều khiển"),
          "robotics": ("Robotics", "Robot"), "databases": ("Databases", "Cơ sở dữ liệu"),
          "software-engineering": ("Software engineering", "Kỹ nghệ phần mềm"), "speech": ("Speech and audio", "Tiếng nói và âm thanh"),
          "theory": ("Theory of computing", "Lý thuyết tính toán")}
ORDER = ["abstract", "submission", "rebuttal", "notification", "camera_ready", "registration"]


def aoe(day, hour=23, minute=59, offset=-12):
    """ISO deadline on a day at a time in a fixed offset.

    Parameters
    ----------
    day
        Calendar date.
    hour, minute
        Local time.
    offset
        Offset from UTC in hours.

    Returns
    -------
    ISO 8601 string.
    """
    moment = datetime(day.year, day.month, day.day, hour, minute, tzinfo=timezone(timedelta(hours=offset)))
    return moment.isoformat()


def slug(text):
    """Lower-case id made of letters, digits and dashes."""
    return "".join(ch if ch.isalnum() else "-" for ch in text.lower()).strip("-")


def make():
    """Build the fixture data.

    Returns
    -------
    A tuple ``(index, details, rankings, topics)``.
    """
    rng = random.Random(20261215)
    editions = []
    details = {}
    series_ranks = {}
    start_base = date(2026, 12, 1)
    for number, (acronym, name) in enumerate(BASE_NAMES):
        year = 2027
        start = start_base + timedelta(days=40 + number * 9)
        end = start + timedelta(days=rng.choice([0, 2, 3, 4]))
        submission = start - timedelta(days=rng.choice([60, 90, 120, 150]))
        country, city = COUNTRIES[number % len(COUNTRIES)]
        topics = sorted(rng.sample(TOPICS, rng.choice([1, 2, 3])))
        rank = RANKS[number % len(RANKS)]
        publisher = PUBLISHERS[number % len(PUBLISHERS)]
        series_id = slug(acronym)
        edition_id = f"{series_id}-{year}"
        extended = 0
        history = []
        submission_at = aoe(submission)
        if number % 4 == 0:
            extended = 1 + (number % 3)
            old = submission
            for step in range(extended):
                new = old + timedelta(days=7)
                history.append({"kind": "extended", "old": aoe(old), "new": aoe(new),
                                "detected_at": f"2026-1{1 + step % 2}-0{1 + step}T03:00:00Z", "source": "easychair"})
                old = new
            submission_at = aoe(old)
        status = ["confirmed", "confirmed", "tentative", "predicted"][number % 4] if number % 4 else "confirmed"
        main = [
            {"type": "abstract", "at": aoe(submission - timedelta(days=7)), "status": status},
            {"type": "submission", "at": submission_at, "status": status, "extended_count": extended, "history": history},
            {"type": "notification", "at": aoe(start - timedelta(days=40)), "status": status},
            {"type": "camera_ready", "at": aoe(start - timedelta(days=25)), "status": status},
            {"type": "registration", "at": aoe(start - timedelta(days=20)), "status": "tbd" if number % 5 == 0 else status},
        ]
        if number % 6 == 1:
            main.insert(2, {"type": "rebuttal", "at": aoe(start - timedelta(days=55), 17, 0, 0), "status": status})
        if number % 9 == 2:
            main.append({"type": "keynote_signup", "at": aoe(start - timedelta(days=10)), "status": status})
        if main[-1]["status"] == "tbd":
            main[-1]["at"] = None
        tracks = [{"id": "main", "milestones": main}]
        if number % 7 == 3:
            tracks.append({"id": "demo", "milestones": [
                {"type": "submission", "at": aoe(submission + timedelta(days=21)), "status": status},
                {"type": "notification", "at": aoe(start - timedelta(days=30)), "status": status}]})
        flags = []
        entry = {
            "id": edition_id, "series_id": series_id, "acronym": acronym, "year": year, "name": name,
            "kind": "conference", "parent_id": None,
            "country": {"value": country, "status": "resolved", "method": "city_table" if number % 2 else "text_country"},
            "city": city, "start": start.isoformat(), "end": end.isoformat(), "publisher": publisher,
            "topics": {"value": topics, "status": "resolved", "method": "keyword_rule"},
            "rank_latest": {"source": "ICORE2026", "rank": None if rank == "Unranked" else rank,
                            "match": "exact_acronym"} if rank != "Unranked" else {"source": "ICORE2026", "rank": "Unranked", "match": "exact_acronym"},
            "milestones": [], "homepage": f"https://{series_id}{year}.example.org/", "flags": flags,
        }
        editions.append((entry, tracks))
        series_ranks[series_id] = {"acronym": acronym, "name": name, "ranks": {
            "ICORE2026": {"rank": rank, "match": "exact_acronym"},
            "CORE2023": {"rank": RANKS[(number + 1) % len(RANKS)], "match": "exact_acronym"},
            "CORE2021": {"rank": None, "match": "none"}}}

    def special(entry, tracks, ranks=None):
        editions.append((entry, tracks))
        if not entry.get("series_id"):
            return
        series_ranks[entry["series_id"]] = {"acronym": entry["acronym"], "name": entry.get("name"),
                                            "ranks": ranks or {"ICORE2026": {"rank": None, "match": "none"}}}

    special({"id": "spawc-ws-ai-2027", "series_id": "spawc-ws-ai", "acronym": "AI4Wireless", "year": 2027,
             "name": "Workshop on AI for Wireless, co-located with SPAWC 2027", "kind": "workshop",
             "parent_id": "spawc-2027", "country": {"value": "VN", "status": "resolved", "method": "override"},
             "city": "Đà Nẵng", "start": "2027-06-20", "end": "2027-06-20", "publisher": "IEEE",
             "topics": {"value": ["wireless", "machine-learning"], "status": "resolved", "method": "source_topic"},
             "rank_latest": {"source": "ICORE2026", "rank": None, "match": "none"}, "homepage": None, "flags": []},
            [{"id": "main", "milestones": [{"type": "submission", "at": "2027-03-15T23:59:00-12:00", "status": "confirmed"}]}])
    special({"id": "orphan-ws-2027", "series_id": "orphan-ws", "acronym": "OWS", "year": 2027,
             "name": "Workshop với tên tiếng Việt: Xử lý tín hiệu & học sâu \"đặc biệt\" <test>", "kind": "workshop",
             "parent_id": None, "country": {"value": "ONLINE", "status": "resolved", "method": "keyword"},
             "city": None, "start": "2027-02-10", "end": "2027-02-11", "publisher": None,
             "topics": {"value": ["signal-processing"], "status": "resolved", "method": "keyword_rule"},
             "rank_latest": None, "homepage": "https://example.org/ows", "flags": []},
            [{"id": "main", "milestones": [{"type": "submission", "at": "2026-12-28T23:59:00+07:00", "status": "tentative"}]}])
    special({"id": "minimal-2027", "series_id": None, "acronym": "MIN", "year": 2027},
            [])
    special({"id": "nulls-2027", "series_id": "nulls", "acronym": "NUL", "year": 2027, "name": None, "kind": None,
             "parent_id": None, "country": None, "city": None, "start": None, "end": None, "publisher": None,
             "topics": None, "rank_latest": None, "homepage": None, "flags": None},
            [{"id": "main", "milestones": [{"type": "submission", "at": None, "status": "tbd"}]}])
    special({"id": "vienna-2027", "series_id": "vienna", "acronym": "VIE", "year": 2027,
             "name": "Conference held in Vienna", "kind": "conference", "parent_id": None,
             "country": {"value": None, "status": "ambiguous", "method": "city_table"}, "city": "Vienna",
             "start": "2027-04-05", "end": "2027-04-07", "publisher": "Springer",
             "topics": {"value": [], "status": "unknown", "method": "none"},
             "rank_latest": {"source": "ICORE2026", "rank": None, "match": "ambiguous"}, "homepage": None, "flags": []},
            [{"id": "main", "milestones": [{"type": "submission", "at": "2027-01-05T23:59:00-12:00", "status": "tentative"}]}],
            {"ICORE2026": {"rank": None, "match": "ambiguous"}})
    special({"id": "unknown-place-2027", "series_id": "unknown-place", "acronym": "UNK", "year": 2027,
             "name": "Symposium with unknown location", "kind": "conference", "parent_id": None,
             "country": {"value": None, "status": "unknown", "method": "none"}, "city": None,
             "start": "2027-03-01", "end": "2027-03-02", "publisher": None,
             "topics": {"value": ["theory"], "status": "resolved", "method": "inherited"},
             "rank_latest": {"source": "ICORE2026", "rank": None, "match": "none"}, "homepage": None, "flags": []},
            [{"id": "main", "milestones": [{"type": "submission", "at": "2026-12-20T23:59:00-12:00", "status": "confirmed"}]}])
    special({"id": "jsac-si-2027", "series_id": "jsac-si", "acronym": "JSAC-SI", "year": 2027,
             "name": "IEEE Journal on Selected Areas in Communications Special Issue", "kind": "conference", "parent_id": None,
             "country": {"value": "ONLINE", "status": "resolved", "method": "keyword"}, "city": None,
             "start": None, "end": None, "publisher": "IEEE",
             "topics": {"value": ["communications"], "status": "resolved", "method": "keyword_rule"},
             "rank_latest": {"source": "ICORE2026", "rank": None, "match": "none"}, "homepage": None, "flags": ["journal"]},
            [{"id": "main", "milestones": [{"type": "submission", "at": "2027-03-01T23:59:00-12:00", "status": "confirmed"}]}])
    special({"id": "mockup-2027", "series_id": "mockup", "acronym": "TEST", "year": 2027,
             "name": "Mockup test conference", "kind": "conference", "parent_id": None,
             "country": {"value": "FR", "status": "resolved", "method": "city_table"}, "city": "Paris",
             "start": "2027-06-15", "end": "2027-06-18", "publisher": None,
             "topics": {"value": [], "status": "unknown", "method": "none"},
             "rank_latest": {"source": "ICORE2026", "rank": None, "match": "none"}, "homepage": None, "flags": ["test_or_mockup"]},
            [{"id": "main", "milestones": [{"type": "submission", "at": "2027-02-01T23:59:00-12:00", "status": "confirmed"}]}])
    special({"id": "placeholder-2027", "series_id": "placeholder", "acronym": "PLACE", "year": 2027,
             "name": "Conference with a placeholder deadline", "kind": "conference", "parent_id": None,
             "country": {"value": "VN", "status": "resolved", "method": "text_country"}, "city": "Hà Nội",
             "start": "2027-05-05", "end": "2027-05-07", "publisher": None,
             "topics": {"value": ["software-engineering"], "status": "resolved", "method": "keyword_rule"},
             "rank_latest": {"source": "ICORE2026", "rank": None, "match": "none"}, "homepage": None,
             "flags": ["placeholder_deadline", "deadline_after_event"]},
            [{"id": "main", "milestones": [{"type": "submission", "at": "2037-12-31T23:59:00-12:00", "status": "confirmed"}]}])
    special({"id": "past-2026", "series_id": "past", "acronym": "PAST", "year": 2026,
             "name": "Conference whose deadline has passed", "kind": "conference", "parent_id": None,
             "country": {"value": "AU", "status": "resolved", "method": "city_table"}, "city": "Perth",
             "start": "2027-01-12", "end": "2027-01-14", "publisher": "IEEE",
             "topics": {"value": ["control"], "status": "resolved", "method": "keyword_rule"},
             "rank_latest": {"source": "ICORE2026", "rank": "C", "match": "fuzzy_title"}, "homepage": "https://past.example.org/", "flags": []},
            [{"id": "main", "milestones": [
                {"type": "submission", "at": "2026-09-30T23:59:00-12:00", "status": "confirmed", "extended_count": 2,
                 "history": [{"kind": "extended", "old": "2026-09-01T23:59:00-12:00", "new": "2026-09-15T23:59:00-12:00", "detected_at": "2026-08-30T03:00:00Z", "source": "official"},
                             {"kind": "extended", "old": "2026-09-15T23:59:00-12:00", "new": "2026-09-30T23:59:00-12:00", "detected_at": "2026-09-14T03:00:00Z", "source": "official"},
                             {"kind": "source_change", "old": "2026-09-29T23:59:00-12:00", "new": "2026-09-30T23:59:00-12:00", "detected_at": "2026-09-20T03:00:00Z", "source": "official"}]},
                {"type": "notification", "at": "2026-11-15T23:59:00-12:00", "status": "confirmed"}]}],
            {"ICORE2026": {"rank": "C", "match": "fuzzy_title"}, "CORE2023": {"rank": "B", "match": "fuzzy_title"}})
    for extra in range(4):
        day = date(2027, 3, 8)
        special({"id": f"busy-{extra}-2027", "series_id": f"busy-{extra}", "acronym": f"BUSY{extra}", "year": 2027,
                 "name": f"Busy day conference number {extra}", "kind": "conference", "parent_id": None,
                 "country": {"value": "SG", "status": "resolved", "method": "city_table"}, "city": "Singapore",
                 "start": "2027-07-01", "end": "2027-07-03", "publisher": "ACM",
                 "topics": {"value": ["databases"], "status": "resolved", "method": "keyword_rule"},
                 "rank_latest": {"source": "ICORE2026", "rank": "B", "match": "exact_acronym"}, "homepage": None, "flags": []},
                [{"id": "main", "milestones": [{"type": "submission", "at": aoe(day), "status": "confirmed"}]}],
                {"ICORE2026": {"rank": "B", "match": "exact_acronym"}})

    index_entries = []
    for entry, tracks in editions:
        main = next((track for track in tracks if track["id"] == "main"), None)
        if main is not None:
            entry = dict(entry)
            entry["milestones"] = []
            for milestone in main["milestones"]:
                item = {"type": milestone["type"], "track": "main", "at": milestone["at"], "status": milestone["status"],
                        "extended_count": milestone.get("extended_count", 0)}
                entry["milestones"].append(item)
        index_entries.append(entry)
        detail = dict(entry)
        detail["schema_version"] = 1
        if "kind" in entry and entry["kind"] is not None:
            detail["kind"] = {"value": entry["kind"], "status": "resolved", "method": "default"}
        elif "kind" in entry:
            detail["kind"] = None
        if entry.get("publisher") is not None:
            detail["publisher"] = {"value": entry["publisher"], "status": "resolved", "method": "keyword_rule"}
        elif "publisher" in entry:
            detail["publisher"] = None
        detail["tracks"] = [{"id": track["id"], "milestones": [
            {"type": m["type"], "track": track["id"], "at": m["at"], "status": m["status"],
             "extended_count": m.get("extended_count", 0), "time_assumed": m["at"] is not None and m["at"].endswith("23:59:00-12:00"),
             "zone_assumed": False, "label": m["type"].replace("_", " ").capitalize(), "history": m.get("history", []),
             "sources": [{"source": "easychair", "url": None, "fetched_at": "2026-12-14T03:00:00Z"}]}
            for m in track["milestones"]]} for track in tracks]
        if entry.get("series_id"):
            detail["rankings"] = {key: {"rank": value["rank"], "match": value["match"], "title": entry.get("name")}
                                  for key, value in series_ranks[entry["series_id"]]["ranks"].items()}
            detail["proceedings"] = [{"year": entry["year"] - 1, "url": f"https://example.org/proceedings/{entry['series_id']}/{entry['year'] - 1}"}] \
                if entry.get("publisher") else []
        detail["sources"] = [{"ref": f"easychair:{entry['id']}", "source": "easychair", "source_id": entry["id"],
                              "url": None, "fetched_at": "2026-12-14T03:00:00Z"}]
        details[entry["id"]] = detail
    index = {"schema_version": 1, "generated_at": GENERATED_AT, "demo": True,
             "editions": sorted(index_entries, key=lambda item: item["id"])}
    sources = [{"id": "ICORE2026", "label": "ICORE 2026", "family": "CORE", "year": 2026, "latest": True, "loaded": True},
               {"id": "CORE2023", "label": "CORE 2023", "family": "CORE", "year": 2023, "latest": True, "loaded": True},
               {"id": "CORE2021", "label": "CORE 2021", "family": "CORE", "year": 2021, "latest": True, "loaded": True},
               {"id": "ERA2010", "label": "ERA 2010", "family": "ERA", "year": 2010, "latest": False, "loaded": False}]
    rankings = {"schema_version": 1, "generated_at": GENERATED_AT, "sources": sources,
                "series": dict(sorted(series_ranks.items()))}
    topics = {"schema_version": 1, "generated_at": GENERATED_AT,
              "topics": [{"id": key, "en": LABELS[key][0], "vi": LABELS[key][1]} for key in TOPICS]}
    return index, details, rankings, topics


def write(path, data):
    """Write JSON with sorted keys and a final newline."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def main():
    """Write every fixture file."""
    index, details, rankings, topics = make()
    if OUT.exists():
        for old in (OUT / "editions").glob("*.json"):
            old.unlink()
    write(OUT / "index.json", index)
    write(OUT / "rankings.json", rankings)
    write(OUT / "topics.json", topics)
    for edition_id, detail in details.items():
        write(OUT / "editions" / f"{edition_id}.json", detail)
    print(f"{len(index['editions'])} editions written to {OUT}")


if __name__ == "__main__":
    main()

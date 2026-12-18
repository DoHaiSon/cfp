"""Turn EasyChair Smart CFP pages saved from a browser into raw records.

EasyChair's Terms of Service forbid accessing the service by automated
means, so this module never downloads anything. Someone opens the pages in a
browser, saves them (``Ctrl+S``) and either runs this module on the files or
uploads them to ``data/inbox/easychair/``, where the workflow
``.github/workflows/convert-easychair.yml`` converts them and removes them.

Two kinds of page are understood.

- **Lists**: the Smart CFP home page, "New CFPs", a topic page, a search
  result. Each table row gives acronym, name, location, submission deadline,
  start date and topics.
- **One CFP** (``https://easychair.org/cfp/<name>``): title, place and dates,
  conference web page, submission link, the deadlines in the date table and
  topics.

Records go to ``data/raw/easychair/<YYYY-MM-DD>.jsonl`` (the day of the
conversion). Records already in that file are kept, and a record converted
again replaces the older one, so several uploads on one day add up. Rows of a
list and the page of the same CFP are merged, the page's values first.

Usage::

    python -m pipeline.adapters.easychair_html saved-page.html [more.html ...]
    python -m pipeline.adapters.easychair_html --inbox [--remove]
"""

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path

from pipeline.adapters.http import milestone, now_iso, raw_record, write_jsonl

SOURCE = "easychair"
BASE_URL = "https://easychair.org"
INBOX = Path("data/inbox/easychair")
OUTPUT = Path("data/raw/easychair")
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
MONTHS = ("January|February|March|April|May|June|July|August|September|October|November|December|"
          "Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec")
SAVED_FROM_RE = re.compile(r"saved from url=\(\d+\)(\S+)", re.I)
CFP_PATH_RE = re.compile(r"(?:^|easychair\.org)/cfp/([A-Za-z0-9_.-]+)/?(?:[?#].*)?$")
NOT_A_CFP = {"topic", "search", "new", "all", "choose", "watchlist", "watchlist_add_x", "my", "home"}
YEAR_TAIL_RE = re.compile(r"^(.*?)[\s'-]*((?:19|20)\d{2})$")


class Node:
    """One element of a small document tree.

    Parameters
    ----------
    tag
        Tag name in lower case.
    attrs
        Attribute dict.
    parent
        Parent node or ``None``.
    """

    def __init__(self, tag, attrs, parent):
        self.tag = tag
        self.attrs = attrs
        self.parent = parent
        self.children = []

    def text(self):
        """Visible text of the node, spaces collapsed.

        Returns
        -------
        The text.
        """
        parts = []
        for child in self.children:
            parts.append(child if isinstance(child, str) else child.text())
        return re.sub(r"\s+", " ", " ".join(parts)).strip()

    def iter(self, tag=None):
        """Walk the subtree in document order.

        Parameters
        ----------
        tag
            Only nodes with this tag, or every node when ``None``.

        Yields
        ------
        Nodes.
        """
        for child in self.children:
            if isinstance(child, Node):
                if tag is None or child.tag == tag:
                    yield child
                yield from child.iter(tag)

    def classes(self):
        """Class names of the node.

        Returns
        -------
        A set of names.
        """
        return set((self.attrs.get("class") or "").split())

    def find(self, tag=None, id_=None, cls=None):
        """First node in the subtree that matches.

        Parameters
        ----------
        tag
            Tag name or ``None``.
        id_
            Value of ``id`` or ``None``.
        cls
            One class name or ``None``.

        Returns
        -------
        The node or ``None``.
        """
        for node in self.iter(tag):
            if id_ is not None and node.attrs.get("id") != id_:
                continue
            if cls is not None and cls not in node.classes():
                continue
            return node
        return None


class TreeBuilder(HTMLParser):
    """Build a :class:`Node` tree, tolerant of unclosed tags."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("#root", {}, None)
        self.current = self.root
        self.comments = []

    def handle_starttag(self, tag, attrs):
        node = Node(tag, {key: value or "" for key, value in attrs}, self.current)
        self.current.children.append(node)
        if tag not in VOID:
            self.current = node

    def handle_startendtag(self, tag, attrs):
        self.current.children.append(Node(tag, {key: value or "" for key, value in attrs}, self.current))

    def handle_endtag(self, tag):
        node = self.current
        while node is not None and node.tag != tag:
            node = node.parent
        if node is not None and node.parent is not None:
            self.current = node.parent

    def handle_data(self, data):
        if self.current.tag not in ("script", "style"):
            self.current.children.append(data)

    def handle_comment(self, data):
        self.comments.append(data)


def parse_tree(text):
    """Parse HTML text.

    Parameters
    ----------
    text
        HTML.

    Returns
    -------
    A tuple ``(root, comments)``.
    """
    builder = TreeBuilder()
    builder.feed(text)
    builder.close()
    return builder.root, builder.comments


def cfp_slug(href):
    """Name of a CFP in an EasyChair link, or ``None``.

    Parameters
    ----------
    href
        Link target, relative (``/cfp/ICSPS2027``) or absolute.

    Returns
    -------
    The case-preserved name, or ``None`` for links that are not one CFP.
    """
    match = CFP_PATH_RE.search((href or "").strip())
    if not match:
        return None
    slug = match.group(1)
    if slug.lower() in NOT_A_CFP or slug.lower().endswith(".cgi"):
        return None
    return slug


def split_acronym(text):
    """Split ``ICSPS 2027`` or ``AIIT2027`` into acronym and year.

    Parameters
    ----------
    text
        Acronym as shown.

    Returns
    -------
    A tuple ``(acronym, year)``; ``year`` is an int or ``None``.
    """
    text = (text or "").strip()
    match = YEAR_TAIL_RE.match(text)
    if match and match.group(1).strip():
        return match.group(1).strip(), int(match.group(2))
    return text or None, None


def key_date(cell):
    """Date of a table cell from its ``data-key`` (milliseconds since 1970).

    Parameters
    ----------
    cell
        A ``td`` node.

    Returns
    -------
    ISO date text, or ``None``.
    """
    key = cell.attrs.get("data-key", "")
    if not re.fullmatch(r"-?\d{9,}", key):
        return None
    return datetime.fromtimestamp(int(key) / 1000, tz=timezone.utc).date().isoformat()


def topics_of(node):
    """Topic labels shown as tags inside a node.

    Parameters
    ----------
    node
        Any node.

    Returns
    -------
    A list of labels without repeats.
    """
    labels = []
    for span in node.iter("span"):
        if "tag" in span.classes():
            label = span.text()
            if label and label not in labels:
                labels.append(label)
    return labels


def header_names(table):
    """Column names of a list table, in lower case.

    Parameters
    ----------
    table
        A ``table`` node.

    Returns
    -------
    A list of names.
    """
    return [re.sub(r"\s+", " ", th.text()).strip().lower()
            for th in table.iter("th") if containing_table(th) is table]


def containing_table(node):
    """Return the nearest table containing a node."""
    parent = node.parent
    while parent is not None and parent.tag != "table":
        parent = parent.parent
    return parent


def list_rows(root):
    """Rows of every CFP list table on a page.

    A row counts when its first cell links to one CFP.

    Parameters
    ----------
    root
        Document root.

    Returns
    -------
    A list of dicts with ``slug``, ``acronym_text``, ``name``, ``location``,
    ``deadline``, ``deadline_iso``, ``start``, ``start_iso`` and ``topics``.
    """
    rows = []
    for table in root.iter("table"):
        names = header_names(table)
        if not any("acronym" in name for name in names):
            continue
        column = {}
        for index, name in enumerate(n for n in names if not n.startswith("◀")):
            column.setdefault(name, index)
        for tr in table.iter("tr"):
            if containing_table(tr) is not table:
                continue
            cells = [child for child in tr.children if isinstance(child, Node) and child.tag == "td"]
            if len(cells) < 5:
                continue
            link = cells[0].find("a")
            slug = cfp_slug(link.attrs.get("href")) if link else None
            if not slug:
                continue

            def cell(label, default):
                for name, index in column.items():
                    if label in name and index < len(cells):
                        return cells[index]
                return cells[default] if default < len(cells) else None

            deadline_cell = cell("deadline", 3)
            start_cell = cell("start", 4)
            topic_cell = cell("topic", 5)
            rows.append({
                "slug": slug,
                "acronym_text": link.text(),
                "name": cell("name", 1).text() or None,
                "location": cell("location", 2).text() or None,
                "deadline": deadline_cell.text() if deadline_cell else None,
                "deadline_iso": key_date(deadline_cell) if deadline_cell else None,
                "start": start_cell.text() if start_cell else None,
                "start_iso": key_date(start_cell) if start_cell else None,
                "topics": topics_of(topic_cell) if topic_cell else [],
            })
    return rows


def milestone_type(label):
    """Milestone type for a label of the date table.

    Parameters
    ----------
    label
        Label such as ``Submission deadline``.

    Returns
    -------
    ``abstract``, ``submission``, ``notification``, ``camera_ready`` or
    ``None`` when the row is not a deadline.
    """
    lowered = label.lower()
    if "abstract" in lowered:
        return "abstract"
    if "notification" in lowered or "acceptance" in lowered:
        return "notification"
    if "camera" in lowered or "final" in lowered:
        return "camera_ready"
    if "submission" in lowered and ("deadline" in lowered or "date" in lowered):
        return "submission"
    if "deadline" in lowered:
        return None
    return False


def split_date_place(text):
    """Split ``Chonburi, Thailand, March 30-April 2, 2027`` into place and dates.

    Parameters
    ----------
    text
        The line under a CFP's title.

    Returns
    -------
    A tuple ``(location, when)``; either may be ``None``.
    """
    text = (text or "").strip().strip(",")
    if not text:
        return None, None
    match = re.search(rf",\s*(?=(?:{MONTHS})\b|\d{{1,2}}\s*(?:-\s*\d{{1,2}}\s*)?(?:{MONTHS})\b)", text)
    if not match:
        if re.search(rf"\b(?:{MONTHS})\b.*\d{{4}}", text):
            return None, text
        return text, None
    return text[:match.start()].strip() or None, text[match.end():].strip() or None


def single_cfp(root, page_url):
    """Fields of a page that shows one CFP.

    Parameters
    ----------
    root
        Document root.
    page_url
        Address the page was saved from, or ``None``.

    Returns
    -------
    A dict like a list row plus ``when``, ``homepage``, ``submission_link`` and
    ``milestones``, or ``None`` when the page is not one CFP.
    """
    title_node = root.find(id_="cfptitle")
    if title_node is None:
        return None
    title = title_node.text()
    head, _, name = title.partition(":")
    if not name:
        head, name = "", title
    location, when = split_date_place(root.find(id_="cfpdateplace").text() if root.find(id_="cfpdateplace") else "")
    homepage = submission_link = None
    milestones = []
    date_table = root.find("table", cls="date_table")
    if date_table is not None:
        for tr in date_table.iter("tr"):
            cells = [child for child in tr.children if isinstance(child, Node) and child.tag == "td"]
            if len(cells) < 2:
                continue
            label, value_cell = cells[0].text(), cells[1]
            link = value_cell.find("a")
            value = (link.attrs.get("href") if link else None) or value_cell.text()
            lowered = label.lower()
            if "web page" in lowered or "website" in lowered or "homepage" in lowered:
                homepage = value
            elif "submission link" in lowered:
                submission_link = value
            else:
                kind = milestone_type(label)
                if kind is not False and value_cell.text():
                    milestones.append(milestone(kind, label, value_cell.text()))
    slug = cfp_slug(page_url) if page_url else None
    acronym_text = head.strip() or None
    if not slug and acronym_text:
        slug = re.sub(r"[^a-z0-9]", "", acronym_text.lower()) or None
    if not slug:
        return None
    topic_box = root.find("div", cls="topics")
    return {
        "slug": slug, "acronym_text": acronym_text, "name": name.strip() or None, "title": title,
        "location": location, "when": when, "homepage": homepage, "submission_link": submission_link,
        "milestones": milestones, "topics": topics_of(topic_box) if topic_box is not None else [],
    }


def saved_from(comments, root):
    """Address a page was saved from, when the browser left it in the file.

    Parameters
    ----------
    comments
        HTML comments of the page.
    root
        Document root.

    Returns
    -------
    The address or ``None``.
    """
    for comment in comments:
        match = SAVED_FROM_RE.search(comment)
        if match:
            return match.group(1)
    for link in root.iter("link"):
        if link.attrs.get("rel", "").lower() == "canonical" and link.attrs.get("href"):
            return link.attrs["href"]
    return None


def record_from_row(row, fetched_at, origin):
    """Raw record from one row of a list.

    Parameters
    ----------
    row
        Dict from :func:`list_rows`.
    fetched_at
        ISO time of the conversion.
    origin
        Name of the saved file, kept in ``extra``.

    Returns
    -------
    The record.
    """
    acronym, year = split_acronym(row["acronym_text"])
    milestones = []
    if row.get("deadline"):
        milestones.append(milestone("submission", "Submission deadline", row["deadline_iso"] or row["deadline"]))
    start = row.get("start_iso") or row.get("start") or None
    start_year = re.search(r"((?:19|20)\d{2})", start or "")
    return raw_record(
        SOURCE, row["slug"], fetched_at,
        source_url=f"{BASE_URL}/cfp/{row['slug']}",
        title=" ".join(part for part in (row["acronym_text"], row["name"]) if part) or None,
        acronym=acronym, year=year or (int(start_year.group(1)) if start_year else None),
        name=row["name"], location=row["location"], start=start,
        milestones=milestones, topics=row["topics"],
        extra={"partial": True, "saved_pages": [origin]},
        original={"acronym": row["acronym_text"], "name": row["name"], "location": row["location"],
                  "submission_deadline": row["deadline"], "start_date": row["start"]},
    )


def record_from_page(page, fetched_at, origin):
    """Raw record from a page that shows one CFP.

    Parameters
    ----------
    page
        Dict from :func:`single_cfp`.
    fetched_at
        ISO time of the conversion.
    origin
        Name of the saved file, kept in ``extra``.

    Returns
    -------
    The record.
    """
    acronym, year = split_acronym(page["acronym_text"])
    return raw_record(
        SOURCE, page["slug"], fetched_at,
        source_url=f"{BASE_URL}/cfp/{page['slug']}",
        title=page["title"], acronym=acronym, year=year, name=page["name"],
        location=page["location"], when=page["when"], homepage=page["homepage"],
        milestones=page["milestones"], topics=page["topics"],
        extra={"partial": False, "submission_link": page["submission_link"], "saved_pages": [origin]},
        original={"title": page["title"], "date_place": " ".join(p for p in (page["location"], page["when"]) if p)},
    )


def merge(old, new):
    """Merge two records of one CFP.

    A full page beats a list row; otherwise the newer record wins. Empty
    fields are filled from the other record and topics are joined.

    Parameters
    ----------
    old
        Record already known.
    new
        Record just converted.

    Returns
    -------
    The merged record.
    """
    first, second = new, old
    if new["extra"].get("partial") and not old["extra"].get("partial"):
        first, second = old, new
    merged = dict(first)
    for key, value in second.items():
        if merged.get(key) in (None, "", [], {}) and value not in (None, "", [], {}):
            merged[key] = value
    kinds = {entry.get("type") for entry in first.get("milestones") or []}
    merged["milestones"] = list(first.get("milestones") or []) + [
        entry for entry in second.get("milestones") or [] if entry.get("type") not in kinds]
    merged["topics"] = list(dict.fromkeys((first.get("topics") or []) + (second.get("topics") or [])))
    extra = dict(second.get("extra") or {})
    extra.update(first.get("extra") or {})
    extra["saved_pages"] = sorted(set((old["extra"].get("saved_pages") or []) + (new["extra"].get("saved_pages") or [])))
    merged["extra"] = extra
    return merged


def convert(text, origin, fetched_at):
    """Raw records of one saved page.

    Parameters
    ----------
    text
        HTML of the page.
    origin
        File name, kept in ``extra.saved_pages``.
    fetched_at
        ISO time of the conversion.

    Returns
    -------
    A list of records, possibly empty when the page is not an EasyChair CFP
    page.
    """
    root, comments = parse_tree(text)
    records = {}
    page = single_cfp(root, saved_from(comments, root))
    if page:
        records[page["slug"]] = record_from_page(page, fetched_at, origin)
    for row in list_rows(root):
        record = record_from_row(row, fetched_at, origin)
        slug = row["slug"]
        records[slug] = merge(records[slug], record) if slug in records else record
    return list(records.values())


def read_existing(path):
    """Records already in an output file.

    Parameters
    ----------
    path
        JSON lines file.

    Returns
    -------
    A dict ``{source_id: record}``.
    """
    known = {}
    if Path(path).exists():
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            if line.strip():
                record = json.loads(line)
                known[record["source_id"]] = record
    return known


def run(files, output_dir=OUTPUT, fetched_at=None):
    """Convert saved pages and add them to today's raw file.

    Parameters
    ----------
    files
        Paths of saved pages.
    output_dir
        Folder for ``<YYYY-MM-DD>.jsonl``.
    fetched_at
        ISO time to stamp, now when ``None``.

    Returns
    -------
    A tuple ``(path, counts)`` where ``counts`` maps each file name to the
    number of records found in it.
    """
    fetched_at = fetched_at or now_iso()
    path = Path(output_dir) / f"{fetched_at[:10]}.jsonl"
    known = read_existing(path)
    counts = {}
    for file in files:
        file = Path(file)
        text = file.read_bytes().decode("utf-8", errors="replace")
        found = convert(text, file.name, fetched_at)
        counts[file.name] = len(found)
        for record in found:
            sid = record["source_id"]
            known[sid] = merge(known[sid], record) if sid in known else record
    if known:
        write_jsonl(known.values(), path)
    return path, counts


def main(argv=None):
    """Command line entry point.

    Parameters
    ----------
    argv
        Arguments, ``sys.argv[1:]`` when ``None``.

    Returns
    -------
    Exit status: 1 when no file gave any record.
    """
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("files", nargs="*", help="saved EasyChair pages (.html)")
    parser.add_argument("--inbox", action="store_true", help=f"convert every page in {INBOX}")
    parser.add_argument("--remove", action="store_true", help="delete each page that gave records")
    parser.add_argument("--output", default=str(OUTPUT), help="output folder")
    args = parser.parse_args(argv)
    files = [Path(f) for f in args.files]
    if args.inbox:
        files += sorted(p for p in INBOX.glob("*") if p.suffix.lower() in (".html", ".htm"))
    if not files:
        print("No saved page given")
        return 0
    path, counts = run(files, args.output)
    for name, count in counts.items():
        print(f"{name}: {count} records")
    if args.remove:
        for file in files:
            if counts.get(file.name):
                file.unlink()
    if not any(counts.values()):
        print("::warning::No EasyChair CFP found in the saved pages")
        return 1
    print(f"Wrote {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

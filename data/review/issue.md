Updated 2026-12-15T17:39:34Z.

**799** entries in the queue, **2** new since the last run. The full list is in `data/review/queue.json`.

To fix an entry, add its YAML block to a file in `data/overrides/` in a pull request. The next run applies it and the entry leaves the queue.

### Possible duplicate (1 new)

- ACL (ccfddl:acl27) and NAACL (openreview:aclweb.org/NAACL/2027/Conference) share only the name signal

  ```yaml
  - same: [ccfddl:acl27, openreview:aclweb.org/NAACL/2027/Conference]
  # or, when they are different events:
  - different: [ccfddl:acl27, openreview:aclweb.org/NAACL/2027/Conference]
  ```

### Rank ambiguous (1 new)

- WWW (www) in ICORE2026, CORE2023, CORE2021, CORE2020, CORE2018, CORE2017, CORE2014, CORE2013, CORE2008, ERA2010: the acronym matches but the titles are very different

  ```yaml
  - series: www
    ranking:
      ICORE2026: {acronym: "WWW", title: "International World Wide Web Conference"}
      # or: none
      CORE2023: {acronym: "WWW", title: "International World Wide Web Conference"}
      # or: none
      CORE2021: {acronym: "WWW", title: "International World Wide Web Conference"}
      # or: none
      CORE2020: {acronym: "WWW", title: "International World Wide Web Conference"}
      # or: none
      CORE2018: {acronym: "WWW", title: "International World Wide Web Conference"}
      # or: none
      CORE2017: {acronym: "WWW", title: "International World Wide Web Conference"}
      # or: none
      CORE2014: {acronym: "WWW", title: "International World Wide Web Conference"}
      # or: none
      CORE2013: {acronym: "WWW", title: "International World Wide Web Conference"}
      # or: none
      CORE2008: {acronym: "WWW", title: "International World Wide Web Conference"}
      # or: none
      ERA2010: {acronym: "WWW", title: "International World Wide Web Conference"}
      # or: none
  ```


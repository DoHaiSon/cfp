Updated 2026-12-15T17:42:46Z.

**799** entries in the queue, **2** new since the last run. The full list is in `data/review/queue.json`.

To fix an entry, add its YAML block to a file in `data/overrides/` in a pull request. The next run applies it and the entry leaves the queue.

### Rank ambiguous (2 new)

- SEC (sec) in ICORE2026, CORE2023, CORE2021: several rows share the acronym and no title is close enough

  ```yaml
  - series: sec
    ranking:
      ICORE2026: {acronym: "IFIP SEC", title: "IFIP Information Security & Privacy Conference"}
      # or {acronym: "SEC", title: "ACM/IEEE Symposium on Edge Computing"}
      # or: none
      CORE2023: {acronym: "IFIP SEC", title: "IFIP Information Security & Privacy Conference"}
      # or {acronym: "SEC", title: "ACM/IEEE Symposium on Edge Computing"}
      # or: none
      CORE2021: {acronym: "IFIP SEC", title: "IFIP Information Security & Privacy Conference"}
      # or {acronym: "SEC", title: "ACM/IEEE Symposium on Edge Computing"}
      # or: none
  ```

- SIBGRAPI (sibgrapi) in ERA2010: the acronym matches but the titles are very different

  ```yaml
  - series: sibgrapi
    ranking:
      ERA2010: {acronym: "SIBGRAPI", title: "Brazilian Symposium on Computer Graphics and Image Processing"}
      # or: none
  ```


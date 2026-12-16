Updated 2026-12-16T13:40:21Z.

**885** entries in the queue, **1** new since the last run. The full list is in `data/review/queue.json`.

To fix an entry, add its YAML block to a file in `data/overrides/` in a pull request. The next run applies it and the entry leaves the queue.

### Rank ambiguous (1 new)

- SIBGRAPI (sibgrapi) in ERA2010: the acronym matches but the titles are very different

  ```yaml
  - series: sibgrapi
    ranking:
      ERA2010: {acronym: "SIBGRAPI", title: "Brazilian Symposium on Computer Graphics and Image Processing"}
      # or: none
  ```


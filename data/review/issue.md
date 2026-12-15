Updated 2026-12-15T17:21:44Z.

**727** entries in the queue, **1** new since the last run. The full list is in `data/review/queue.json`.

To fix an entry, add its YAML block to a file in `data/overrides/` in a pull request. The next run applies it and the entry leaves the queue.

### Country ambiguous (1 new)

- adma-2026: country ambiguous for "Hong Kong, China" (the location names more than one country)

  ```yaml
  - edition: adma-2026
    country:   # CN, HK
    city: 
  ```


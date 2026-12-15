Updated 2026-12-15T20:45:13Z.

**1273** entries in the queue, **5** new since the last run. The full list is in `data/review/queue.json`.

To fix an entry, add its YAML block to a file in `data/overrides/` in a pull request. The next run applies it and the entry leaves the queue.

### Country unknown (3 new)

- iccs-2027: country unknown for "" (no location given)

  ```yaml
  - edition: iccs-2027
    country:   # ?
    city: 
  ```

- icsa-2027: country unknown for "" (no location given)

  ```yaml
  - edition: icsa-2027
    country:   # ?
    city: 
  ```

- itcs-2027: country unknown for "" (no location given)

  ```yaml
  - edition: itcs-2027
    country:   # ?
    city: 
  ```

### Possible duplicate (1 new)

- SANER (ccfddl:saner2027) and ICSA (official:icsa-2027) share only the host signal

  ```yaml
  - same: [ccfddl:saner2027, official:icsa-2027]
  # or, when they are different events:
  - different: [ccfddl:saner2027, official:icsa-2027]
  ```

### Source topic unmapped (1 new)

- Source topic "visual computing" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "visual computing": []
  ```


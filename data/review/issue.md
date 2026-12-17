Updated 2026-12-17T06:13:41Z.

**1079** entries in the queue, **191** new since the last run. The full list is in `data/review/queue.json`.

To fix an entry, add its YAML block to a file in `data/overrides/` in a pull request. The next run applies it and the entry leaves the queue.

### Country ambiguous (2 new)

- ecss-2027: country ambiguous for "London" (London exists in several countries)

  ```yaml
  - edition: ecss-2027
    country:   # CA, GB
    city: London
  ```

- egen-2027: country ambiguous for "London" (London exists in several countries)

  ```yaml
  - edition: egen-2027
    country:   # CA, GB
    city: London
  ```

### Country unknown (25 new)

- callforpapers-2026: country unknown for "" (no location given)

  ```yaml
  - edition: callforpapers-2026
    country:   # ?
    city: 
  ```

- cfg-2027: country unknown for "" (no location given)

  ```yaml
  - edition: cfg-2027
    country:   # ?
    city: 
  ```

- coin-2026: country unknown for "" (no location given)

  ```yaml
  - edition: coin-2026
    country:   # ?
    city: 
  ```

- darkness-2027: country unknown for "" (no location given)

  ```yaml
  - edition: darkness-2027
    country:   # ?
    city: 
  ```

- ecophilosophy-2027: country unknown for "" (no location given)

  ```yaml
  - edition: ecophilosophy-2027
    country:   # ?
    city: 
  ```

- glcspililj-2025: country unknown for "" (no location given)

  ```yaml
  - edition: glcspililj-2025
    country:   # ?
    city: 
  ```

- handbookoftransecology-2027: country unknown for "" (no location given)

  ```yaml
  - edition: handbookoftransecology-2027
    country:   # ?
    city: 
  ```

- hepconf-2026: country unknown for "Melbourne-Australia Online Conference" (no country or known city in the location)

  ```yaml
  - edition: hepconf-2026
    country:   # ?
    city: Melbourne-Australia Online Conference
  ```

- ijmit-2026: country unknown for "" (no location given)

  ```yaml
  - edition: ijmit-2026
    country:   # ?
    city: 
  ```

- jbem-2027: country unknown for "" (no location given)

  ```yaml
  - edition: jbem-2027
    country:   # ?
    city: 
  ```

- jci-2026: country unknown for "" (no location given)

  ```yaml
  - edition: jci-2026
    country:   # ?
    city: 
  ```

- jlsacfp-2026: country unknown for "" (no location given)

  ```yaml
  - edition: jlsacfp-2026
    country:   # ?
    city: 
  ```

- jlsacfpmarch-2027: country unknown for "" (no location given)

  ```yaml
  - edition: jlsacfpmarch-2027
    country:   # ?
    city: 
  ```

- jlsaspecialissue-2027: country unknown for "" (no location given)

  ```yaml
  - edition: jlsaspecialissue-2027
    country:   # ?
    city: 
  ```

- multipolarity-2025: country unknown for "" (no location given)

  ```yaml
  - edition: multipolarity-2025
    country:   # ?
    city: 
  ```

- niccolomachiavelliandspain-2025: country unknown for "" (no location given)

  ```yaml
  - edition: niccolomachiavelliandspain-2025
    country:   # ?
    city: 
  ```

- nicolasmaquiaveloyespana-2025: country unknown for "" (no location given)

  ```yaml
  - edition: nicolasmaquiaveloyespana-2025
    country:   # ?
    city: 
  ```

- phiaianthologyii-2027: country unknown for "" (no location given)

  ```yaml
  - edition: phiaianthologyii-2027
    country:   # ?
    city: 
  ```

- philosophicalcounselor-2027: country unknown for "" (no location given)

  ```yaml
  - edition: philosophicalcounselor-2027
    country:   # ?
    city: 
  ```

- postcovid-2027: country unknown for "" (no location given)

  ```yaml
  - edition: postcovid-2027
    country:   # ?
    city: 
  ```

- shift-2026: country unknown for "" (no location given)

  ```yaml
  - edition: shift-2026
    country:   # ?
    city: 
  ```

- transecology-2026: country unknown for "" (no location given)

  ```yaml
  - edition: transecology-2026
    country:   # ?
    city: 
  ```

- transgenderecology-2026: country unknown for "" (no location given)

  ```yaml
  - edition: transgenderecology-2026
    country:   # ?
    city: 
  ```

- vibjha-2026: country unknown for "" (no location given)

  ```yaml
  - edition: vibjha-2026
    country:   # ?
    city: 
  ```

- womenincircus-2026: country unknown for "University of Sheffield" (no country or known city in the location (homepage domain suggests GB, not used alone))

  ```yaml
  - edition: womenincircus-2026
    country:   # GB
    city: University of Sheffield
  ```

### Event dates dropped (4 new)

- depling-2023: no plausible event dates for 2023 (wikicfp:169901 2023-03-09..2023-09-12 (too_long))

  ```yaml
  - edition: depling-2023
    start:   # YYYY-MM-DD
    end: 
  ```

- jlsaspecialissue-2026: no plausible event dates for 2026 (wikicfp:195455 2026-05-21..2026-09-15 (too_long))

  ```yaml
  - edition: jlsaspecialissue-2026
    start:   # YYYY-MM-DD
    end: 
  ```

- niccolomachiavelliandspain-2025: no plausible event dates for 2025 (wikicfp:187871 2025-04-26..2026-12-31 (too_long))

  ```yaml
  - edition: niccolomachiavelliandspain-2025
    start:   # YYYY-MM-DD
    end: 
  ```

- nicolasmaquiaveloyespana-2025: no plausible event dates for 2025 (wikicfp:187870 2025-04-26..2026-12-31 (too_long))

  ```yaml
  - edition: nicolasmaquiaveloyespana-2025
    start:   # YYYY-MM-DD
    end: 
  ```

### Possible duplicate (9 new)

- BPM (official:bpm-2027) and 25th ICBM (wikicfp:204535) share only the name signal

  ```yaml
  - same: [official:bpm-2027, wikicfp:204535]
  # or, when they are different events:
  - different: [official:bpm-2027, wikicfp:204535]
  ```

- ICDMT (official:icdmt-2027) and 25th ICBM (wikicfp:204535) share only the host signal

  ```yaml
  - same: [official:icdmt-2027, wikicfp:204535]
  # or, when they are different events:
  - different: [official:icdmt-2027, wikicfp:204535]
  ```

- ICDMT (official:icdmt-2027) and 25th IGAED (wikicfp:204670) share only the host signal

  ```yaml
  - same: [official:icdmt-2027, wikicfp:204670]
  # or, when they are different events:
  - different: [official:icdmt-2027, wikicfp:204670]
  ```

- ICDMT (official:icdmt-2027) and ICABT (wikicfp:204520) share only the host signal

  ```yaml
  - same: [official:icdmt-2027, wikicfp:204520]
  # or, when they are different events:
  - different: [official:icdmt-2027, wikicfp:204520]
  ```

- ICERI (official:iceri-2027) and EDULEARN (wikicfp:204524) share only the host signal

  ```yaml
  - same: [official:iceri-2027, wikicfp:204524]
  # or, when they are different events:
  - different: [official:iceri-2027, wikicfp:204524]
  ```

- ICIAR (official:iciar-2027) and ECIE (wikicfp:204071) share only the host signal

  ```yaml
  - same: [official:iciar-2027, wikicfp:204071]
  # or, when they are different events:
  - different: [official:iciar-2027, wikicfp:204071]
  ```

- INTED (official:inted-2027) and EDULEARN (wikicfp:204524) share only the host signal

  ```yaml
  - same: [official:inted-2027, wikicfp:204524]
  # or, when they are different events:
  - different: [official:inted-2027, wikicfp:204524]
  ```

- ISWC (ccfddl:iswc27) and SNLP (wikicfp:192674) share only the name signal

  ```yaml
  - same: [ccfddl:iswc27, wikicfp:192674]
  # or, when they are different events:
  - different: [ccfddl:iswc27, wikicfp:192674]
  ```

- ISWC (official:iswc-2027) and SNLP (wikicfp:192674) share only the name signal

  ```yaml
  - same: [official:iswc-2027, wikicfp:192674]
  # or, when they are different events:
  - different: [official:iswc-2027, wikicfp:192674]
  ```

### Source topic unmapped (141 new)

- Source topic "COMPUTATIONAL THINKING" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "COMPUTATIONAL THINKING": []
  ```

- Source topic "DEMOCRACY" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "DEMOCRACY": []
  ```

- Source topic "LEGISLATION" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "LEGISLATION": []
  ```

- Source topic "SOCIAL PSYCHOLOGY" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "SOCIAL PSYCHOLOGY": []
  ```

- Source topic "african economics" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "african economics": []
  ```

- Source topic "african studies" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "african studies": []
  ```

- Source topic "ageing" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "ageing": []
  ```

- Source topic "ai agents" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "ai agents": []
  ```

- Source topic "ai ethics" has no mapping (3 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "ai ethics": []
  ```

- Source topic "america" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "america": []
  ```

- Source topic "anthropology" has no mapping (8 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "anthropology": []
  ```

- Source topic "anthroponymy" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "anthroponymy": []
  ```

- Source topic "applied psychology" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "applied psychology": []
  ```

- Source topic "archaeology" has no mapping (3 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "archaeology": []
  ```

- Source topic "art history" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "art history": []
  ```

- Source topic "artificial intelligene" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "artificial intelligene": []
  ```

- Source topic "arts & humanities" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "arts & humanities": []
  ```

- Source topic "arts-based research" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "arts-based research": []
  ```

- Source topic "astrology" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "astrology": []
  ```

- Source topic "banking" has no mapping (2 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "banking": []
  ```

- Source topic "behavioral addictions" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "behavioral addictions": []
  ```

- Source topic "biology" has no mapping (2 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "biology": []
  ```

- Source topic "biostatistics" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "biostatistics": []
  ```

- Source topic "business ethics" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "business ethics": []
  ```

- Source topic "business management" has no mapping (2 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "business management": []
  ```

- Source topic "business studies" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "business studies": []
  ```

- Source topic "caribbean studies" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "caribbean studies": []
  ```

- Source topic "causal inference" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "causal inference": []
  ```

- Source topic "clinical psychology" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "clinical psychology": []
  ```

- Source topic "computer technology" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "computer technology": []
  ```

- Source topic "constitution" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "constitution": []
  ```

- Source topic "corporate governance" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "corporate governance": []
  ```

- Source topic "corporate purpose" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "corporate purpose": []
  ```

- Source topic "creative arts" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "creative arts": []
  ```

- Source topic "creativity" has no mapping (5 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "creativity": []
  ```

- Source topic "criticism and theory" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "criticism and theory": []
  ```

- Source topic "cuture studies" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "cuture studies": []
  ```

- Source topic "decision support" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "decision support": []
  ```

- Source topic "development studies" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "development studies": []
  ```

- Source topic "development" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "development": []
  ```

### Topics unknown (10 new)

…and 111 more new entries in `data/review/queue.json`.

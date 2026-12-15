Updated 2026-12-15T18:15:45Z.

> [!WARNING]
> Quality limits crossed: New possible duplicates (48)

**1083** entries in the queue, **189** new since the last run. The full list is in `data/review/queue.json`.

To fix an entry, add its YAML block to a file in `data/overrides/` in a pull request. The next run applies it and the entry leaves the queue.

### Country ambiguous (1 new)

- wcncai4securenets-2027: country ambiguous for "Panama City" (Panama City exists in several countries)

  ```yaml
  - edition: wcncai4securenets-2027
    country:   # PA, US
    city: Panama City
  ```

### Country unknown (1 new)

- intellisys-2027: country unknown for "Mercure Amsterdam City Hotel" (no country or known city in the location)

  ```yaml
  - edition: intellisys-2027
    country:   # ?
    city: Mercure Amsterdam City Hotel
  ```

### Possible duplicate (48 new)

- AIware (openreview:ACM.org/AIware/2027/Conference) and SAFE-ML (wikicfp:204638) share only the host signal

  ```yaml
  - same: [openreview:ACM.org/AIware/2027/Conference, wikicfp:204638]
  # or, when they are different events:
  - different: [openreview:ACM.org/AIware/2027/Conference, wikicfp:204638]
  ```

- ASE (official:ase-2027) and SAFE-ML (wikicfp:204638) share only the host signal

  ```yaml
  - same: [official:ase-2027, wikicfp:204638]
  # or, when they are different events:
  - different: [official:ase-2027, wikicfp:204638]
  ```

- ASE (official:ase-2027) and SecDev (wikicfp:204811) share only the host signal

  ```yaml
  - same: [official:ase-2027, wikicfp:204811]
  # or, when they are different events:
  - different: [official:ase-2027, wikicfp:204811]
  ```

- CC (ccfddl:cc27) and SAFE-ML (wikicfp:204638) share only the host signal

  ```yaml
  - same: [ccfddl:cc27, wikicfp:204638]
  # or, when they are different events:
  - different: [ccfddl:cc27, wikicfp:204638]
  ```

- CC (ccfddl:cc27) and SecDev (wikicfp:204811) share only the host signal

  ```yaml
  - same: [ccfddl:cc27, wikicfp:204811]
  # or, when they are different events:
  - different: [ccfddl:cc27, wikicfp:204811]
  ```

- CONCAPAN (edas:35882) and IEEE SSCI (wikicfp:195447) share only the host signal

  ```yaml
  - same: [edas:35882, wikicfp:195447]
  # or, when they are different events:
  - different: [edas:35882, wikicfp:195447]
  ```

- CVC (ccfddl:cvc27) and IntelliSys (wikicfp:203996) share only the host signal

  ```yaml
  - same: [ccfddl:cvc27, wikicfp:203996]
  # or, when they are different events:
  - different: [ccfddl:cvc27, wikicfp:203996]
  ```

- CVC (official:cvc-2027) and IntelliSys (wikicfp:203996) share only the host signal

  ```yaml
  - same: [official:cvc-2027, wikicfp:203996]
  # or, when they are different events:
  - different: [official:cvc-2027, wikicfp:203996]
  ```

- EASE (ccfddl:ease27) and SAFE-ML (wikicfp:204638) share only the host signal

  ```yaml
  - same: [ccfddl:ease27, wikicfp:204638]
  # or, when they are different events:
  - different: [ccfddl:ease27, wikicfp:204638]
  ```

- EASE (ccfddl:ease27) and SecDev (wikicfp:204811) share only the host signal

  ```yaml
  - same: [ccfddl:ease27, wikicfp:204811]
  # or, when they are different events:
  - different: [ccfddl:ease27, wikicfp:204811]
  ```

- FSE (ccfddl:fse27) and SAFE-ML (wikicfp:204638) share only the host signal

  ```yaml
  - same: [ccfddl:fse27, wikicfp:204638]
  # or, when they are different events:
  - different: [ccfddl:fse27, wikicfp:204638]
  ```

- FTC (ccfddl:ftc27) and IntelliSys (wikicfp:203996) share only the host signal

  ```yaml
  - same: [ccfddl:ftc27, wikicfp:203996]
  # or, when they are different events:
  - different: [ccfddl:ftc27, wikicfp:203996]
  ```

- FTC (official:ftc-2027) and IntelliSys (wikicfp:203996) share only the host signal

  ```yaml
  - same: [official:ftc-2027, wikicfp:203996]
  # or, when they are different events:
  - different: [official:ftc-2027, wikicfp:203996]
  ```

- GECA (edas:35642) and IEEE SSCI (wikicfp:195447) share only the host signal

  ```yaml
  - same: [edas:35642, wikicfp:195447]
  # or, when they are different events:
  - different: [edas:35642, wikicfp:195447]
  ```

- HPCA (ccfddl:hpca27) and SAFE-ML (wikicfp:204638) share only the host signal

  ```yaml
  - same: [ccfddl:hpca27, wikicfp:204638]
  # or, when they are different events:
  - different: [ccfddl:hpca27, wikicfp:204638]
  ```

- HPCA (ccfddl:hpca27) and SecDev (wikicfp:204811) share only the host signal

  ```yaml
  - same: [ccfddl:hpca27, wikicfp:204811]
  # or, when they are different events:
  - different: [ccfddl:hpca27, wikicfp:204811]
  ```

- IC2S2 (openreview:IC2S2.org/2027/Conference) and ICCS (wikicfp:203964) share only the name signal

  ```yaml
  - same: [openreview:IC2S2.org/2027/Conference, wikicfp:203964]
  # or, when they are different events:
  - different: [openreview:IC2S2.org/2027/Conference, wikicfp:203964]
  ```

- ICDL (official:icdl-2027) and IEEE SSCI (wikicfp:195447) share only the host signal

  ```yaml
  - same: [official:icdl-2027, wikicfp:195447]
  # or, when they are different events:
  - different: [official:icdl-2027, wikicfp:195447]
  ```

- ICDL (openreview:IEEE.org/ICDL/2027/Conference) and IEEE SSCI (wikicfp:195447) share only the host signal

  ```yaml
  - same: [openreview:IEEE.org/ICDL/2027/Conference, wikicfp:195447]
  # or, when they are different events:
  - different: [openreview:IEEE.org/ICDL/2027/Conference, wikicfp:195447]
  ```

- ICPC (ccfddl:icpc27) and SAFE-ML (wikicfp:204638) share only the host signal

  ```yaml
  - same: [ccfddl:icpc27, wikicfp:204638]
  # or, when they are different events:
  - different: [ccfddl:icpc27, wikicfp:204638]
  ```

- ICPC (ccfddl:icpc27) and SecDev (wikicfp:204811) share only the host signal

  ```yaml
  - same: [ccfddl:icpc27, wikicfp:204811]
  # or, when they are different events:
  - different: [ccfddl:icpc27, wikicfp:204811]
  ```

- ICSE (ccfddl:icse27) and SAFE-ML (wikicfp:204638) share only the host signal

  ```yaml
  - same: [ccfddl:icse27, wikicfp:204638]
  # or, when they are different events:
  - different: [ccfddl:icse27, wikicfp:204638]
  ```

- ICSE (ccfddl:icse27) and SecDev (wikicfp:204811) share only the host signal

  ```yaml
  - same: [ccfddl:icse27, wikicfp:204811]
  # or, when they are different events:
  - different: [ccfddl:icse27, wikicfp:204811]
  ```

- ICSE-CHASE (ccfddl:icse-chase27) and SAFE-ML (wikicfp:204638) share only the host signal

  ```yaml
  - same: [ccfddl:icse-chase27, wikicfp:204638]
  # or, when they are different events:
  - different: [ccfddl:icse-chase27, wikicfp:204638]
  ```

- ICSE-CHASE (ccfddl:icse-chase27) and SecDev (wikicfp:204811) share only the host signal

  ```yaml
  - same: [ccfddl:icse-chase27, wikicfp:204811]
  # or, when they are different events:
  - different: [ccfddl:icse-chase27, wikicfp:204811]
  ```

- ICSME (ccfddl:icsme27) and SAFE-ML (wikicfp:204638) share only the host signal

  ```yaml
  - same: [ccfddl:icsme27, wikicfp:204638]
  # or, when they are different events:
  - different: [ccfddl:icsme27, wikicfp:204638]
  ```

- ICSME (ccfddl:icsme27) and SecDev (wikicfp:204811) share only the host signal

  ```yaml
  - same: [ccfddl:icsme27, wikicfp:204811]
  # or, when they are different events:
  - different: [ccfddl:icsme27, wikicfp:204811]
  ```

- ICST (ccfddl:icst2027) and SecDev (wikicfp:204811) share only the host signal

  ```yaml
  - same: [ccfddl:icst2027, wikicfp:204811]
  # or, when they are different events:
  - different: [ccfddl:icst2027, wikicfp:204811]
  ```

- IEEE/ACM CGO (ccfddl:cgo2027) and SAFE-ML (wikicfp:204638) share only the host signal

  ```yaml
  - same: [ccfddl:cgo2027, wikicfp:204638]
  # or, when they are different events:
  - different: [ccfddl:cgo2027, wikicfp:204638]
  ```

- IEEE/ACM CGO (ccfddl:cgo2027) and SecDev (wikicfp:204811) share only the host signal

  ```yaml
  - same: [ccfddl:cgo2027, wikicfp:204811]
  # or, when they are different events:
  - different: [ccfddl:cgo2027, wikicfp:204811]
  ```

- ISSRE (ccfddl:issre27) and SAFE-ML (wikicfp:204638) share only the host signal

  ```yaml
  - same: [ccfddl:issre27, wikicfp:204638]
  # or, when they are different events:
  - different: [ccfddl:issre27, wikicfp:204638]
  ```

- ISSRE (ccfddl:issre27) and SecDev (wikicfp:204811) share only the host signal

  ```yaml
  - same: [ccfddl:issre27, wikicfp:204811]
  # or, when they are different events:
  - different: [ccfddl:issre27, wikicfp:204811]
  ```

- ISSRE (official:issre-2027) and SAFE-ML (wikicfp:204638) share only the host signal

  ```yaml
  - same: [official:issre-2027, wikicfp:204638]
  # or, when they are different events:
  - different: [official:issre-2027, wikicfp:204638]
  ```

- ISSRE (official:issre-2027) and SecDev (wikicfp:204811) share only the host signal

  ```yaml
  - same: [official:issre-2027, wikicfp:204811]
  # or, when they are different events:
  - different: [official:issre-2027, wikicfp:204811]
  ```

- ISSTA (ccfddl:issta27) and SAFE-ML (wikicfp:204638) share only the host signal

  ```yaml
  - same: [ccfddl:issta27, wikicfp:204638]
  # or, when they are different events:
  - different: [ccfddl:issta27, wikicfp:204638]
  ```

- ISSTA (ccfddl:issta27) and SecDev (wikicfp:204811) share only the host signal

  ```yaml
  - same: [ccfddl:issta27, wikicfp:204811]
  # or, when they are different events:
  - different: [ccfddl:issta27, wikicfp:204811]
  ```

- MoDELS (ccfddl:models27) and SAFE-ML (wikicfp:204638) share only the host signal

  ```yaml
  - same: [ccfddl:models27, wikicfp:204638]
  # or, when they are different events:
  - different: [ccfddl:models27, wikicfp:204638]
  ```

- MoDELS (ccfddl:models27) and SecDev (wikicfp:204811) share only the host signal

  ```yaml
  - same: [ccfddl:models27, wikicfp:204811]
  # or, when they are different events:
  - different: [ccfddl:models27, wikicfp:204811]
  ```

- RE (ccfddl:re27) and SAFE-ML (wikicfp:204638) share only the host signal

  ```yaml
  - same: [ccfddl:re27, wikicfp:204638]
  # or, when they are different events:
  - different: [ccfddl:re27, wikicfp:204638]
  ```

- RE (ccfddl:re27) and SecDev (wikicfp:204811) share only the host signal

  ```yaml
  - same: [ccfddl:re27, wikicfp:204811]
  # or, when they are different events:
  - different: [ccfddl:re27, wikicfp:204811]
  ```

- SAI (ccfddl:computing27) and IntelliSys (wikicfp:203996) share only the host signal

  ```yaml
  - same: [ccfddl:computing27, wikicfp:203996]
  # or, when they are different events:
  - different: [ccfddl:computing27, wikicfp:203996]
  ```

- SAI (official:sai-2027) and IntelliSys (wikicfp:203996) share only the host signal

  ```yaml
  - same: [official:sai-2027, wikicfp:203996]
  # or, when they are different events:
  - different: [official:sai-2027, wikicfp:203996]
  ```

- SANER (ccfddl:saner2027) and SAFE-ML (wikicfp:204638) share only the host signal

  ```yaml
  - same: [ccfddl:saner2027, wikicfp:204638]
  # or, when they are different events:
  - different: [ccfddl:saner2027, wikicfp:204638]
  ```

- SANER (ccfddl:saner2027) and SecDev (wikicfp:204811) share only the host signal

  ```yaml
  - same: [ccfddl:saner2027, wikicfp:204811]
  # or, when they are different events:
  - different: [ccfddl:saner2027, wikicfp:204811]
  ```

- VMCAI (ccfddl:vmcai27) and SAFE-ML (wikicfp:204638) share only the host signal

  ```yaml
  - same: [ccfddl:vmcai27, wikicfp:204638]
  # or, when they are different events:
  - different: [ccfddl:vmcai27, wikicfp:204638]
  ```

- VMCAI (ccfddl:vmcai27) and SecDev (wikicfp:204811) share only the host signal

  ```yaml
  - same: [ccfddl:vmcai27, wikicfp:204811]
  # or, when they are different events:
  - different: [ccfddl:vmcai27, wikicfp:204811]
  ```

- VMCAI (official:vmcai-2027) and SAFE-ML (wikicfp:204638) share only the host signal

  ```yaml
  - same: [official:vmcai-2027, wikicfp:204638]
  # or, when they are different events:
  - different: [official:vmcai-2027, wikicfp:204638]
  ```

- VMCAI (official:vmcai-2027) and SecDev (wikicfp:204811) share only the host signal

  ```yaml
  - same: [official:vmcai-2027, wikicfp:204811]
  # or, when they are different events:
  - different: [official:vmcai-2027, wikicfp:204811]
  ```

### Publisher ambiguous (1 new)

- cgo-2026: several publishers named in "IEEE/ACM International Symposium on Code Generation and Optimization (CGO) – R2"

  ```yaml
  - edition: cgo-2026
    publisher: IEEE
  ```

### Source topic unmapped (137 new)

- Source topic "1. multi-agent systems" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "1. multi-agent systems": []
  ```

- Source topic "3d interaction" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "3d interaction": []
  ```

- Source topic "DLT" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "DLT": []
  ```

- Source topic "RFID" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "RFID": []
  ```

- Source topic "XAI" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "XAI": []
  ```

- Source topic "adversarial machine learning" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "adversarial machine learning": []
  ```

- Source topic "agentic ai" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "agentic ai": []
  ```

- Source topic "ai governance" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "ai governance": []
  ```

- Source topic "ai security" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "ai security": []
  ```

- Source topic "ai/ml-based secure development" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "ai/ml-based secure development": []
  ```

- Source topic "antennas" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "antennas": []
  ```

- Source topic "applied mathematics" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "applied mathematics": []
  ```

- Source topic "artificial life" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "artificial life": []
  ```

- Source topic "augmented reality" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "augmented reality": []
  ```

- Source topic "autonomous driving" has no mapping (2 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "autonomous driving": []
  ```

- Source topic "big data analytics" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "big data analytics": []
  ```

- Source topic "business process management" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "business process management": []
  ```

- Source topic "business strategy" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "business strategy": []
  ```

- Source topic "circular economy" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "circular economy": []
  ```

- Source topic "communication technologies" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "communication technologies": []
  ```

- Source topic "complex systems" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "complex systems": []
  ```

- Source topic "computation" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "computation": []
  ```

- Source topic "computational imaging" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "computational imaging": []
  ```

- Source topic "computational science" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "computational science": []
  ```

- Source topic "computer applications" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "computer applications": []
  ```

- Source topic "computing systems" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "computing systems": []
  ```

- Source topic "critical infrastructure" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "critical infrastructure": []
  ```

- Source topic "cultural heritage" has no mapping (2 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "cultural heritage": []
  ```

- Source topic "cyber attack" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "cyber attack": []
  ```

### Topics unknown (1 new)

…and 109 more new entries in `data/review/queue.json`.

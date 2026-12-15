Updated 2026-12-15T19:46:54Z.

**939** entries in the queue, **113** new since the last run. The full list is in `data/review/queue.json`.

To fix an entry, add its YAML block to a file in `data/overrides/` in a pull request. The next run applies it and the entry leaves the queue.

### Country unknown (1 new)

- itcs-2027: country unknown for "" (no location given)

  ```yaml
  - edition: itcs-2027
    country:   # ?
    city: 
  ```

### Possible duplicate (3 new)

- CVPath-Vision4Neuro at WACV (openreview:thecvf.com/WACV/2027/Workshop/CVPath-Vision4Neuro) and CVPath+Vision4Neuro@WACV (wikicfp:203051) share only the host signal

  ```yaml
  - same: [openreview:thecvf.com/WACV/2027/Workshop/CVPath-Vision4Neuro, wikicfp:203051]
  # or, when they are different events:
  - different: [openreview:thecvf.com/WACV/2027/Workshop/CVPath-Vision4Neuro, wikicfp:203051]
  ```

- SDM (ccfddl:sdm2026) and ALENEX (wikicfp:201259) share only the host signal

  ```yaml
  - same: [ccfddl:sdm2026, wikicfp:201259]
  # or, when they are different events:
  - different: [ccfddl:sdm2026, wikicfp:201259]
  ```

- WAFL (openreview:WAFL/2027/Conference) and STACS (wikicfp:201264) share only the host signal

  ```yaml
  - same: [openreview:WAFL/2027/Conference, wikicfp:201264]
  # or, when they are different events:
  - different: [openreview:WAFL/2027/Conference, wikicfp:201264]
  ```

### Publisher ambiguous (1 new)

- acmcgo-2026: several publishers named in "The International Symposium on Code Generation and Optimization"

  ```yaml
  - edition: acmcgo-2026
    publisher: IEEE
  ```

### Source topic unmapped (108 new)

- Source topic "5GA" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "5GA": []
  ```

- Source topic "6G" has no mapping (7 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "6G": []
  ```

- Source topic "AI/ML" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "AI/ML": []
  ```

- Source topic "ARTIFICIAL INTELLIGENCE MODELS" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "ARTIFICIAL INTELLIGENCE MODELS": []
  ```

- Source topic "B5G/6G" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "B5G/6G": []
  ```

- Source topic "OSINT" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "OSINT": []
  ```

- Source topic "ai / machine learning" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "ai / machine learning": []
  ```

- Source topic "ai applications" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "ai applications": []
  ```

- Source topic "ai technologies" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "ai technologies": []
  ```

- Source topic "ai/ml in networking" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "ai/ml in networking": []
  ```

- Source topic "aiot" has no mapping (2 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "aiot": []
  ```

- Source topic "algorithm design" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "algorithm design": []
  ```

- Source topic "anomaly detection" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "anomaly detection": []
  ```

- Source topic "architecture" has no mapping (2 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "architecture": []
  ```

- Source topic "art" has no mapping (2 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "art": []
  ```

- Source topic "artificial intelligent" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "artificial intelligent": []
  ```

- Source topic "artificiel intelligence" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "artificiel intelligence": []
  ```

- Source topic "arts" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "arts": []
  ```

- Source topic "attack path management" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "attack path management": []
  ```

- Source topic "audio" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "audio": []
  ```

- Source topic "automata, logic, semantics" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "automata, logic, semantics": []
  ```

- Source topic "automobile" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "automobile": []
  ```

- Source topic "autonomous networks" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "autonomous networks": []
  ```

- Source topic "autonomous systems" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "autonomous systems": []
  ```

- Source topic "biomedical imaging" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "biomedical imaging": []
  ```

- Source topic "cloud native security" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "cloud native security": []
  ```

- Source topic "cloud/edge computing" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "cloud/edge computing": []
  ```

- Source topic "cognitive radio" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "cognitive radio": []
  ```

- Source topic "cognitive science" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "cognitive science": []
  ```

- Source topic "communication protocols" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "communication protocols": []
  ```

- Source topic "compilation" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "compilation": []
  ```

- Source topic "complexity" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "complexity": []
  ```

- Source topic "compter science" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "compter science": []
  ```

- Source topic "computational technology" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "computational technology": []
  ```

- Source topic "computers" has no mapping (3 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "computers": []
  ```

- Source topic "cross-modal learning" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "cross-modal learning": []
  ```

- Source topic "culture" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "culture": []
  ```

- Source topic "cyber threat intelligence" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "cyber threat intelligence": []
  ```

- Source topic "data structures and complexity" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "data structures and complexity": []
  ```

- Source topic "data-driven diagnosis" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "data-driven diagnosis": []
  ```

- Source topic "defensive security" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "defensive security": []
  ```

- Source topic "digital child protection" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "digital child protection": []
  ```

- Source topic "digital governance" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "digital governance": []
  ```

- Source topic "digital image processing" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "digital image processing": []
  ```

- Source topic "drones" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "drones": []
  ```

- Source topic "e-health" has no mapping (4 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "e-health": []
  ```

- Source topic "edge-cloud continuum" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "edge-cloud continuum": []
  ```

- Source topic "electromagnetics" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "electromagnetics": []
  ```

- Source topic "embedded ai" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "embedded ai": []
  ```

- Source topic "embedded networks" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "embedded networks": []
  ```

- Source topic "emerging technologies" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "emerging technologies": []
  ```

- Source topic "emerging technologies, applica" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "emerging technologies, applica": []
  ```

- Source topic "explainable ai" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "explainable ai": []
  ```

- Source topic "fault tolerance" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "fault tolerance": []
  ```

- Source topic "fiber optics" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "fiber optics": []
  ```

- Source topic "green networking" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "green networking": []
  ```

- Source topic "image forensics" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "image forensics": []
  ```

- Source topic "industry 6.0" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "industry 6.0": []
  ```

- Source topic "information retrieval" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "information retrieval": []
  ```

- Source topic "intelligence" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "intelligence": []
  ```

- Source topic "intelligent automation systems" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "intelligent automation systems": []
  ```

- Source topic "intelligent sensors" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "intelligent sensors": []
  ```

- Source topic "intelligent system" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "intelligent system": []
  ```

- Source topic "knowledge discovery" has no mapping (2 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "knowledge discovery": []
  ```

- Source topic "large neural models" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "large neural models": []
  ```

- Source topic "law" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "law": []
  ```

- Source topic "low altitude technology" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "low altitude technology": []
  ```

- Source topic "machine learning & deep learni" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "machine learning & deep learni": []
  ```

- Source topic "machine vision" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "machine vision": []
  ```

- Source topic "marine" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "marine": []
  ```

- Source topic "microwave" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "microwave": []
  ```

- Source topic "mobile networks" has no mapping (2 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "mobile networks": []
  ```

- Source topic "multimodal ai" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "multimodal ai": []
  ```

- Source topic "multimodal learning" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "multimodal learning": []
  ```

- Source topic "multimodal" has no mapping (1 editions)

  ```yaml
  # data/taxonomy/source_topic_map.yaml
  "multimodal": []
  ```

…and 33 more new entries in `data/review/queue.json`.

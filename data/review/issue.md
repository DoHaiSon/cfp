Updated 2026-12-15T20:31:34Z.

**1246** entries in the queue, **33** new since the last run. The full list is in `data/review/queue.json`.

To fix an entry, add its YAML block to a file in `data/overrides/` in a pull request. The next run applies it and the entry leaves the queue.

### Country ambiguous (1 new)

- wimlneurips-2026: country ambiguous for "Sydney, Paris, Atlanta" (the location names cities in more than one country)

  ```yaml
  - edition: wimlneurips-2026
    country:   # AU, FR, US
    city: Sydney
  ```

### Country unknown (6 new)

- efficientreasoning-2026: country unknown for "" (no location given)

  ```yaml
  - edition: efficientreasoning-2026
    country:   # ?
    city: 
  ```

- gebnlp-2026: country unknown for "" (no location given)

  ```yaml
  - edition: gebnlp-2026
    country:   # ?
    city: 
  ```

- pnu-2026: country unknown for "" (no location given)

  ```yaml
  - edition: pnu-2026
    country:   # ?
    city: 
  ```

- poleval-2027: country unknown for "TBA" (no location given)

  ```yaml
  - edition: poleval-2027
    country:   # ?
    city: 
  ```

- socalnlp-2026: country unknown for "USC" (no country or known city in the location (homepage domain suggests IO, not used alone))

  ```yaml
  - edition: socalnlp-2026
    country:   # IO
    city: USC
  ```

- tau-2026: country unknown for "" (no location given)

  ```yaml
  - edition: tau-2026
    country:   # ?
    city: 
  ```

### Event dates dropped (1 new)

- tau-2026: no plausible event dates for 2026 (openreview:tau.ac.il/TAU/2026/Horvathfest 2027-01-01..2027-01-01 (wrong_year))

  ```yaml
  - edition: tau-2026
    start:   # YYYY-MM-DD
    end: 
  ```

### Possible duplicate (2 new)

- ECCV (aideadlines:eccv26) and ECCV (openreview:thecvf.com/ECCV/2026/Challenge/SHOW3D) share only the acronym_year signal

  ```yaml
  - same: [aideadlines:eccv26, openreview:thecvf.com/ECCV/2026/Challenge/SHOW3D]
  # or, when they are different events:
  - different: [aideadlines:eccv26, openreview:thecvf.com/ECCV/2026/Challenge/SHOW3D]
  ```

- ECCV (ccfddl:eccv26) and ECCV (openreview:thecvf.com/ECCV/2026/Challenge/SHOW3D) share only the acronym_year signal

  ```yaml
  - same: [ccfddl:eccv26, openreview:thecvf.com/ECCV/2026/Challenge/SHOW3D]
  # or, when they are different events:
  - different: [ccfddl:eccv26, openreview:thecvf.com/ECCV/2026/Challenge/SHOW3D]
  ```

### Rank ambiguous (3 new)

- ECCV (eccv-20c7) in ICORE2026, CORE2023, CORE2021, CORE2020, CORE2018, CORE2017, CORE2014, CORE2013, CORE2008, ERA2010: the acronym matches but the titles are very different

  ```yaml
  - series: eccv-20c7
    ranking:
      ICORE2026: {acronym: "ECCV", title: "European Conference on Computer Vision"}
      # or: none
      CORE2023: {acronym: "ECCV", title: "European Conference on Computer Vision"}
      # or: none
      CORE2021: {acronym: "ECCV", title: "European Conference on Computer Vision"}
      # or: none
      CORE2020: {acronym: "ECCV", title: "European Conference on Computer Vision"}
      # or: none
      CORE2018: {acronym: "ECCV", title: "European Conference on Computer Vision"}
      # or: none
      CORE2017: {acronym: "ECCV", title: "European Conference on Computer Vision"}
      # or: none
      CORE2014: {acronym: "ECCV", title: "European Conference on Computer Vision"}
      # or: none
      CORE2013: {acronym: "ECCV", title: "European Conference on Computer Vision"}
      # or: none
      CORE2008: {acronym: "ECCV", title: "European Conference on Computer Vision"}
      # or: none
      ERA2010: {acronym: "ECCV", title: "European Conference on Computer Vision"}
      # or: none
  ```

- IMS (ims) in CORE2018, CORE2017, CORE2014, CORE2013, ERA2010: the acronym matches but the titles are very different

  ```yaml
  - series: ims
    ranking:
      CORE2018: {acronym: "IMS", title: "International Conference on Advanced Information Management"}
      # or: none
      CORE2017: {acronym: "IMS", title: "International Conference on Advanced Information Management"}
      # or: none
      CORE2014: {acronym: "IMS", title: "International Conference on Advanced Information Management"}
      # or: none
      CORE2013: {acronym: "IMS", title: "International Conference on Advanced Information Management"}
      # or: none
      ERA2010: {acronym: "IMS", title: "International Conference on Advanced Information Management"}
      # or: none
  ```

- WASP (wasp) in ERA2010: the acronym matches but the titles are very different

  ```yaml
  - series: wasp
    ranking:
      ERA2010: {acronym: "WASP", title: "Workshop on Application Specific Processors"}
      # or: none
  ```

### Topics unknown (20 new)

- agentevalsci-2026: no topic for "Agent Evaluation Science Symposium 2026"

  ```yaml
  - edition: agentevalsci-2026
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- arabicnlp-c531-2026: no topic for "Daleel 2026: Arabic Argumentative Discourse Mining Shared Task"

  ```yaml
  - edition: arabicnlp-c531-2026
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- arrsi-2026: no topic for "First Workshop on Autonomous Research and Recursive Self-Improvement (ARRSI 2026)"

  ```yaml
  - edition: arrsi-2026
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- automl-2026: no topic for "AutoML 2026 ABCD Track"

  ```yaml
  - edition: automl-2026
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- eccv-20c7-2026: no topic for "SHOW3D Challenge at Observing and Acting as Dexterous Hands"

  ```yaml
  - edition: eccv-20c7-2026
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- ihm-2026: no topic for "Travaux en cours de la 37ème conférence internationale francophone sur l'Interaction Humain-Machine"

  ```yaml
  - edition: ihm-2026
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- imps-2027: no topic for "Proceedings of the 91st Annual Meeting of the Psychometric Society, Seoul, South Korea, 2026"

  ```yaml
  - edition: imps-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- multilll-2026: no topic for "AACL-IJCNLP 2026 Workshop Multi-LLL"

  ```yaml
  - edition: multilll-2026
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- norsk-2026: no topic for "Norsk Språkteknologikonferanse 2026 – NorSK 1"

  ```yaml
  - edition: norsk-2026
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- poleval-2027: no topic for "PolEval 2026 Workshop"

  ```yaml
  - edition: poleval-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- sois-2026: no topic for "Summer of Independent Scholarship, Ronin Institute"

  ```yaml
  - edition: sois-2026
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- sspp-2026: no topic for "Smiles School Projects Proceedings 2026"

  ```yaml
  - edition: sspp-2026
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- sumac-2026: no topic for "The 8th workshop on analySis, Understanding and proMotion of heritAge Contents"

  ```yaml
  - edition: sumac-2026
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- taasp-2026: no topic for "Ninth Workshop on Trends and Applications of Answer Set Programming"

  ```yaml
  - edition: taasp-2026
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- tau-2026: no topic for "Papers in honor of Julia Horvath"

  ```yaml
  - edition: tau-2026
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- ucberkeley-2026: no topic for "New Directions in Analyzing Text as Data 2026"

  ```yaml
  - edition: ucberkeley-2026
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- ufms-2026: no topic for "Workshop de Pesquisa da Pós-Graduação da FACOM 2026"

  ```yaml
  - edition: ufms-2026
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- unicornsummit-2026: no topic for "Unicorn Summit - South America"

  ```yaml
  - edition: unicornsummit-2026
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- wat-2026: no topic for "The 13th Workshop on Asian Translation"

  ```yaml
  - edition: wat-2026
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- ysda-2026: no topic for "AI4Science YSDA 2026"

  ```yaml
  - edition: ysda-2026
    topics: []   # ids from data/taxonomy/topics.yaml
  ```


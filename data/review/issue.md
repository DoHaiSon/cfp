Updated 2026-12-16T13:17:16Z.

**885** entries in the queue, **22** new since the last run. The full list is in `data/review/queue.json`.

To fix an entry, add its YAML block to a file in `data/overrides/` in a pull request. The next run applies it and the entry leaves the queue.

### Country ambiguous (1 new)

- globalsouthai-2026: country ambiguous for "Sydney, Australia and Paris, France" (the location names more than one country)

  ```yaml
  - edition: globalsouthai-2026
    country:   # AU, FR
    city: Sydney
  ```

### Country unknown (8 new)

- fasal-2027: country unknown for "UMass Amherst" (no country or known city in the location)

  ```yaml
  - edition: fasal-2027
    country:   # ?
    city: UMass Amherst
  ```

- fllmptneurips-2026: country unknown for "NeurIPS Paris 2026" (no country or known city in the location)

  ```yaml
  - edition: fllmptneurips-2026
    country:   # ?
    city: NeurIPS Paris 2026
  ```

- fods-2027: country unknown for "University of Konstanz" (no country or known city in the location (homepage domain suggests IO, not used alone))

  ```yaml
  - edition: fods-2027
    country:   # IO
    city: University of Konstanz
  ```

- jdse-2026: country unknown for "Bâtiment Henri Moissan, Université Paris-Saclay" (no country or known city in the location (homepage domain suggests IO, not used alone))

  ```yaml
  - edition: jdse-2026
    country:   # IO
    city: Bâtiment Henri Moissan
  ```

- jita-2026: country unknown for "Université Paris-Saclay" (no country or known city in the location (homepage domain suggests FR, not used alone))

  ```yaml
  - edition: jita-2026
    country:   # FR
    city: Université Paris-Saclay
  ```

- jsys-2026: country unknown for "" (no location given)

  ```yaml
  - edition: jsys-2026
    country:   # ?
    city: 
  ```

- jwoc-2026: country unknown for "Télécom Paris" (no country or known city in the location (homepage domain suggests FR, not used alone))

  ```yaml
  - edition: jwoc-2026
    country:   # FR
    city: Télécom Paris
  ```

- pwms-2026: country unknown for "" (no location given)

  ```yaml
  - edition: pwms-2026
    country:   # ?
    city: 
  ```

### Possible duplicate (2 new)

- FAST (ccfddl:fast26) and FAST (openreview:NeurIPS.cc/2026/Workshop/FAST) share only the acronym_year signal

  ```yaml
  - same: [ccfddl:fast26, openreview:NeurIPS.cc/2026/Workshop/FAST]
  # or, when they are different events:
  - different: [ccfddl:fast26, openreview:NeurIPS.cc/2026/Workshop/FAST]
  ```

- MathAI (aideadlines:mathai26) and MATH-AI (openreview:NeurIPS.cc/2026/Workshop/MATH-AI) share only the acronym_year signal

  ```yaml
  - same: [aideadlines:mathai26, openreview:NeurIPS.cc/2026/Workshop/MATH-AI]
  # or, when they are different events:
  - different: [aideadlines:mathai26, openreview:NeurIPS.cc/2026/Workshop/MATH-AI]
  ```

### Rank ambiguous (3 new)

- FAST (fast-df52) in ICORE2026, CORE2023, CORE2021, CORE2020, CORE2018, CORE2017, CORE2014, CORE2013, ERA2010: the acronym matches but the titles are very different

  ```yaml
  - series: fast-df52
    ranking:
      ICORE2026: {acronym: "FAST", title: "Conference on File and Storage Technologies"}
      # or: none
      CORE2023: {acronym: "FAST", title: "Conference on File and Storage Technologies"}
      # or: none
      CORE2021: {acronym: "FAST", title: "Conference on File and Storage Technologies"}
      # or: none
      CORE2020: {acronym: "FAST", title: "Conference on File and Storage Technologies"}
      # or: none
      CORE2018: {acronym: "FAST", title: "Conference on File and Storage Technologies"}
      # or: none
      CORE2017: {acronym: "FAST", title: "Conference on File and Storage Technologies"}
      # or: none
      CORE2014: {acronym: "FAST", title: "Conference on File and Storage Technologies"}
      # or: none
      CORE2013: {acronym: "FAST", title: "Conference on File and Storage Technologies"}
      # or: none
      ERA2010: {acronym: "FAST", title: "Conference on File and Storage Technologies"}
      # or: none
  ```

- HAI (hai) in ICORE2026, CORE2023, CORE2021, CORE2020, CORE2018, CORE2017, CORE2014, CORE2013, ERA2010: the acronym matches but the titles are very different

  ```yaml
  - series: hai
    ranking:
      ICORE2026: {acronym: "HAI", title: "Human-Agent Interaction"}
      # or: none
      CORE2023: {acronym: "HAI", title: "Human-Agent Interaction"}
      # or: none
      CORE2021: {acronym: "HAI", title: "Human-Agent Interaction"}
      # or: none
      CORE2020: {acronym: "HAI", title: "Human-Agent Interaction"}
      # or: none
      CORE2018: {acronym: "HAI", title: "International Workshop on Human Aspects in Ambient Intelligence: Agent Technology, Human-Oriented Knowledge and Applications"}
      # or {acronym: "HAI", title: "Human-Agent Interaction"}
      # or: none
      CORE2017: {acronym: "HAI", title: "International Workshop on Human Aspects in Ambient Intelligence: Agent Technology, Human-Oriented Knowledge and Applications"}
      # or: none
      CORE2014: {acronym: "HAI", title: "International Workshop on Human Aspects in Ambient Intelligence: Agent Technology, Human-Oriented Knowledge and Applications"}
      # or: none
      CORE2013: {acronym: "HAI", title: "International Workshop on Human Aspects in Ambient Intelligence: Agent Technology, Human-Oriented Knowledge and Applications"}
      # or: none
      ERA2010: {acronym: "HAI", title: "International Workshop on Human Aspects in Ambient Intelligence: Agent Technology, Human-Oriented Knowledge and Applications"}
      # or: none
  ```

- IEEE Humanoids (humanoids) in ERA2010: the acronym matches but the titles are very different

  ```yaml
  - series: humanoids
    ranking:
      ERA2010: {acronym: "Humanoids", title: "IEEE-RAS International Conference on Humanoid Robots"}
      # or: none
  ```

### Topics unknown (7 new)

- cied-2026: no topic for "4to. Congreso Internacional de Educación Digital"

  ```yaml
  - edition: cied-2026
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- faimibridgeepimi-2026: no topic for "Joint FAIMI, BRIDGE, and EPIMI Workshop at MICCAI 2026"

  ```yaml
  - edition: faimibridgeepimi-2026
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- jita-2026: no topic for "Junior conference on Informatics: Theory and Applications"

  ```yaml
  - edition: jita-2026
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- jsys-2026: no topic for "Journal of Systems Research (Artifact) - August 2026"

  ```yaml
  - edition: jsys-2026
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- lift2-2026: no topic for "Journées d'études 2026 du réseau thématique LIFT2"

  ```yaml
  - edition: lift2-2026
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- mobiuk-2026: no topic for "Eighth UK Mobile, Wearable and Ubiquitous Systems Research Symposium"

  ```yaml
  - edition: mobiuk-2026
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- odin-2026: no topic for "MICCAI ODIN 2026 Workshop – Challenge Papers Track"

  ```yaml
  - edition: odin-2026
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

### Unparsed record (1 new)

- openreview:SFU.ca/Spring_2027/CMPT105W: no acronym in the record (Social Issues and Communication Strategies in Computing Science: Course Project)

  ```yaml
  - edition: openreview:SFU.ca/Spring_2027/CMPT105W
    acronym: 
    year: 
  ```


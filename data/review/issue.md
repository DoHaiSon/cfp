Updated 2026-12-17T08:10:46Z.

> [!WARNING]
> Quality limits crossed: Editions joined to a ranking (series listed in ICORE only) (94.6%)

**1162** entries in the queue, **119** new since the last run. The full list is in `data/review/queue.json`.

To fix an entry, add its YAML block to a file in `data/overrides/` in a pull request. The next run applies it and the entry leaves the queue.

### Country unknown (4 new)

- adma-2027: country unknown for "to be updated" (no country or known city in the location)

  ```yaml
  - edition: adma-2027
    country:   # ?
    city: to be updated
  ```

- cfeee-2027: country unknown for "to be updated" (no country or known city in the location)

  ```yaml
  - edition: cfeee-2027
    country:   # ?
    city: to be updated
  ```

- ficc-2027: country unknown for "to be updated" (no country or known city in the location)

  ```yaml
  - edition: ficc-2027
    country:   # ?
    city: to be updated
  ```

- i3d-2027: country unknown for "to be updated" (no country or known city in the location)

  ```yaml
  - edition: i3d-2027
    country:   # ?
    city: to be updated
  ```

### Possible duplicate (2 new)

- AAME (conferencepartner:4385-2027) and AAME (official:aame-2027) share only the acronym_year signal

  ```yaml
  - same: [conferencepartner:4385-2027, official:aame-2027]
  # or, when they are different events:
  - different: [conferencepartner:4385-2027, official:aame-2027]
  ```

- AAME (conferencepartner:4385-2027) and AAME (wikicfp:201225) share only the acronym_year signal

  ```yaml
  - same: [conferencepartner:4385-2027, wikicfp:201225]
  # or, when they are different events:
  - different: [conferencepartner:4385-2027, wikicfp:201225]
  ```

### Publisher ambiguous (1 new)

- memocode-2027: several publishers named in "ACM-IEEE International Symposium on Formal Methods and Models for System Design"

  ```yaml
  - edition: memocode-2027
    publisher: IEEE
  ```

### Rank ambiguous (6 new)

- COORDINATION (coordination) in MSAR2014: two rows are almost equally close

  ```yaml
  - series: coordination
    ranking:
      MSAR2014: {acronym: "COORDINATION", title: "Coordination Models and Languages"}
      # or {acronym: "COORDINATION", title: "Coordination Models and Languages"}
      # or: none
  ```

- ECRTS (ecrts) in MSAR2014: several rows share the acronym and no title is close enough

  ```yaml
  - series: ecrts
    ranking:
      MSAR2014: {acronym: "ECRTS", title: "Euromicro Conference on Real-Time Systems"}
      # or {acronym: "ECRTS", title: "Euromicro Conference on Real-Time Systems"}
      # or: none
  ```

- EUSFLAT (eusflat) in MSAR2014: two rows are almost equally close

  ```yaml
  - series: eusflat
    ranking:
      MSAR2014: {acronym: "EUSFLAT", title: "European Society for Fuzzy Logic and Technology"}
      # or {acronym: "EUSFLAT", title: "European Society for Fuzzy Logic and Technology"}
      # or {acronym: "EUSFLAT", title: "European Society for Fuzzy Logic and Technology"}
      # or: none
  ```

- ISSAC (issac) in MSAR2014: two rows are almost equally close

  ```yaml
  - series: issac
    ranking:
      MSAR2014: {acronym: "ISSAC", title: "International Symposium on Symbolic and Algebraic Computation"}
      # or {acronym: "ISSAC", title: "International Symposium on Symbolic and Algebraic Computation"}
      # or: none
  ```

- WEBIST (webist) in MSAR2014: two rows are almost equally close

  ```yaml
  - series: webist
    ranking:
      MSAR2014: {acronym: "WEBIST", title: "Web Information Systems and Technologies"}
      # or {acronym: "WEBIST", title: "International Conference on Web Information Systems and Technologies"}
      # or: none
  ```

- XP (xp) in CORE2018, CORE2017, CORE2014, CORE2013, ERA2010: two rows are almost equally close

  ```yaml
  - series: xp
    ranking:
      CORE2018: {acronym: "XP", title: "Conference on Agile Software Development"}
      # or {acronym: "XP", title: "International Conference on Agile Software Development (chnaged in 2010, was International Conference on extreme Programming and Flexible Processes in Software Engineering)"}
      # or: none
      CORE2017: {acronym: "XP", title: "Conference on Agile Software Development"}
      # or {acronym: "XP", title: "International Conference on Agile Software Development (chnaged in 2010, was International Conference on extreme Programming and Flexible Processes in Software Engineering)"}
      # or: none
      CORE2014: {acronym: "XP", title: "Conference on Agile Software Development"}
      # or {acronym: "XP", title: "International Conference on Agile Software Development (chnaged in 2010, was International Conference on extreme Programming and Flexible Processes in Software Engineering)"}
      # or: none
      CORE2013: {acronym: "XP", title: "Conference on Agile Software Development"}
      # or {acronym: "XP", title: "International Conference on Agile Software Development (chnaged in 2010, was International Conference on extreme Programming and Flexible Processes in Software Engineering)"}
      # or: none
      ERA2010: {acronym: "XP", title: "Conference on Agile Software Development"}
      # or {acronym: "XP", title: "International Conference on Agile Software Development (chnaged in 2010, was International Conference on extreme Programming and Flexible Processes in Software Engineering)"}
      # or: none
  ```

### Topics unknown (106 new)

- abz-2027: no topic for "International Conference on Rigorous State-Based Methods"

  ```yaml
  - edition: abz-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- acess-2027: no topic for "International Conference on Advanced Civil Engineering and Smart Structures"

  ```yaml
  - edition: acess-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- acit-2027: no topic for "International Conference on Advanced Computer Information Technologies"

  ```yaml
  - edition: acit-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- amtme-2027: no topic for "International Conference on Advanced Manufacturing Technology and Materials Engineering"

  ```yaml
  - edition: amtme-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- atigb-2027: no topic for "International Conference on Applying New Technology in Green Buildings"

  ```yaml
  - edition: atigb-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- biosensors-2027: no topic for "IEEE BioSensors Conference"

  ```yaml
  - edition: biosensors-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- ccseit-2027: no topic for "International Conference on Computer Science, Engineering and Information Technology"

  ```yaml
  - edition: ccseit-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- ceac-2027: no topic for "International Civil Engineering and Architecture Conference"

  ```yaml
  - edition: ceac-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- cguodishacon-2027: no topic for "C. V. Raman Global University International Conference on Emerging Computing and Engineering Technologies"

  ```yaml
  - edition: cguodishacon-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- cobem-2027: no topic for "International Congress of Mechanical Engineering"

  ```yaml
  - edition: cobem-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- coit-2027: no topic for "International Conference on Computing and Information Technology"

  ```yaml
  - edition: coit-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- coolchips-2027: no topic for "IEEE Symposium on Low-Power and High-Speed Chips and Systems"

  ```yaml
  - edition: coolchips-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- coudp-2027: no topic for "International Conference on Urban Design and Planning"

  ```yaml
  - edition: coudp-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- csita-2027: no topic for "International Conference on Computer Science, Information Technology and Applications"

  ```yaml
  - edition: csita-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- dapps-2027: no topic for "IEEE International Conference on Decentralized Applications and Infrastructures"

  ```yaml
  - edition: dapps-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- debs-2027: no topic for "ACM International Conference on Distributed and Event‐Based Systems"

  ```yaml
  - edition: debs-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- deon-2027: no topic for "International Conference on Deontic Logic and Normative Systems"

  ```yaml
  - edition: deon-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- digitas-2027: no topic for "International Conference on Digitalization and Smart Solutions"

  ```yaml
  - edition: digitas-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- dmii-2027: no topic for "International Conference on Digital Manufacturing and Industrial Intelligence"

  ```yaml
  - edition: dmii-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- dsm-2027: no topic for "International Dependency and Structure Modelling Conference"

  ```yaml
  - edition: dsm-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- ecgbl-2027: no topic for "European Conference on Game Based Learning"

  ```yaml
  - edition: ecgbl-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- eit-2027: no topic for "International Conference on Electro/Information Technology"

  ```yaml
  - edition: eit-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- esref-2027: no topic for "European Symposium on Reliability of Electron Devices, Failure Physics and Analysis"

  ```yaml
  - edition: esref-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- ests-2027: no topic for "IEEE Electric Ship Technologies Symposium"

  ```yaml
  - edition: ests-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- ethics-2027: no topic for "IEEE International Symposium on Ethics in Engineering, Science, and Technology"

  ```yaml
  - edition: ethics-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- ficc-2027: no topic for "Future of Information and Computing Conference"

  ```yaml
  - edition: ficc-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- fmat-2027: no topic for "International Conference on Functional Materials and Applied Technologies"

  ```yaml
  - edition: fmat-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- i4cs-2027: no topic for "International Conference on Innovations for Community Services"

  ```yaml
  - edition: i4cs-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- icace-2027: no topic for "International Conference on Architecture and Civil Engineering"

  ```yaml
  - edition: icace-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- icacm-2027: no topic for "International Conference on Advanced Composite Materials"

  ```yaml
  - edition: icacm-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- icacte-2027: no topic for "International Conference on Advanced Computer Theory and Engineering"

  ```yaml
  - edition: icacte-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- icapm-2027: no topic for "International Conference on Applied Physics and Mathematics"

  ```yaml
  - edition: icapm-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- icaset-2027: no topic for "International Conference on Advanced Systems and Emergent Technologies"

  ```yaml
  - edition: icaset-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- icast-2027: no topic for "International Conference on Advanced Science and Technology"

  ```yaml
  - edition: icast-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- icbsbt-2027: no topic for "International Conference on Bio-Science and Bio-Technology"

  ```yaml
  - edition: icbsbt-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- iccait-2027: no topic for "International Conference on Computer Application and Information Technology"

  ```yaml
  - edition: iccait-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- iccbe-2027: no topic for "International Conference on Computation, Big-Data and Engineering"

  ```yaml
  - edition: iccbe-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- iccc-2027: no topic for "International Conference on Computational Creativity"

  ```yaml
  - edition: iccc-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- icccs-a298-2027: no topic for "International Conference on Computer and Computing Science"

  ```yaml
  - edition: icccs-a298-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- iccea-2027: no topic for "International Conference on Computer Engineering and Application"

  ```yaml
  - edition: iccea-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- iccet-5451-2027: no topic for "International Conference on Contemporary Engineering and Technology"

  ```yaml
  - edition: iccet-5451-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- iccgi-2027: no topic for "International Multi-Conference on Computing in the Global Information Technology"

  ```yaml
  - edition: iccgi-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- iccoe-2027: no topic for "International Conference on Coastal and Ocean Engineering"

  ```yaml
  - edition: iccoe-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- iccta-a518-2027: no topic for "International Conference on Computer Technology Applications"

  ```yaml
  - edition: iccta-a518-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- icctac-2027: no topic for "International Conference on Current Trends in Advanced Computing"

  ```yaml
  - edition: icctac-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- icctech-2027: no topic for "International Conference on Computer Technologies"

  ```yaml
  - edition: icctech-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- icdca-2027: no topic for "International Conference on Digital Contents and Applications"

  ```yaml
  - edition: icdca-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- icds-2027: no topic for "International Conference on Digital Society"

  ```yaml
  - edition: icds-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- icecer-2027: no topic for "International Conference on Electrical and Computer Engineering Researches"

  ```yaml
  - edition: icecer-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- iceim-2027: no topic for "International Conference on Engineering and Innovative Materials"

  ```yaml
  - edition: iceim-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- icfgit-2027: no topic for "International Conference on Future Generation Information Technology"

  ```yaml
  - edition: icfgit-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- icfmce-2027: no topic for "International Conference on Functional Materials and Chemical Engineering"

  ```yaml
  - edition: icfmce-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- icgcet-2027: no topic for "International Conference on Green Computing and Engineering Technologies"

  ```yaml
  - edition: icgcet-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- icgst-2027: no topic for "International Conference on Green and Smart Technology"

  ```yaml
  - edition: icgst-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- icicit-2027: no topic for "International Conference on Inventive Computation and Information Technologies"

  ```yaml
  - edition: icicit-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- icict-2b4d-2027: no topic for "International Conference on Inventive Computation Technologies"

  ```yaml
  - edition: icict-2b4d-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- icimia-2027: no topic for "International Conference on Innovative Mechanisms for Industry Applications"

  ```yaml
  - edition: icimia-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- icirca-2027: no topic for "International Conference on Inventive Research in Computing Applications"

  ```yaml
  - edition: icirca-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- icirtt-2027: no topic for "International Conference on Interdisciplinary Research Theory and Technology"

  ```yaml
  - edition: icirtt-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- icit-2027: no topic for "International Conference on Information Technology"

  ```yaml
  - edition: icit-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- icita-2027: no topic for "International Conference on Information Technology and Applications"

  ```yaml
  - edition: icita-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- icitcs-2027: no topic for "International Conference on Information Technology and Computer Science"

  ```yaml
  - edition: icitcs-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- icitl-2027: no topic for "International Conference of Innovative Technologies and Learning"

  ```yaml
  - edition: icitl-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- icmdrse-2027: no topic for "International Conference on Multidisciplinary Research in Science and Engineering"

  ```yaml
  - edition: icmdrse-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- icmece-2027: no topic for "International Conference on Mechanical Engineering"

  ```yaml
  - edition: icmece-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- icmpme-2027: no topic for "International Conference on Materials Processing and Manufacturing Engineering"

  ```yaml
  - edition: icmpme-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- icms-2027: no topic for "International Conference on Materials"

  ```yaml
  - edition: icms-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

…and 39 more new entries in `data/review/queue.json`.

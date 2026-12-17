Updated 2026-12-17T05:47:57Z.

**851** entries in the queue, **37** new since the last run. The full list is in `data/review/queue.json`.

To fix an entry, add its YAML block to a file in `data/overrides/` in a pull request. The next run applies it and the entry leaves the queue.

### Possible duplicate (3 new)

- ICIP (ccfddl:icip27) and SIPO (official:sipo-2027) share only the name signal

  ```yaml
  - same: [ccfddl:icip27, official:sipo-2027]
  # or, when they are different events:
  - different: [ccfddl:icip27, official:sipo-2027]
  ```

- ICIP (ccfddl:icip27) and SIPO (wikicfp:199836) share only the name signal

  ```yaml
  - same: [ccfddl:icip27, wikicfp:199836]
  # or, when they are different events:
  - different: [ccfddl:icip27, wikicfp:199836]
  ```

- ICSE (ccfddl:icse27) and ASE (official:ase-2027) share only the name signal

  ```yaml
  - same: [ccfddl:icse27, official:ase-2027]
  # or, when they are different events:
  - different: [ccfddl:icse27, official:ase-2027]
  ```

### Rank ambiguous (34 new)

- AIED (aied) in MSAR2014: two rows are almost equally close

  ```yaml
  - series: aied
    ranking:
      MSAR2014: {acronym: "AIED", title: "Artificial Intelligence in Education"}
      # or {acronym: "AIED", title: "Artificial Intelligence in Education"}
      # or: none
  ```

- ASE (ase) in MSAR2014: two rows are almost equally close

  ```yaml
  - series: ase
    ranking:
      MSAR2014: {acronym: "ASE", title: "Automated Software Engineering"}
      # or {acronym: "ASE", title: "Automated Software Engineering"}
      # or: none
  ```

- ASPLOS (asplos) in MSAR2014: two rows are almost equally close

  ```yaml
  - series: asplos
    ranking:
      MSAR2014: {acronym: "ASPLOS", title: "Architectural Support for Programming Languages and Operating Systems"}
      # or {acronym: "ASPLOS", title: "Architectural Support for Programming Languages and Operating Systems"}
      # or: none
  ```

- CDC (cdc) in MSAR2014: two rows are almost equally close

  ```yaml
  - series: cdc
    ranking:
      MSAR2014: {acronym: "CDC", title: "Conference on Decision and Control"}
      # or {acronym: "CDC", title: "Conference on Decision and Control"}
      # or: none
  ```

- CGO (cgo) in MSAR2014: two rows are almost equally close

  ```yaml
  - series: cgo
    ranking:
      MSAR2014: {acronym: "CGO", title: "Symposium on Code Generation and Optimization"}
      # or {acronym: "CGO", title: "Symposium on Code Generation and Optimization"}
      # or: none
  ```

- CHES (ches) in MSAR2014: two rows are almost equally close

  ```yaml
  - series: ches
    ranking:
      MSAR2014: {acronym: "CHES", title: "Cryptographic Hardware and Embedded Systems"}
      # or {acronym: "CHES", title: "Cryptographic Hardware and Embedded Systems"}
      # or {acronym: "CHES", title: "Cryptographic Hardware and Embedded Systems"}
      # or: none
  ```

- CIKM (cikm) in MSAR2014: two rows are almost equally close

  ```yaml
  - series: cikm
    ranking:
      MSAR2014: {acronym: "CIKM", title: "International Conference on Information and Knowledge Management"}
      # or {acronym: "CIKM", title: "International Conference on Information and Knowledge Management"}
      # or {acronym: "CIKM", title: "International Conference on Information and Knowledge Management"}
      # or: none
  ```

- CISIS (cisis) in MSAR2014: several rows share the acronym and no title is close enough

  ```yaml
  - series: cisis
    ranking:
      MSAR2014: {acronym: "CISIS", title: "International Conference on Complex, Intelligent and Software Intensive Systems"}
      # or {acronym: "CISIS", title: "International Conference on Complex, Intelligent and Software Intensive Systems"}
      # or {acronym: "CISIS", title: "International Conference on Complex, Intelligent and Software Intensive Systems"}
      # or: none
  ```

- COLT (colt) in MSAR2014: several rows share the acronym and no title is close enough

  ```yaml
  - series: colt
    ranking:
      MSAR2014: {acronym: "COLT", title: "Computational Learning Theory"}
      # or {acronym: "COLT", title: "Computational Learning Theory"}
      # or: none
  ```

- CP (cp) in MSAR2014: two rows are almost equally close

  ```yaml
  - series: cp
    ranking:
      MSAR2014: {acronym: "CP", title: "Principles and Practice of Constraint Programming"}
      # or {acronym: "CP", title: "Principles and Practice of Constraint Programming"}
      # or: none
  ```

- DASFAA (dasfaa) in MSAR2014: two rows are almost equally close

  ```yaml
  - series: dasfaa
    ranking:
      MSAR2014: {acronym: "DASFAA", title: "Database Systems for Advanced Applications"}
      # or {acronym: "DASFAA", title: "Database Systems for Advanced Applications"}
      # or: none
  ```

- EuroSys (eurosys) in MSAR2014: several rows share the acronym and no title is close enough

  ```yaml
  - series: eurosys
    ranking:
      MSAR2014: {acronym: "EUROSYS", title: "EuroSys Conference"}
      # or {acronym: "EUROSYS", title: "EuroSys Conference"}
      # or: none
  ```

- FORTE (forte) in MSAR2014: several rows share the acronym and no title is close enough

  ```yaml
  - series: forte
    ranking:
      MSAR2014: {acronym: "FORTE", title: "Formal Techniques for Networked and Distributed Systems"}
      # or {acronym: "FORTE", title: "Formal Techniques for Networked and Distributed Systems"}
      # or: none
  ```

- ICA3PP (ica3pp) in MSAR2014: two rows are almost equally close

  ```yaml
  - series: ica3pp
    ranking:
      MSAR2014: {acronym: "ICA3PP", title: "International Conference on Algorithms and Architectures for Parallel Processing"}
      # or {acronym: "ICA3PP", title: "International Conference on Algorithms and Architectures for Parallel Processing"}
      # or: none
  ```

- ICCS (iccs) in MSAR2014: two rows are almost equally close

  ```yaml
  - series: iccs
    ranking:
      MSAR2014: {acronym: "ICCS", title: "International Conference on Computational Science"}
      # or {acronym: "ICCS", title: "International Conference on Computational Science"}
      # or: none
  ```

- ICDE (icde) in MSAR2014: two rows are almost equally close

  ```yaml
  - series: icde
    ranking:
      MSAR2014: {acronym: "ICDE", title: "International Conference on Data Engineering"}
      # or {acronym: "ICDE", title: "International Conference on Data Engineering"}
      # or: none
  ```

- ICML (icml) in MSAR2014: two rows are almost equally close

  ```yaml
  - series: icml
    ranking:
      MSAR2014: {acronym: "ICML", title: "International Conference on Machine Learning"}
      # or {acronym: "ICML", title: "International Conference on Machine Learning"}
      # or: none
  ```

- ICPC (icpc) in MSAR2014: two rows are almost equally close

  ```yaml
  - series: icpc
    ranking:
      MSAR2014: {acronym: "ICPC", title: "International Conference on Program Comprehension"}
      # or {acronym: "ICPC", title: "International Conference on Program Comprehension"}
      # or: none
  ```

- IDC (idc) in MSAR2014: two rows are almost equally close

  ```yaml
  - series: idc
    ranking:
      MSAR2014: {acronym: "IDC", title: "Interaction Design And Children"}
      # or {acronym: "IDC", title: "Interaction Design and Children"}
      # or: none
  ```

- IEEE PIMRC (pimrc) in MSAR2014: two rows are almost equally close

  ```yaml
  - series: pimrc
    ranking:
      MSAR2014: {acronym: "PIMRC", title: "IEEE International Symposium on Personal, Indoor and Mobile Radio Communications"}
      # or {acronym: "PIMRC", title: "IEEE International Symposium on Personal, Indoor and Mobile Radio Communications"}
      # or: none
  ```

- IROS (iros) in MSAR2014: two rows are almost equally close

  ```yaml
  - series: iros
    ranking:
      MSAR2014: {acronym: "IROS", title: "International Conference on Intelligent RObots and Systems"}
      # or {acronym: "IROS", title: "International Conference on Intelligent RObots and Systems"}
      # or: none
  ```

- ISWC (iswc) in MSAR2014: two rows are almost equally close

  ```yaml
  - series: iswc
    ranking:
      MSAR2014: {acronym: "ISWC", title: "International Semantic Web Conference"}
      # or {acronym: "ISWC", title: "International Semantic Web Conference"}
      # or: none
  ```

- MSWiM (mswim) in MSAR2014: several rows share the acronym and no title is close enough

  ```yaml
  - series: mswim
    ranking:
      MSAR2014: {acronym: "MSWiM", title: "International Workshop on Modeling Analysis and Simulation of Wireless and Mobile Systems"}
      # or {acronym: "MSWiM", title: "International Workshop on Modeling Analysis and Simulation of Wireless and Mobile Systems"}
      # or: none
  ```

- MoDELS (models) in MSAR2014: two rows are almost equally close

  ```yaml
  - series: models
    ranking:
      MSAR2014: {acronym: "MODELS", title: "Model Driven Engineering Languages and Systems"}
      # or {acronym: "MODELS", title: "Model Driven Engineering Languages and Systems"}
      # or: none
  ```

- NOMS (noms) in MSAR2014: two rows are almost equally close

  ```yaml
  - series: noms
    ranking:
      MSAR2014: {acronym: "NOMS", title: "IEEE/IFIP Network Operations and Management Symposium"}
      # or {acronym: "NOMS", title: "IEEE/IFIP Network Operations and Management Symposium"}
      # or: none
  ```

- NOSSDAV (nossdav) in MSAR2014: two rows are almost equally close

  ```yaml
  - series: nossdav
    ranking:
      MSAR2014: {acronym: "NOSSDAV", title: "Network and Operating System Support for Digital Audio and Video"}
      # or {acronym: "NOSSDAV", title: "Network and Operating System Support for Digital Audio and Video"}
      # or: none
  ```

- NSDI (nsdi) in MSAR2014: two rows are almost equally close

  ```yaml
  - series: nsdi
    ranking:
      MSAR2014: {acronym: "NSDI", title: "Networked Systems Design and Implementation"}
      # or {acronym: "NSDI", title: "Networked Systems Design and Implementation"}
      # or: none
  ```

- OOPSLA (oopsla) in MSAR2014: two rows are almost equally close

  ```yaml
  - series: oopsla
    ranking:
      MSAR2014: {acronym: "OOPSLA", title: "Conference on Object-Oriented Programming Systems, Languages, and Applications"}
      # or {acronym: "OOPSLA", title: "Conference on Object-Oriented Programming Systems, Languages, and Applications"}
      # or: none
  ```

- PACT (pact) in MSAR2014: two rows are almost equally close

  ```yaml
  - series: pact
    ranking:
      MSAR2014: {acronym: "PACT", title: "International Conference on Parallel Architectures and Compilation Techniques"}
      # or {acronym: "PACT", title: "International Conference on Parallel Architectures and Compilation Techniques"}
      # or {acronym: "IFIP PACT", title: "Parallel Architectures and Compilation Techniques"}
      # or: none
  ```

- SenSys (sensys) in MSAR2014: two rows are almost equally close

  ```yaml
  - series: sensys
    ranking:
      MSAR2014: {acronym: "SenSys", title: "Conference On Embedded Networked Sensor Systems"}
      # or {acronym: "SenSys", title: "Conference On Embedded Networked Sensor Systems"}
      # or: none
  ```

- UAI (uai) in MSAR2014: two rows are almost equally close

  ```yaml
  - series: uai
    ranking:
      MSAR2014: {acronym: "UAI", title: "Uncertainty in Artificial Intelligence"}
      # or {acronym: "UAI", title: "Uncertainty in Artificial Intelligence"}
      # or: none
  ```

- VISAPP (visapp) in MSAR2014: two rows are almost equally close

  ```yaml
  - series: visapp
    ranking:
      MSAR2014: {acronym: "VISAPP", title: "Computer Vision Theory and Applications"}
      # or {acronym: "VISAPP", title: "International Conference on Computer Vision Theory and Applications"}
      # or: none
  ```

- WCNC (wcnc) in MSAR2014: two rows are almost equally close

  ```yaml
  - series: wcnc
    ranking:
      MSAR2014: {acronym: "WCNC", title: "IEEE Wireless Communications & Networking Conference"}
      # or {acronym: "WCNC", title: "IEEE Wireless Communications & Networking Conference"}
      # or: none
  ```

- WSDM (wsdm) in MSAR2014: two rows are almost equally close

  ```yaml
  - series: wsdm
    ranking:
      MSAR2014: {acronym: "WSDM", title: "Web Search and Data Mining"}
      # or {acronym: "WSDM", title: "Web Search and Data Mining"}
      # or: none
  ```


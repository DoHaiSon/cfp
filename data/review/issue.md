Updated 2026-12-15T18:10:40Z.

> [!WARNING]
> Quality limits crossed: New possible duplicates (109)

**933** entries in the queue, **127** new since the last run. The full list is in `data/review/queue.json`.

To fix an entry, add its YAML block to a file in `data/overrides/` in a pull request. The next run applies it and the entry leaves the queue.

### Country ambiguous (5 new)

- globecom-2027: country ambiguous for "New South Wales, Australia" (the location names more than one country)

  ```yaml
  - edition: globecom-2027
    country:   # AU, GB
    city: 
  ```

- icdar-2027: country ambiguous for "Shivakumara Palaiahnakote, UK" (the location names more than one country)

  ```yaml
  - edition: icdar-2027
    country:   # GB, MY
    city: Shivakumara Palaiahnakote
  ```

- icmic-2027: country ambiguous for "Sydney" (Sydney exists in several countries)

  ```yaml
  - edition: icmic-2027
    country:   # AU, CA, US
    city: Sydney
  ```

- imc-2027: country ambiguous for "Georgia, USA" (the location names more than one country)

  ```yaml
  - edition: imc-2027
    country:   # GE, US
    city: 
  ```

- networking-a9a7-2027: country ambiguous for "Dublin" (Dublin exists in several countries)

  ```yaml
  - edition: networking-a9a7-2027
    country:   # IE, US
    city: Dublin
  ```

### Country unknown (9 new)

- case-2027: country unknown for "" (no location given)

  ```yaml
  - edition: case-2027
    country:   # ?
    city: 
  ```

- ccta-2027: country unknown for "" (no location given)

  ```yaml
  - edition: ccta-2027
    country:   # ?
    city: 
  ```

- esop-2027: country unknown for "" (no location given)

  ```yaml
  - edition: esop-2027
    country:   # ?
    city: 
  ```

- eurad-2027: country unknown for "" (no location given)

  ```yaml
  - edition: eurad-2027
    country:   # ?
    city: 
  ```

- fusion-2027: country unknown for "" (no location given)

  ```yaml
  - edition: fusion-2027
    country:   # ?
    city: 
  ```

- hotnets-2027: country unknown for "" (no location given)

  ```yaml
  - edition: hotnets-2027
    country:   # ?
    city: 
  ```

- itcs-2027: country unknown for "" (no location given)

  ```yaml
  - edition: itcs-2027
    country:   # ?
    city: 
  ```

- itw-2027: country unknown for "" (no location given)

  ```yaml
  - edition: itw-2027
    country:   # ?
    city: 
  ```

- radariet-2027: country unknown for "" (no location given)

  ```yaml
  - edition: radariet-2027
    country:   # ?
    city: 
  ```

### Event dates dropped (1 new)

- eacl-a026-2027: no plausible event dates for 2027 (openreview:eacl.org/EACL/2027/INFW 2026-11-09..2026-11-09 (wrong_year))

  ```yaml
  - edition: eacl-a026-2027
    start:   # YYYY-MM-DD
    end: 
  ```

### Possible duplicate (109 new)

- ACM MM (ccfddl:mm27) and MMSys (official:mmsys-2027) share only the name signal

  ```yaml
  - same: [ccfddl:mm27, official:mmsys-2027]
  # or, when they are different events:
  - different: [ccfddl:mm27, official:mmsys-2027]
  ```

- ASE (official:ase-2027) and AIware (openreview:ACM.org/AIware/2027/Conference) share only the host signal

  ```yaml
  - same: [official:ase-2027, openreview:ACM.org/AIware/2027/Conference]
  # or, when they are different events:
  - different: [official:ase-2027, openreview:ACM.org/AIware/2027/Conference]
  ```

- AsiaCCS (ccfddl:asiaccs27) and CCS (official:ccs-2027) share only the name signal

  ```yaml
  - same: [ccfddl:asiaccs27, official:ccs-2027]
  # or, when they are different events:
  - different: [ccfddl:asiaccs27, official:ccs-2027]
  ```

- CC (ccfddl:cc27) and ASE (official:ase-2027) share only the host signal

  ```yaml
  - same: [ccfddl:cc27, official:ase-2027]
  # or, when they are different events:
  - different: [ccfddl:cc27, official:ase-2027]
  ```

- CC (ccfddl:cc27) and ISSRE (official:issre-2027) share only the host signal

  ```yaml
  - same: [ccfddl:cc27, official:issre-2027]
  # or, when they are different events:
  - different: [ccfddl:cc27, official:issre-2027]
  ```

- CC (ccfddl:cc27) and VMCAI (official:vmcai-2027) share only the host signal

  ```yaml
  - same: [ccfddl:cc27, official:vmcai-2027]
  # or, when they are different events:
  - different: [ccfddl:cc27, official:vmcai-2027]
  ```

- CCS (ccfddl:ccs27) and AsiaCCS (official:asiaccs-2027) share only the name signal

  ```yaml
  - same: [ccfddl:ccs27, official:asiaccs-2027]
  # or, when they are different events:
  - different: [ccfddl:ccs27, official:asiaccs-2027]
  ```

- CONCAPAN (edas:35882) and ICDL (official:icdl-2027) share only the host signal

  ```yaml
  - same: [edas:35882, official:icdl-2027]
  # or, when they are different events:
  - different: [edas:35882, official:icdl-2027]
  ```

- CSCW (ccfddl:cscw27) and ECSCW (official:ecscw-2027) share only the name signal

  ```yaml
  - same: [ccfddl:cscw27, official:ecscw-2027]
  # or, when they are different events:
  - different: [ccfddl:cscw27, official:ecscw-2027]
  ```

- CVC (ccfddl:cvc27) and FTC (official:ftc-2027) share only the host signal

  ```yaml
  - same: [ccfddl:cvc27, official:ftc-2027]
  # or, when they are different events:
  - different: [ccfddl:cvc27, official:ftc-2027]
  ```

- CVC (ccfddl:cvc27) and IntelliSys (official:intellisys-2027) share only the host signal

  ```yaml
  - same: [ccfddl:cvc27, official:intellisys-2027]
  # or, when they are different events:
  - different: [ccfddl:cvc27, official:intellisys-2027]
  ```

- CVC (ccfddl:cvc27) and SAI (official:sai-2027) share only the host signal

  ```yaml
  - same: [ccfddl:cvc27, official:sai-2027]
  # or, when they are different events:
  - different: [ccfddl:cvc27, official:sai-2027]
  ```

- CVC (official:cvc-2027) and CVCI (wikicfp:194353) share only the name signal

  ```yaml
  - same: [official:cvc-2027, wikicfp:194353]
  # or, when they are different events:
  - different: [official:cvc-2027, wikicfp:194353]
  ```

- CoNEXT (ccfddl:conext27) and HotNets (official:hotnets-2027) share only the host signal

  ```yaml
  - same: [ccfddl:conext27, official:hotnets-2027]
  # or, when they are different events:
  - different: [ccfddl:conext27, official:hotnets-2027]
  ```

- CoNEXT (ccfddl:conext27) and IMC (official:imc-2027) share only the host signal

  ```yaml
  - same: [ccfddl:conext27, official:imc-2027]
  # or, when they are different events:
  - different: [ccfddl:conext27, official:imc-2027]
  ```

- EACL (official:eacl-01b2-2027) and EACL (openreview:eacl.org/EACL/2027/INFW) share only the acronym_year signal

  ```yaml
  - same: [official:eacl-01b2-2027, openreview:eacl.org/EACL/2027/INFW]
  # or, when they are different events:
  - different: [official:eacl-01b2-2027, openreview:eacl.org/EACL/2027/INFW]
  ```

- EASE (ccfddl:ease27) and ASE (official:ase-2027) share only the host signal

  ```yaml
  - same: [ccfddl:ease27, official:ase-2027]
  # or, when they are different events:
  - different: [ccfddl:ease27, official:ase-2027]
  ```

- EASE (ccfddl:ease27) and ISSRE (official:issre-2027) share only the host signal

  ```yaml
  - same: [ccfddl:ease27, official:issre-2027]
  # or, when they are different events:
  - different: [ccfddl:ease27, official:issre-2027]
  ```

- EASE (ccfddl:ease27) and VMCAI (official:vmcai-2027) share only the host signal

  ```yaml
  - same: [ccfddl:ease27, official:vmcai-2027]
  # or, when they are different events:
  - different: [ccfddl:ease27, official:vmcai-2027]
  ```

- ESOP (official:esop-2027) and TACAS (openreview:etaps.org/TACAS/2027/Conference_AE) share only the host signal

  ```yaml
  - same: [official:esop-2027, openreview:etaps.org/TACAS/2027/Conference_AE]
  # or, when they are different events:
  - different: [official:esop-2027, openreview:etaps.org/TACAS/2027/Conference_AE]
  ```

- ETAPS (ccfddl:etaps27) and ESOP (official:esop-2027) share only the host signal

  ```yaml
  - same: [ccfddl:etaps27, official:esop-2027]
  # or, when they are different events:
  - different: [ccfddl:etaps27, official:esop-2027]
  ```

- FAST (ccfddl:fast27) and NSDI (official:nsdi-2027) share only the host signal

  ```yaml
  - same: [ccfddl:fast27, official:nsdi-2027]
  # or, when they are different events:
  - different: [ccfddl:fast27, official:nsdi-2027]
  ```

- FAST (ccfddl:fast27) and SOUPS (official:soups-2027) share only the host signal

  ```yaml
  - same: [ccfddl:fast27, official:soups-2027]
  # or, when they are different events:
  - different: [ccfddl:fast27, official:soups-2027]
  ```

- FAST (ccfddl:fast27) and USENIX Security (official:usenixsecurity-2027) share only the host signal

  ```yaml
  - same: [ccfddl:fast27, official:usenixsecurity-2027]
  # or, when they are different events:
  - different: [ccfddl:fast27, official:usenixsecurity-2027]
  ```

- FAST (ccfddl:fast27) and WOOT (official:woot-2027) share only the host signal

  ```yaml
  - same: [ccfddl:fast27, official:woot-2027]
  # or, when they are different events:
  - different: [ccfddl:fast27, official:woot-2027]
  ```

- FSE (ccfddl:fse27) and ASE (official:ase-2027) share only the host signal

  ```yaml
  - same: [ccfddl:fse27, official:ase-2027]
  # or, when they are different events:
  - different: [ccfddl:fse27, official:ase-2027]
  ```

- FSE (ccfddl:fse27) and FSE (official:fse-2027) share only the acronym_year signal

  ```yaml
  - same: [ccfddl:fse27, official:fse-2027]
  # or, when they are different events:
  - different: [ccfddl:fse27, official:fse-2027]
  ```

- FSE (ccfddl:fse27) and ISSRE (official:issre-2027) share only the host signal

  ```yaml
  - same: [ccfddl:fse27, official:issre-2027]
  # or, when they are different events:
  - different: [ccfddl:fse27, official:issre-2027]
  ```

- FSE (ccfddl:fse27) and VMCAI (official:vmcai-2027) share only the host signal

  ```yaml
  - same: [ccfddl:fse27, official:vmcai-2027]
  # or, when they are different events:
  - different: [ccfddl:fse27, official:vmcai-2027]
  ```

- FTC (ccfddl:ftc27) and CVC (official:cvc-2027) share only the host signal

  ```yaml
  - same: [ccfddl:ftc27, official:cvc-2027]
  # or, when they are different events:
  - different: [ccfddl:ftc27, official:cvc-2027]
  ```

- FTC (ccfddl:ftc27) and IntelliSys (official:intellisys-2027) share only the host signal

  ```yaml
  - same: [ccfddl:ftc27, official:intellisys-2027]
  # or, when they are different events:
  - different: [ccfddl:ftc27, official:intellisys-2027]
  ```

- FTC (ccfddl:ftc27) and SAI (official:sai-2027) share only the host signal

  ```yaml
  - same: [ccfddl:ftc27, official:sai-2027]
  # or, when they are different events:
  - different: [ccfddl:ftc27, official:sai-2027]
  ```

- GECA (edas:35642) and ICDL (official:icdl-2027) share only the host signal

  ```yaml
  - same: [edas:35642, official:icdl-2027]
  # or, when they are different events:
  - different: [edas:35642, official:icdl-2027]
  ```

- HPCA (ccfddl:hpca27) and ASE (official:ase-2027) share only the host signal

  ```yaml
  - same: [ccfddl:hpca27, official:ase-2027]
  # or, when they are different events:
  - different: [ccfddl:hpca27, official:ase-2027]
  ```

- HPCA (ccfddl:hpca27) and ISSRE (official:issre-2027) share only the host signal

  ```yaml
  - same: [ccfddl:hpca27, official:issre-2027]
  # or, when they are different events:
  - different: [ccfddl:hpca27, official:issre-2027]
  ```

- HPCA (ccfddl:hpca27) and VMCAI (official:vmcai-2027) share only the host signal

  ```yaml
  - same: [ccfddl:hpca27, official:vmcai-2027]
  # or, when they are different events:
  - different: [ccfddl:hpca27, official:vmcai-2027]
  ```

- ICC (official:icc-2027) and ICCCM (wikicfp:203169) share only the name signal

  ```yaml
  - same: [official:icc-2027, wikicfp:203169]
  # or, when they are different events:
  - different: [official:icc-2027, wikicfp:203169]
  ```

- ICC (official:icc-2027) and ICCCM--EI (wikicfp:203170) share only the name signal

  ```yaml
  - same: [official:icc-2027, wikicfp:203170]
  # or, when they are different events:
  - different: [official:icc-2027, wikicfp:203170]
  ```

- ICCCN (ccfddl:icccn27) and ICC (official:icc-2027) share only the name signal

  ```yaml
  - same: [ccfddl:icccn27, official:icc-2027]
  # or, when they are different events:
  - different: [ccfddl:icccn27, official:icc-2027]
  ```

- ICPC (ccfddl:icpc27) and ASE (official:ase-2027) share only the host signal

  ```yaml
  - same: [ccfddl:icpc27, official:ase-2027]
  # or, when they are different events:
  - different: [ccfddl:icpc27, official:ase-2027]
  ```

- ICPC (ccfddl:icpc27) and ISSRE (official:issre-2027) share only the host signal

  ```yaml
  - same: [ccfddl:icpc27, official:issre-2027]
  # or, when they are different events:
  - different: [ccfddl:icpc27, official:issre-2027]
  ```

- ICPC (ccfddl:icpc27) and VMCAI (official:vmcai-2027) share only the host signal

  ```yaml
  - same: [ccfddl:icpc27, official:vmcai-2027]
  # or, when they are different events:
  - different: [ccfddl:icpc27, official:vmcai-2027]
  ```

- ICSE (ccfddl:icse27) and ASE (official:ase-2027) share only the host signal

  ```yaml
  - same: [ccfddl:icse27, official:ase-2027]
  # or, when they are different events:
  - different: [ccfddl:icse27, official:ase-2027]
  ```

- ICSE (ccfddl:icse27) and ISSRE (official:issre-2027) share only the host signal

  ```yaml
  - same: [ccfddl:icse27, official:issre-2027]
  # or, when they are different events:
  - different: [ccfddl:icse27, official:issre-2027]
  ```

- ICSE (ccfddl:icse27) and VMCAI (official:vmcai-2027) share only the host signal

  ```yaml
  - same: [ccfddl:icse27, official:vmcai-2027]
  # or, when they are different events:
  - different: [ccfddl:icse27, official:vmcai-2027]
  ```

- ICSE-CHASE (ccfddl:icse-chase27) and ASE (official:ase-2027) share only the host signal

  ```yaml
  - same: [ccfddl:icse-chase27, official:ase-2027]
  # or, when they are different events:
  - different: [ccfddl:icse-chase27, official:ase-2027]
  ```

- ICSE-CHASE (ccfddl:icse-chase27) and ISSRE (official:issre-2027) share only the host signal

  ```yaml
  - same: [ccfddl:icse-chase27, official:issre-2027]
  # or, when they are different events:
  - different: [ccfddl:icse-chase27, official:issre-2027]
  ```

- ICSE-CHASE (ccfddl:icse-chase27) and VMCAI (official:vmcai-2027) share only the host signal

  ```yaml
  - same: [ccfddl:icse-chase27, official:vmcai-2027]
  # or, when they are different events:
  - different: [ccfddl:icse-chase27, official:vmcai-2027]
  ```

- ICSME (ccfddl:icsme27) and ASE (official:ase-2027) share only the host signal

  ```yaml
  - same: [ccfddl:icsme27, official:ase-2027]
  # or, when they are different events:
  - different: [ccfddl:icsme27, official:ase-2027]
  ```

- ICSME (ccfddl:icsme27) and ISSRE (official:issre-2027) share only the host signal

  ```yaml
  - same: [ccfddl:icsme27, official:issre-2027]
  # or, when they are different events:
  - different: [ccfddl:icsme27, official:issre-2027]
  ```

- ICSME (ccfddl:icsme27) and VMCAI (official:vmcai-2027) share only the host signal

  ```yaml
  - same: [ccfddl:icsme27, official:vmcai-2027]
  # or, when they are different events:
  - different: [ccfddl:icsme27, official:vmcai-2027]
  ```

- ICST (ccfddl:icst2027) and ASE (official:ase-2027) share only the host signal

  ```yaml
  - same: [ccfddl:icst2027, official:ase-2027]
  # or, when they are different events:
  - different: [ccfddl:icst2027, official:ase-2027]
  ```

- ICST (ccfddl:icst2027) and ISSRE (official:issre-2027) share only the host signal

  ```yaml
  - same: [ccfddl:icst2027, official:issre-2027]
  # or, when they are different events:
  - different: [ccfddl:icst2027, official:issre-2027]
  ```

- ICST (ccfddl:icst2027) and VMCAI (official:vmcai-2027) share only the host signal

  ```yaml
  - same: [ccfddl:icst2027, official:vmcai-2027]
  # or, when they are different events:
  - different: [ccfddl:icst2027, official:vmcai-2027]
  ```

- IEEE ICC 2027 Workshops (edas:35886) and CCNC (official:ccnc-2027) share only the host signal

  ```yaml
  - same: [edas:35886, official:ccnc-2027]
  # or, when they are different events:
  - different: [edas:35886, official:ccnc-2027]
  ```

- IEEE ICC 2027 Workshops (edas:35886) and GLOBECOM (official:globecom-2027) share only the host signal

  ```yaml
  - same: [edas:35886, official:globecom-2027]
  # or, when they are different events:
  - different: [edas:35886, official:globecom-2027]
  ```

- IEEE/ACM CGO (ccfddl:cgo2027) and ASE (official:ase-2027) share only the host signal

  ```yaml
  - same: [ccfddl:cgo2027, official:ase-2027]
  # or, when they are different events:
  - different: [ccfddl:cgo2027, official:ase-2027]
  ```

- IEEE/ACM CGO (ccfddl:cgo2027) and ISSRE (official:issre-2027) share only the host signal

  ```yaml
  - same: [ccfddl:cgo2027, official:issre-2027]
  # or, when they are different events:
  - different: [ccfddl:cgo2027, official:issre-2027]
  ```

- IEEE/ACM CGO (ccfddl:cgo2027) and VMCAI (official:vmcai-2027) share only the host signal

  ```yaml
  - same: [ccfddl:cgo2027, official:vmcai-2027]
  # or, when they are different events:
  - different: [ccfddl:cgo2027, official:vmcai-2027]
  ```

- IMC (ccfddl:imc27) and HotNets (official:hotnets-2027) share only the host signal

  ```yaml
  - same: [ccfddl:imc27, official:hotnets-2027]
  # or, when they are different events:
  - different: [ccfddl:imc27, official:hotnets-2027]
  ```

- INFOCOM (ccfddl:infocom27) and ICC (official:icc-2027) share only the name signal

  ```yaml
  - same: [ccfddl:infocom27, official:icc-2027]
  # or, when they are different events:
  - different: [ccfddl:infocom27, official:icc-2027]
  ```

- ISSRE (ccfddl:issre27) and ASE (official:ase-2027) share only the host signal

  ```yaml
  - same: [ccfddl:issre27, official:ase-2027]
  # or, when they are different events:
  - different: [ccfddl:issre27, official:ase-2027]
  ```

- ISSRE (ccfddl:issre27) and VMCAI (official:vmcai-2027) share only the host signal

  ```yaml
  - same: [ccfddl:issre27, official:vmcai-2027]
  # or, when they are different events:
  - different: [ccfddl:issre27, official:vmcai-2027]
  ```

- ISSRE (official:issre-2027) and AIware (openreview:ACM.org/AIware/2027/Conference) share only the host signal

  ```yaml
  - same: [official:issre-2027, openreview:ACM.org/AIware/2027/Conference]
  # or, when they are different events:
  - different: [official:issre-2027, openreview:ACM.org/AIware/2027/Conference]
  ```

- ISSTA (ccfddl:issta27) and ASE (official:ase-2027) share only the host signal

  ```yaml
  - same: [ccfddl:issta27, official:ase-2027]
  # or, when they are different events:
  - different: [ccfddl:issta27, official:ase-2027]
  ```

### Publisher ambiguous (1 new)

### Rank ambiguous (1 new)

### Topics unknown (1 new)

…and 47 more new entries in `data/review/queue.json`.

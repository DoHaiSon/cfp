Updated 2026-12-15T20:41:36Z.

> [!WARNING]
> Quality limits crossed: New possible duplicates (334)

**1323** entries in the queue, **346** new since the last run. The full list is in `data/review/queue.json`.

To fix an entry, add its YAML block to a file in `data/overrides/` in a pull request. The next run applies it and the entry leaves the queue.

### Country ambiguous (1 new)

- icdar-2027: country ambiguous for "Shivakumara Palaiahnakote, UK" (the location names more than one country)

  ```yaml
  - edition: icdar-2027
    country:   # GB, MY
    city: Shivakumara Palaiahnakote
  ```

### Country unknown (7 new)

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

### Possible duplicate (334 new)

- ACL (ccfddl:acl27) and EACL (official:eacl-2027) share only the name signal

  ```yaml
  - same: [ccfddl:acl27, official:eacl-2027]
  # or, when they are different events:
  - different: [ccfddl:acl27, official:eacl-2027]
  ```

- ACM MM (ccfddl:mm27) and MMSys (official:mmsys-2027) share only the name signal

  ```yaml
  - same: [ccfddl:mm27, official:mmsys-2027]
  # or, when they are different events:
  - different: [ccfddl:mm27, official:mmsys-2027]
  ```

- ADNS (official:adns-2027) and ACVRA (wikicfp:204751) share only the host signal

  ```yaml
  - same: [official:adns-2027, wikicfp:204751]
  # or, when they are different events:
  - different: [official:adns-2027, wikicfp:204751]
  ```

- ADNS (official:adns-2027) and AISIS (wikicfp:204805) share only the host signal

  ```yaml
  - same: [official:adns-2027, wikicfp:204805]
  # or, when they are different events:
  - different: [official:adns-2027, wikicfp:204805]
  ```

- ADNS (official:adns-2027) and AIVRID (wikicfp:204817) share only the host signal

  ```yaml
  - same: [official:adns-2027, wikicfp:204817]
  # or, when they are different events:
  - different: [official:adns-2027, wikicfp:204817]
  ```

- ADNS (official:adns-2027) and BDICN (wikicfp:204663) share only the host signal

  ```yaml
  - same: [official:adns-2027, wikicfp:204663]
  # or, when they are different events:
  - different: [official:adns-2027, wikicfp:204663]
  ```

- ADNS (official:adns-2027) and CACE (wikicfp:204816) share only the host signal

  ```yaml
  - same: [official:adns-2027, wikicfp:204816]
  # or, when they are different events:
  - different: [official:adns-2027, wikicfp:204816]
  ```

- ADNS (official:adns-2027) and CAIC (wikicfp:204731) share only the host signal

  ```yaml
  - same: [official:adns-2027, wikicfp:204731]
  # or, when they are different events:
  - different: [official:adns-2027, wikicfp:204731]
  ```

- ADNS (official:adns-2027) and CAICE (wikicfp:204641) share only the host signal

  ```yaml
  - same: [official:adns-2027, wikicfp:204641]
  # or, when they are different events:
  - different: [official:adns-2027, wikicfp:204641]
  ```

- ADNS (official:adns-2027) and CVNN (wikicfp:204795) share only the host signal

  ```yaml
  - same: [official:adns-2027, wikicfp:204795]
  # or, when they are different events:
  - different: [official:adns-2027, wikicfp:204795]
  ```

- ADNS (official:adns-2027) and EFAI (wikicfp:204853) share only the host signal

  ```yaml
  - same: [official:adns-2027, wikicfp:204853]
  # or, when they are different events:
  - different: [official:adns-2027, wikicfp:204853]
  ```

- ADNS (official:adns-2027) and EICE (wikicfp:204683) share only the host signal

  ```yaml
  - same: [official:adns-2027, wikicfp:204683]
  # or, when they are different events:
  - different: [official:adns-2027, wikicfp:204683]
  ```

- ADNS (official:adns-2027) and EMC² (wikicfp:204487) share only the host signal

  ```yaml
  - same: [official:adns-2027, wikicfp:204487]
  # or, when they are different events:
  - different: [official:adns-2027, wikicfp:204487]
  ```

- ADNS (official:adns-2027) and GIM (wikicfp:195048) share only the host signal

  ```yaml
  - same: [official:adns-2027, wikicfp:195048]
  # or, when they are different events:
  - different: [official:adns-2027, wikicfp:195048]
  ```

- ADNS (official:adns-2027) and ICBEMD (wikicfp:204464) share only the host signal

  ```yaml
  - same: [official:adns-2027, wikicfp:204464]
  # or, when they are different events:
  - different: [official:adns-2027, wikicfp:204464]
  ```

- ADNS (official:adns-2027) and ICCECE (wikicfp:204632) share only the host signal

  ```yaml
  - same: [official:adns-2027, wikicfp:204632]
  # or, when they are different events:
  - different: [official:adns-2027, wikicfp:204632]
  ```

- ADNS (official:adns-2027) and ICEAAI (wikicfp:204631) share only the host signal

  ```yaml
  - same: [official:adns-2027, wikicfp:204631]
  # or, when they are different events:
  - different: [official:adns-2027, wikicfp:204631]
  ```

- ADNS (official:adns-2027) and ICSCIS (wikicfp:204353) share only the host signal

  ```yaml
  - same: [official:adns-2027, wikicfp:204353]
  # or, when they are different events:
  - different: [official:adns-2027, wikicfp:204353]
  ```

- ADNS (official:adns-2027) and ISCAIT (wikicfp:204547) share only the host signal

  ```yaml
  - same: [official:adns-2027, wikicfp:204547]
  # or, when they are different events:
  - different: [official:adns-2027, wikicfp:204547]
  ```

- ADNS (official:adns-2027) and ISCD (wikicfp:204304) share only the host signal

  ```yaml
  - same: [official:adns-2027, wikicfp:204304]
  # or, when they are different events:
  - different: [official:adns-2027, wikicfp:204304]
  ```

- ADNS (official:adns-2027) and ISIP (wikicfp:204546) share only the host signal

  ```yaml
  - same: [official:adns-2027, wikicfp:204546]
  # or, when they are different events:
  - different: [official:adns-2027, wikicfp:204546]
  ```

- ADNS (official:adns-2027) and OCSPOE (wikicfp:204423) share only the host signal

  ```yaml
  - same: [official:adns-2027, wikicfp:204423]
  # or, when they are different events:
  - different: [official:adns-2027, wikicfp:204423]
  ```

- ADNS (official:adns-2027) and RPIC (wikicfp:204351) share only the host signal

  ```yaml
  - same: [official:adns-2027, wikicfp:204351]
  # or, when they are different events:
  - different: [official:adns-2027, wikicfp:204351]
  ```

- ADNS (official:adns-2027) and TCS (wikicfp:204415) share only the host signal

  ```yaml
  - same: [official:adns-2027, wikicfp:204415]
  # or, when they are different events:
  - different: [official:adns-2027, wikicfp:204415]
  ```

- AICT (official:aict-2027) and EMERGING (wikicfp:204439) share only the host signal

  ```yaml
  - same: [official:aict-2027, wikicfp:204439]
  # or, when they are different events:
  - different: [official:aict-2027, wikicfp:204439]
  ```

- AICT (official:aict-2027) and IARIA Congress (wikicfp:204271) share only the host signal

  ```yaml
  - same: [official:aict-2027, wikicfp:204271]
  # or, when they are different events:
  - different: [official:aict-2027, wikicfp:204271]
  ```

- AICT (official:aict-2027) and ICN (wikicfp:204120) share only the host signal

  ```yaml
  - same: [official:aict-2027, wikicfp:204120]
  # or, when they are different events:
  - different: [official:aict-2027, wikicfp:204120]
  ```

- AICT (official:aict-2027) and ICNS (wikicfp:204253) share only the host signal

  ```yaml
  - same: [official:aict-2027, wikicfp:204253]
  # or, when they are different events:
  - different: [official:aict-2027, wikicfp:204253]
  ```

- AICT (official:aict-2027) and ICONS (wikicfp:204121) share only the host signal

  ```yaml
  - same: [official:aict-2027, wikicfp:204121]
  # or, when they are different events:
  - different: [official:aict-2027, wikicfp:204121]
  ```

- AICT (official:aict-2027) and ICSNC (wikicfp:204445) share only the host signal

  ```yaml
  - same: [official:aict-2027, wikicfp:204445]
  # or, when they are different events:
  - different: [official:aict-2027, wikicfp:204445]
  ```

- AICT (official:aict-2027) and ICWMC (wikicfp:204263) share only the host signal

  ```yaml
  - same: [official:aict-2027, wikicfp:204263]
  # or, when they are different events:
  - different: [official:aict-2027, wikicfp:204263]
  ```

- AICT (official:aict-2027) and INNOV (wikicfp:204449) share only the host signal

  ```yaml
  - same: [official:aict-2027, wikicfp:204449]
  # or, when they are different events:
  - different: [official:aict-2027, wikicfp:204449]
  ```

- AICT (official:aict-2027) and INTERNET (wikicfp:204265) share only the host signal

  ```yaml
  - same: [official:aict-2027, wikicfp:204265]
  # or, when they are different events:
  - different: [official:aict-2027, wikicfp:204265]
  ```

- AICT (official:aict-2027) and SEMAPRO (wikicfp:204438) share only the host signal

  ```yaml
  - same: [official:aict-2027, wikicfp:204438]
  # or, when they are different events:
  - different: [official:aict-2027, wikicfp:204438]
  ```

- AICT (official:aict-2027) and SIGNAL (wikicfp:204258) share only the host signal

  ```yaml
  - same: [official:aict-2027, wikicfp:204258]
  # or, when they are different events:
  - different: [official:aict-2027, wikicfp:204258]
  ```

- AICT (official:aict-2027) and SPACOMM (wikicfp:204119) share only the host signal

  ```yaml
  - same: [official:aict-2027, wikicfp:204119]
  # or, when they are different events:
  - different: [official:aict-2027, wikicfp:204119]
  ```

- AICT (official:aict-2027) and WIRELESS ANALYTICS (wikicfp:204453) share only the host signal

  ```yaml
  - same: [official:aict-2027, wikicfp:204453]
  # or, when they are different events:
  - different: [official:aict-2027, wikicfp:204453]
  ```

- AIVRID (official:aivrid-2027) and ACVRA (wikicfp:204751) share only the host signal

  ```yaml
  - same: [official:aivrid-2027, wikicfp:204751]
  # or, when they are different events:
  - different: [official:aivrid-2027, wikicfp:204751]
  ```

- AIVRID (official:aivrid-2027) and ADNS (wikicfp:204872) share only the host signal

  ```yaml
  - same: [official:aivrid-2027, wikicfp:204872]
  # or, when they are different events:
  - different: [official:aivrid-2027, wikicfp:204872]
  ```

- AIVRID (official:aivrid-2027) and AISIS (wikicfp:204805) share only the host signal

  ```yaml
  - same: [official:aivrid-2027, wikicfp:204805]
  # or, when they are different events:
  - different: [official:aivrid-2027, wikicfp:204805]
  ```

- AIVRID (official:aivrid-2027) and BDICN (wikicfp:204663) share only the host signal

  ```yaml
  - same: [official:aivrid-2027, wikicfp:204663]
  # or, when they are different events:
  - different: [official:aivrid-2027, wikicfp:204663]
  ```

- AIVRID (official:aivrid-2027) and CACE (wikicfp:204816) share only the host signal

  ```yaml
  - same: [official:aivrid-2027, wikicfp:204816]
  # or, when they are different events:
  - different: [official:aivrid-2027, wikicfp:204816]
  ```

- AIVRID (official:aivrid-2027) and CAIC (wikicfp:204731) share only the host signal

  ```yaml
  - same: [official:aivrid-2027, wikicfp:204731]
  # or, when they are different events:
  - different: [official:aivrid-2027, wikicfp:204731]
  ```

- AIVRID (official:aivrid-2027) and CAICE (wikicfp:204641) share only the host signal

  ```yaml
  - same: [official:aivrid-2027, wikicfp:204641]
  # or, when they are different events:
  - different: [official:aivrid-2027, wikicfp:204641]
  ```

- AIVRID (official:aivrid-2027) and CVNN (wikicfp:204795) share only the host signal

  ```yaml
  - same: [official:aivrid-2027, wikicfp:204795]
  # or, when they are different events:
  - different: [official:aivrid-2027, wikicfp:204795]
  ```

- AIVRID (official:aivrid-2027) and EICE (wikicfp:204683) share only the host signal

  ```yaml
  - same: [official:aivrid-2027, wikicfp:204683]
  # or, when they are different events:
  - different: [official:aivrid-2027, wikicfp:204683]
  ```

- AIVRID (official:aivrid-2027) and EMC² (wikicfp:204487) share only the host signal

  ```yaml
  - same: [official:aivrid-2027, wikicfp:204487]
  # or, when they are different events:
  - different: [official:aivrid-2027, wikicfp:204487]
  ```

- AIVRID (official:aivrid-2027) and GIM (wikicfp:195048) share only the host signal

  ```yaml
  - same: [official:aivrid-2027, wikicfp:195048]
  # or, when they are different events:
  - different: [official:aivrid-2027, wikicfp:195048]
  ```

- AIVRID (official:aivrid-2027) and ICBEMD (wikicfp:204464) share only the host signal

  ```yaml
  - same: [official:aivrid-2027, wikicfp:204464]
  # or, when they are different events:
  - different: [official:aivrid-2027, wikicfp:204464]
  ```

- AIVRID (official:aivrid-2027) and ICCECE (wikicfp:204632) share only the host signal

  ```yaml
  - same: [official:aivrid-2027, wikicfp:204632]
  # or, when they are different events:
  - different: [official:aivrid-2027, wikicfp:204632]
  ```

- AIVRID (official:aivrid-2027) and ICEAAI (wikicfp:204631) share only the host signal

  ```yaml
  - same: [official:aivrid-2027, wikicfp:204631]
  # or, when they are different events:
  - different: [official:aivrid-2027, wikicfp:204631]
  ```

- AIVRID (official:aivrid-2027) and ICSCIS (wikicfp:204353) share only the host signal

  ```yaml
  - same: [official:aivrid-2027, wikicfp:204353]
  # or, when they are different events:
  - different: [official:aivrid-2027, wikicfp:204353]
  ```

- AIVRID (official:aivrid-2027) and ISCAIT (wikicfp:204547) share only the host signal

  ```yaml
  - same: [official:aivrid-2027, wikicfp:204547]
  # or, when they are different events:
  - different: [official:aivrid-2027, wikicfp:204547]
  ```

- AIVRID (official:aivrid-2027) and ISCD (wikicfp:204304) share only the host signal

  ```yaml
  - same: [official:aivrid-2027, wikicfp:204304]
  # or, when they are different events:
  - different: [official:aivrid-2027, wikicfp:204304]
  ```

- AIVRID (official:aivrid-2027) and ISIP (wikicfp:204546) share only the host signal

  ```yaml
  - same: [official:aivrid-2027, wikicfp:204546]
  # or, when they are different events:
  - different: [official:aivrid-2027, wikicfp:204546]
  ```

- AIVRID (official:aivrid-2027) and OCSPOE (wikicfp:204423) share only the host signal

  ```yaml
  - same: [official:aivrid-2027, wikicfp:204423]
  # or, when they are different events:
  - different: [official:aivrid-2027, wikicfp:204423]
  ```

- AIVRID (official:aivrid-2027) and RPIC (wikicfp:204351) share only the host signal

  ```yaml
  - same: [official:aivrid-2027, wikicfp:204351]
  # or, when they are different events:
  - different: [official:aivrid-2027, wikicfp:204351]
  ```

- AIVRID (official:aivrid-2027) and TCS (wikicfp:204415) share only the host signal

  ```yaml
  - same: [official:aivrid-2027, wikicfp:204415]
  # or, when they are different events:
  - different: [official:aivrid-2027, wikicfp:204415]
  ```

- ASE (official:ase-2027) and AIware (openreview:ACM.org/AIware/2027/Conference) share only the host signal

  ```yaml
  - same: [official:ase-2027, openreview:ACM.org/AIware/2027/Conference]
  # or, when they are different events:
  - different: [official:ase-2027, openreview:ACM.org/AIware/2027/Conference]
  ```

- ASE (official:ase-2027) and ICSA (wikicfp:194261) share only the host signal

  ```yaml
  - same: [official:ase-2027, wikicfp:194261]
  # or, when they are different events:
  - different: [official:ase-2027, wikicfp:194261]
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

- CACE (official:cace-2027) and ACVRA (wikicfp:204751) share only the host signal

  ```yaml
  - same: [official:cace-2027, wikicfp:204751]
  # or, when they are different events:
  - different: [official:cace-2027, wikicfp:204751]
  ```

- CACE (official:cace-2027) and ADNS (wikicfp:204872) share only the host signal

  ```yaml
  - same: [official:cace-2027, wikicfp:204872]
  # or, when they are different events:
  - different: [official:cace-2027, wikicfp:204872]
  ```

- CACE (official:cace-2027) and AISIS (wikicfp:204805) share only the host signal

  ```yaml
  - same: [official:cace-2027, wikicfp:204805]
  # or, when they are different events:
  - different: [official:cace-2027, wikicfp:204805]
  ```

- CACE (official:cace-2027) and AIVRID (wikicfp:204817) share only the host signal

  ```yaml
  - same: [official:cace-2027, wikicfp:204817]
  # or, when they are different events:
  - different: [official:cace-2027, wikicfp:204817]
  ```

- CACE (official:cace-2027) and BDICN (wikicfp:204663) share only the host signal

  ```yaml
  - same: [official:cace-2027, wikicfp:204663]
  # or, when they are different events:
  - different: [official:cace-2027, wikicfp:204663]
  ```

- CACE (official:cace-2027) and CAIC (wikicfp:204731) share only the host signal

  ```yaml
  - same: [official:cace-2027, wikicfp:204731]
  # or, when they are different events:
  - different: [official:cace-2027, wikicfp:204731]
  ```

- CACE (official:cace-2027) and CAICE (wikicfp:204641) share only the host signal

  ```yaml
  - same: [official:cace-2027, wikicfp:204641]
  # or, when they are different events:
  - different: [official:cace-2027, wikicfp:204641]
  ```

- CACE (official:cace-2027) and CVNN (wikicfp:204795) share only the host signal

  ```yaml
  - same: [official:cace-2027, wikicfp:204795]
  # or, when they are different events:
  - different: [official:cace-2027, wikicfp:204795]
  ```

- CACE (official:cace-2027) and EFAI (wikicfp:204853) share only the host signal

  ```yaml
  - same: [official:cace-2027, wikicfp:204853]
  # or, when they are different events:
  - different: [official:cace-2027, wikicfp:204853]
  ```

- CACE (official:cace-2027) and EICE (wikicfp:204683) share only the host signal

  ```yaml
  - same: [official:cace-2027, wikicfp:204683]
  # or, when they are different events:
  - different: [official:cace-2027, wikicfp:204683]
  ```

### Publisher ambiguous (1 new)

### Rank ambiguous (1 new)

### Topics unknown (2 new)

…and 266 more new entries in `data/review/queue.json`.

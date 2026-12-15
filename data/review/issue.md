Updated 2026-12-15T14:50:08Z.

> [!WARNING]
> Quality limits crossed: Editions with a resolved country (73.2%), Editions with at least one topic (59.3%)

**156** entries in the queue, **156** new since the last run. The full list is in `data/review/queue.json`.

To fix an entry, add its YAML block to a file in `data/overrides/` in a pull request. The next run applies it and the entry leaves the queue.

### Country ambiguous (24 new)

- beadmdcp-2027: country ambiguous for "Annapolis" (Annapolis exists in several countries)

  ```yaml
  - edition: beadmdcp-2027
    country:   # BR, US
    city: Annapolis
  ```

- dyspan-2027: country ambiguous for "Ottawa" (Ottawa exists in several countries)

  ```yaml
  - edition: dyspan-2027
    country:   # CA, US
    city: Ottawa
  ```

- eirtm-2027: country ambiguous for "Paris" (Paris exists in several countries)

  ```yaml
  - edition: eirtm-2027
    country:   # FR, US, ZA
    city: Paris
  ```

- healthcom-2027: country ambiguous for "London" (London exists in several countries)

  ```yaml
  - edition: healthcom-2027
    country:   # CA, GB
    city: London
  ```

- hpsr-2027: country ambiguous for "Paris" (Paris exists in several countries)

  ```yaml
  - edition: hpsr-2027
    country:   # FR, US, ZA
    city: Paris
  ```

- hpsripsc-2027: country ambiguous for "Paris" (Paris exists in several countries)

  ```yaml
  - edition: hpsripsc-2027
    country:   # FR, US, ZA
    city: Paris
  ```

- iaict-2027: country ambiguous for "Bali" (Bali exists in several countries)

  ```yaml
  - edition: iaict-2027
    country:   # CM, IN, IT, NG
    city: Bali
  ```

- iavvc-2027: country ambiguous for "London" (London exists in several countries)

  ```yaml
  - edition: iavvc-2027
    country:   # CA, GB
    city: London
  ```

- icin-2027: country ambiguous for "Pisa" (Pisa exists in several countries)

  ```yaml
  - edition: icin-2027
    country:   # IT, PL
    city: Pisa
  ```

- icmic-2027: country ambiguous for "Sydney" (Sydney exists in several countries)

  ```yaml
  - edition: icmic-2027
    country:   # AU, CA, US
    city: Sydney
  ```

- icmlcn-2027: country ambiguous for "Paris" (Paris exists in several countries)

  ```yaml
  - edition: icmlcn-2027
    country:   # FR, US, ZA
    city: Paris
  ```

- icodsa-2027: country ambiguous for "Bali" (Bali exists in several countries)

  ```yaml
  - edition: icodsa-2027
    country:   # CM, IN, IT, NG
    city: Bali
  ```

- icoict-2027: country ambiguous for "Bali" (Bali exists in several countries)

  ```yaml
  - edition: icoict-2027
    country:   # CM, IN, IT, NG
    city: Bali
  ```

- iconiq-2027: country ambiguous for "Bali" (Bali exists in several countries)

  ```yaml
  - edition: iconiq-2027
    country:   # CM, IN, IT, NG
    city: Bali
  ```

- icr-2027: country ambiguous for "Barcelona" (Barcelona exists in several countries)

  ```yaml
  - edition: icr-2027
    country:   # ES, VE
    city: Barcelona
  ```

- icseea-2027: country ambiguous for "Bali" (Bali exists in several countries)

  ```yaml
  - edition: icseea-2027
    country:   # CM, IN, IT, NG
    city: Bali
  ```

- icsigsys-2027: country ambiguous for "Bali" (Bali exists in several countries)

  ```yaml
  - edition: icsigsys-2027
    country:   # CM, IN, IT, NG
    city: Bali
  ```

- icufn-2027: country ambiguous for "Madrid" (Madrid exists in several countries)

  ```yaml
  - edition: icufn-2027
    country:   # CO, ES
    city: Madrid
  ```

- ietc-2027: country ambiguous for "Logan" (Logan exists in several countries)

  ```yaml
  - edition: ietc-2027
    country:   # AU, US
    city: Logan
  ```

- meditcom-2027: country ambiguous for "Tunis" (Tunis exists in several countries)

  ```yaml
  - edition: meditcom-2027
    country:   # EG, TN
    city: Tunis
  ```

- memea-2027: country ambiguous for "Rome" (Rome exists in several countries)

  ```yaml
  - edition: memea-2027
    country:   # IT, TG, US
    city: Rome
  ```

- networking-2027: country ambiguous for "Dublin" (Dublin exists in several countries)

  ```yaml
  - edition: networking-2027
    country:   # IE, US
    city: Dublin
  ```

- ssd-2027: country ambiguous for "Tunis" (Tunis exists in several countries)

  ```yaml
  - edition: ssd-2027
    country:   # EG, TN
    city: Tunis
  ```

- syscon-2027: country ambiguous for "Vancouver" (Vancouver exists in several countries)

  ```yaml
  - edition: syscon-2027
    country:   # CA, US
    city: Vancouver
  ```

### Country unknown (38 new)

- cpere-2027: country unknown for "Alamein" (no country or known city in the location)

  ```yaml
  - edition: cpere-2027
    country:   # ?
    city: Alamein
  ```

- ebrc-2027: country unknown for "Sheffield Hallam University" (no country or known city in the location)

  ```yaml
  - edition: ebrc-2027
    country:   # ?
    city: Sheffield Hallam University
  ```

- ectidamtandncon-2027: country unknown for "Hokkaido" (no country or known city in the location)

  ```yaml
  - edition: ectidamtandncon-2027
    country:   # ?
    city: Hokkaido
  ```

- fscagri-2027: country unknown for "Kut" (no country or known city in the location (homepage domain suggests IQ, not used alone))

  ```yaml
  - edition: fscagri-2027
    country:   # IQ
    city: Kut
  ```

- icaib-2027: country unknown for "" (no location given)

  ```yaml
  - edition: icaib-2027
    country:   # ?
    city: 
  ```

- iccetaiwan-2027: country unknown for "Penghu" (no country or known city in the location)

  ```yaml
  - edition: iccetaiwan-2027
    country:   # ?
    city: Penghu
  ```

- iccsp-2027: country unknown for "Melmaruvathur" (no country or known city in the location (homepage domain suggests IN, not used alone))

  ```yaml
  - edition: iccsp-2027
    country:   # IN
    city: Melmaruvathur
  ```

- iccworkshops-2027: country unknown for "Washington" (no country or known city in the location)

  ```yaml
  - edition: iccworkshops-2027
    country:   # ?
    city: 
  ```

- icefea-2027: country unknown for "Changi Cove ,351 Cranwell Road" (no country or known city in the location)

  ```yaml
  - edition: icefea-2027
    country:   # ?
    city: Changi Cove
  ```

- icmu-2027: country unknown for "National Taiwan University" (no country or known city in the location)

  ```yaml
  - edition: icmu-2027
    country:   # ?
    city: National Taiwan University
  ```

- ict-2027: country unknown for "The Venue, Eglise Sacré Cœur Casablanca" (no country or known city in the location)

  ```yaml
  - edition: ict-2027
    country:   # ?
    city: The Venue
  ```

- ideahci-2027: country unknown for "RA Suites Simatupang" (no country or known city in the location)

  ```yaml
  - edition: ideahci-2027
    country:   # ?
    city: RA Suites Simatupang
  ```

- ieacon-2027: country unknown for "George Town Penang Island" (no country or known city in the location)

  ```yaml
  - edition: ieacon-2027
    country:   # ?
    city: George Town Penang Island
  ```

- iemcoms-2027: country unknown for "The Photovoltaic Institute" (no country or known city in the location (homepage domain suggests IN, not used alone))

  ```yaml
  - edition: iemcoms-2027
    country:   # IN
    city: The Photovoltaic Institute
  ```

- iemtronics-2027: country unknown for "Queen Marys University" (no country or known city in the location)

  ```yaml
  - edition: iemtronics-2027
    country:   # ?
    city: Queen Marys University
  ```

- imns-2027: country unknown for "New York" (no country or known city in the location)

  ```yaml
  - edition: imns-2027
    country:   # ?
    city: 
  ```

- iscc-2027: country unknown for "Argostoli" (no country or known city in the location)

  ```yaml
  - edition: iscc-2027
    country:   # ?
    city: Argostoli
  ```

- isit-2027: country unknown for "Sorrento" (no country or known city in the location)

  ```yaml
  - edition: isit-2027
    country:   # ?
    city: Sorrento
  ```

- jmcer-2027: country unknown for "" (no location given)

  ```yaml
  - edition: jmcer-2027
    country:   # ?
    city: 
  ```

- jomac-2028: country unknown for "" (no location given)

  ```yaml
  - edition: jomac-2028
    country:   # ?
    city: 
  ```

- radioelektronika-2027: country unknown for "Rajecké Teplice" (no country or known city in the location (homepage domain suggests SK, not used alone))

  ```yaml
  - edition: radioelektronika-2027
    country:   # SK
    city: Rajecké Teplice
  ```

- siml-2027: country unknown for "Bali International Muhammadiyah University (Hybrid)" (no country or known city in the location (homepage domain suggests ID, not used alone))

  ```yaml
  - edition: siml-2027
    country:   # ID
    city: Bali International Muhammadiyah University
  ```

- sncsj-2027: country unknown for "" (no location given)

  ```yaml
  - edition: sncsj-2027
    country:   # ?
    city: 
  ```

- splitech-2027: country unknown for "Split and Bol (island of Brac)" (no country or known city in the location)

  ```yaml
  - edition: splitech-2027
    country:   # ?
    city: Split and Bol
  ```

- tdptest-2030: country unknown for "" (no location given)

  ```yaml
  - edition: tdptest-2030
    country:   # ?
    city: 
  ```

- tensymp-2027: country unknown for "Faculty of Engineering, University of Peradeniya" (no country or known city in the location (homepage domain suggests LK, not used alone))

  ```yaml
  - edition: tensymp-2027
    country:   # LK
    city: Faculty of Engineering
  ```

- testalice-2027: country unknown for "" (no location given)

  ```yaml
  - edition: testalice-2027
    country:   # ?
    city: 
  ```

- thejbsir-2029: country unknown for "" (no location given)

  ```yaml
  - edition: thejbsir-2029
    country:   # ?
    city: 
  ```

- thejccer-2029: country unknown for "" (no location given)

  ```yaml
  - edition: thejccer-2029
    country:   # ?
    city: 
  ```

- thejcser-2029: country unknown for "" (no location given)

  ```yaml
  - edition: thejcser-2029
    country:   # ?
    city: 
  ```

- thejeer-2029: country unknown for "" (no location given)

  ```yaml
  - edition: thejeer-2029
    country:   # ?
    city: 
  ```

- thejics-2029: country unknown for "" (no location given)

  ```yaml
  - edition: thejics-2029
    country:   # ?
    city: 
  ```

- thejmldl-2029: country unknown for "" (no location given)

  ```yaml
  - edition: thejmldl-2029
    country:   # ?
    city: 
  ```

- thejmm-2029: country unknown for "" (no location given)

  ```yaml
  - edition: thejmm-2029
    country:   # ?
    city: 
  ```

- thejpcm-2029: country unknown for "" (no location given)

  ```yaml
  - edition: thejpcm-2029
    country:   # ?
    city: 
  ```

- thejrr-2029: country unknown for "" (no location given)

  ```yaml
  - edition: thejrr-2029
    country:   # ?
    city: 
  ```

- wamicon-2027: country unknown for "Cocoa Beach" (no country or known city in the location)

  ```yaml
  - edition: wamicon-2027
    country:   # ?
    city: Cocoa Beach
  ```

- wiopt-2027: country unknown for "Sophia-Antipolis" (no country or known city in the location (homepage domain suggests IO, not used alone))

  ```yaml
  - edition: wiopt-2027
    country:   # IO
    city: Sophia-Antipolis
  ```

### Topics unknown (94 new)

- aect-2027: no topic for "International Conference on Emergent Computing Technologies 2027"

  ```yaml
  - edition: aect-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- aeithvdc-2027: no topic for "2027 AEIT HVDC International Conference (AEIT HVDC)"

  ```yaml
  - edition: aeithvdc-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- ajcc-2027: no topic for "The 2027 Asia Joint Conference on Computing and Electrical Technologies"

  ```yaml
  - edition: ajcc-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- beadmdcp-2027: no topic for "BEAD Supplemental Deployment Challenge Process for Maryland"

  ```yaml
  - edition: beadmdcp-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- biosmart-2027: no topic for "2027 8th International Conference on Bio-engineering for Smart Technologies (BioSMART)"

  ```yaml
  - edition: biosmart-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- cist-2027: no topic for "2027 IEEE 9th Congress on Information Science and Technology"

  ```yaml
  - edition: cist-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- cogsima-2027: no topic for "2027 IEEE Conference on Cognitive and Computational Aspects of Situation Management (CogSIMA)"

  ```yaml
  - edition: cogsima-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- concapan-2027: no topic for "2027 IEEE 45th Central America and Panama Convention (CONCAPAN XLV)"

  ```yaml
  - edition: concapan-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- confirm-2027: no topic for "2027 International Conference on Information Resources Management"

  ```yaml
  - edition: confirm-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- cosite-2027: no topic for "2027 5th International Conference on Computer System, Information Technology, and Electrical Engineering (COSITE)"

  ```yaml
  - edition: cosite-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- dental-2027: no topic for "12th Edition of International Conference on Dental Innovations and Technologies (Dental 2027)"

  ```yaml
  - edition: dental-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- eaaop8-2027: no topic for "8th International Conference on Environmental Applications of Advanced Oxidation Processes (EAAOP-8) 2027"

  ```yaml
  - edition: eaaop8-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- ebrc-2027: no topic for "European Business Research Conference 2027"

  ```yaml
  - edition: ebrc-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- ece-2027: no topic for "3rd International Conference on Electronic and Computer Engineering (ECE2027)"

  ```yaml
  - edition: ece-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- eecsi-2027: no topic for "2027 14th International Conference on Electrical Engineering, Computer Science and Informatics (EECSI)"

  ```yaml
  - edition: eecsi-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- eidt-2027: no topic for "Third International Conference on Explainable Intelligence in Digital Twins 2027"

  ```yaml
  - edition: eidt-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- eirtm-2027: no topic for "European Congress on Interdisciplinary Research in Technology 2027"

  ```yaml
  - edition: eirtm-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

- etecom-2027: no topic for "2027 International Conference on Emerging Trends in Engineering and Computing (ETECOM)"

  ```yaml
  - edition: etecom-2027
    topics: []   # ids from data/taxonomy/topics.yaml
  ```

…and 76 more new entries in `data/review/queue.json`.

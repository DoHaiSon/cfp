# About CFP Tracker

CFP Tracker puts the calls for papers of conferences and workshops on one calendar, with deadline extensions and conference rankings. It is a static site on GitHub Pages, made by [Do Hai Son](https://dohaison.github.io/) as a non-commercial research project ([research purpose](RESEARCH.md)).

## How the data is made

Every Monday a GitHub Actions workflow collects public listings from every source at the same time, merges the records of the same event, finds its country, topics and publisher, and joins it with the ranking tables. Every change to a deadline is kept, so the site can show when and how often a date was extended. A run that reads far fewer events than the last one, or a build that would leave the site empty or much smaller, publishes nothing, and the last good site stays online. The pipeline and its tests are in [`pipeline/`](../pipeline), the data model in [DATA_MODEL.md](DATA_MODEL.md).

## Sources

- Calls for papers: WikiCFP, OpenReview, EDAS and EasyChair (only copies saved by hand, when someone uploads them), public deadline lists (ccfddl, AI Deadlines and the [IEEE Conference Calendar](https://github.com/klb2/conference-calendar) by Karl-Ludwig Besser, GPL-3.0), [Conference Partner (myhuiban.com)](https://www.myhuiban.com) and the conference websites. See [`docs/sources/`](sources), and [RESEARCH.md](RESEARCH.md) for the project's research purpose and how it treats each source.
- Rankings: the [CORE / ICORE conference portal](https://portal.core.edu.au/conf-ranks/) (ICORE 2026 and CORE 2008 to 2023) and ERA 2010. A conference card shows only the tables that list it.
- Qualis 2012 and MSAR 2014: taken from [conferenceranks.com](http://www.conferenceranks.com/) by B. Schauerte, retrieved on 17 December 2026. Qualis 2012 is the CAPES (Brazil) conference list, ranked A1 to B5. MSAR 2014 is the Microsoft Academic Search field rating of each conference, shown as "Field rating N" and not used in the rank filter. The official copies are no longer online.
- Places: [GeoNames](https://www.geonames.org/), under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- Calendar icons: [Simple Icons](https://simpleicons.org/), under CC0 1.0.

## Add to calendar

Apple Calendar, Google Calendar and Outlook subscribe to the calendar of the conference series, so every date lands at once and later extensions follow. Download .ics saves the dates of one edition as a file.

## Licence

The code is under the [GNU General Public License v3 or later](../LICENSE). The data keeps the terms of its sources. See also the [disclaimer](../DISCLAIMER.md).

# Dataset card

**Status:** completed official-geodata experiment. Official sources, polygon schema, attribute categories, WMS capabilities and coverage were inspected; the development pilot was reviewed before full generation. The [original provenance](../results/evidence/dataset/provenance.json), [generation audit](../results/evidence/dataset/audit.json) and [full manifest (gzip)](../results/evidence/dataset/manifest.csv.gz) identify the exact dataset used by all three models.

## Sources

- State of NRW, HWRM-RL data, HQ100-Ueberschwemmungsgrenzen_EPSG25832_Shape.zip: https://www.opengeodata.nrw.de/produkte/umwelt_klima/wasser/hochwasser/hwrm/ (portal listed update 2026-12-03; 163.4 MB). Metadata archive HWRM_meta.zip at the same directory. DL-DE Zero 2.0.
- GovData metadata for HQ100: https://data.gov.de/suche/daten/kartenlayer-hochwasser-gefahrenkarte-nrw-mittlere-wahrscheinlichkeit-hq100
- Geobasis NRW, Amtliche Basiskarte NW 1:5 000 Farbe: https://data.gov.de/suche/daten/amtliche-basiskarte-nw-1-5-000-farbec7293 ; WMS https://www.wms.nrw.de/geobasis/wms_nw_abk ; WMS license metadata https://www.distributions.informationgrid.eu/trefferanzeige?docuuid=281dec59-e324-4ed7-b9dc-6a38854872ac . DL-DE Zero 2.0.
- Geobasis NRW, Digitale Verwaltungsgrenzen (DVG1): https://www.opengeodata.nrw.de/produkte/geobasis/vkg/dvg/dvg1/ ; download dvg1_EPSG25832_Shape.zip. DL-DE Zero 2.0. Used solely as a coverage constraint, with a 25 m margin.
- License text: https://www.govdata.de/dl-de/zero-2-0

Metadata reviewed 2026-12-09. [Successful source inspection](https://github.com/Lycidas91/applied-ai-public-administration/actions/runs/48208225826) confirmed the shapefile layer `ueberflutungsgrenzen_mittlere_wahrscheinlichkeit` (Polygon, EPSG:25832; fields `ueberflutu`, `szenario`) and ABK color layer `nw_abk_col`. A [second inspection](https://github.com/Lycidas91/applied-ai-public-administration/actions/runs/48208446913) read the actual attributes: 9,957 records are `ueberflutet (blau)` and 31,762 are `geschuetzt (gelb)`; all 41,719 have `szenario = mittlere Wahrscheinlichkeit`. The experiment includes only the blue polygons; counts are source features, not independent sites. Outside means outside the selected blue footprint only, not flood-safe or legally permissible.

### Source snapshot used for training and evaluation

The following SHA-256 values match the original full-run record and the retained input files. The pilot recorded the same four digests.

| Resource | SHA-256 / selection |
| --- | --- |
| HQ100 ZIP | `572c7d29de11bb1cfd2ccad70211b78041a2596e44b9a4daa35c4fcaa59de75b` |
| HWRM metadata ZIP | `6c1e5a867e40adbaf722407ed7b7a6ea453cd81e6713f4a5c7e5643edb386f48` |
| ABK WMS capabilities | `11bc9b05c20dc2fd5efba704edbd6b02dfb7c465940b87eb3d7eafe20891808c` |
| DVG1 ZIP | `9754ff0089f757a6a631ac4e715c2c793efa6d239aed1253a0db9afa04aca93e` |
| DVG1 layer | `dvg1bld_nw` (one polygon record; area approx. 34,096.65 km²) |

The WMS capabilities digest identifies the service description. Individual map images have separate hashes in the manifest. A future WMS request can return different cartography.

## Development pilot

The [first completed development pilot](https://github.com/Lycidas91/applied-ai-public-administration/actions/runs/48301870327) revealed blank areas at the apparent ABK coverage boundary. It was not approved. DVG1 coverage filtering was added before inspecting final validation/test geography. The [accepted repeat pilot](https://github.com/Lycidas91/applied-ai-public-administration/actions/runs/48305279615) generated 180 regular images and ten challenge images from 30 future-training base maps, excluded 123 candidate tiles for coverage, and passed the coverage audit. All five supplied pilot contact sheets were visually reviewed. [Original pilot overview](../results/figures/pilot_contact_sheet.webp) shows six base maps, one triplet each. The development sample is not a model performance result.

## Final dataset

Real official base maps and inundation polygons, fictional rectangular proposals, not actual submissions. Geometry supplies overlap labels. Each base map contributes two matched triplets. Raster masks: proposal, flood, buffered relevance. No personal applicant records used. Tiles are 1,024 m square at 512 × 512 pixels.

| Split | Images | Base maps | Blocks | Per class |
| --- | ---: | ---: | ---: | ---: |
| Train | 4,200 | 700 | 58 | 1,400 |
| Validation | 900 | 150 | 17 | 300 |
| Test | 900 | 150 | 13 | 300 |
| Challenge | 300 | 150 (test geography) | same test blocks | partial only |

All 6,000 regular and 300 challenge images were generated. The generation audit records geographic block and base-map disjointness, no cross-split tile overlap, balanced classes per tile and complete DVG1 coverage. It examined 13,146 candidate tiles, accepting 1,000 (7.61%). The [original audit](../results/evidence/dataset/audit.json) includes balance and position statistics. Mean flood coverage is equal across classes at 33.15%; the distribution is selected and not representative of actual permitting data.

## Reproducibility

All three run records report final dataset manifest SHA-256 `c413d75f990f1a3399da8eb01baded0ed4791a8e9d44bc168036f5db4051ec97`. Source versions can change; store the original source archives, metadata, checksums, WMS capabilities, cached raster tiles (data/raw/tiles), generation configuration, manifest, geometry WKT and hashes locally. The generator records exact image and mask hashes. Full data and masks are not put into Git. The compressed manifest expands to the original CSV bytes. Its rows include the split, projected bounds, proposal geometry, reference label and SHA-256 of each referenced image and mask. The [checkpoint re-evaluation](../results/re-evaluation.md) describes the checks against the retained files.

Generated samples and figures are attributed to the respective official NRW data providers. The MIT license covers original code, not third-party data or weights. Synthetic smoke data are explicitly marked and isolated. See [results](../results/summary.md) and [limitations](../docs/limitations.md).

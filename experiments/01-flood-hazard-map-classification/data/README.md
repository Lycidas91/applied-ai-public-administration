# Dataset card

**Status:** official metadata, source archive, polygon schema, attribute categories and WMS capabilities checked; real-map quality requires final pilot review. No official-data sample or measured dataset statistics are yet included.

## Sources

- State of NRW, HWRM-RL data, HQ100-Ueberschwemmungsgrenzen_EPSG25832_Shape.zip: https://www.opengeodata.nrw.de/produkte/umwelt_klima/wasser/hochwasser/hwrm/ (portal lists update 2026-12-03; 163.4 MB). Metadata archive HWRM_meta.zip at the same directory. DL-DE Zero 2.0.
- GovData metadata for HQ100: https://data.gov.de/suche/daten/kartenlayer-hochwasser-gefahrenkarte-nrw-mittlere-wahrscheinlichkeit-hq100
- Geobasis NRW, Amtliche Basiskarte NW 1:5 000 Farbe: https://data.gov.de/suche/daten/amtliche-basiskarte-nw-1-5-000-farbec7293 ; WMS https://www.wms.nrw.de/geobasis/wms_nw_abk ; WMS license metadata https://www.distributions.informationgrid.eu/trefferanzeige?docuuid=281dec59-e324-4ed7-b9dc-6a38854872ac . DL-DE Zero 2.0.
- Geobasis NRW, Digitale Verwaltungsgrenzen (DVG1, high-density statewide polygons): https://www.opengeodata.nrw.de/produkte/geobasis/vkg/dvg/dvg1/ ; download dvg1_EPSG25832_Shape.zip. DL-DE Zero 2.0. Used solely as a coverage constraint, with a 25 m margin. Its archive checksum, selected layer and area are recorded in provenance.
- License text: https://www.govdata.de/dl-de/zero-2-0

Metadata reviewed 2026-12-09. [Successful source inspection](https://github.com/Lycidas91/applied-ai-public-administration/actions/runs/48208225826) confirmed the shapefile layer `ueberflutungsgrenzen_mittlere_wahrscheinlichkeit` (Polygon, EPSG:25832; fields `ueberflutu`, `szenario`) and ABK color layer `nw_abk_col`. A [second inspection](https://github.com/Lycidas91/applied-ai-public-administration/actions/runs/48208446913) read the actual attributes: 9,957 records are `ueberflutet (blau)` and 31,762 are `geschuetzt (gelb)`; all 41,719 have `szenario = mittlere Wahrscheinlichkeit`. The experiment **includes only the blue polygons**, excluding the yellow protected category. These are counts of source features, not counts of independent sites. The exact filter and color WMS layer are pinned in the configuration. SHA-256 of inspected HQ100 ZIP: `572c7d29de11bb1cfd2ccad70211b78041a2596e44b9a4daa35c4fcaa59de75b`. Archive versions and checksums are recorded again for each generation; changed sources require a new inspection and pilot. Review actual images for coverage and legibility. The outside class means outside the selected blue footprint only, not flood-safe or legally permissible.

## Development pilot

The [first completed development pilot](https://github.com/Lycidas91/applied-ai-public-administration/actions/runs/48301870327) generated 180 balanced main images from 30 base maps plus 10 challenge images. Manual inspection of the contact sheet identified blank areas at the apparent ABK coverage boundary. It was not approved for full generation. DVG1 geographic coverage filtering and a repeat pilot were added before examining any final validation/test geography. The development sample is not a model performance result.

## Composition

Real official base maps and inundation polygons; fictional rectangular proposals, not actual submissions. Geometry supplies overlap labels. Each base map contributes two matched triplets. Raster masks: proposal, flood, buffered relevance. Separate challenge set for near-boundary overlaps when obtainable. No personal applicant records used.

## Reproducibility

Store the original source archive and metadata, checksums, WMS capability snapshot, cached raster tiles (data/raw/tiles), generation configuration, manifest, geometry WKT and hashes locally. The generator records exact image and mask checksums and reuses cached base map tiles. Do not put bulk data into Git history. Generated samples may be distributed only after confirming the actual resource licenses and checking the output; attribute providers voluntarily. The MIT license covers original code, not third-party data or weights.

Synthetic smoke data are explicitly marked and isolated. They test software behavior only.

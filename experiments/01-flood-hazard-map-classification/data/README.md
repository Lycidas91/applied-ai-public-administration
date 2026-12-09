# Dataset card

**Status:** official metadata, source archive polygon schema and WMS capabilities checked; attribute semantics and generated maps require final verification in the pilot. No official-data sample or measured dataset statistics are yet included.

## Sources

- State of NRW, HWRM-RL data, HQ100-Ueberschwemmungsgrenzen_EPSG25832_Shape.zip: https://www.opengeodata.nrw.de/produkte/umwelt_klima/wasser/hochwasser/hwrm/ (portal lists update 2026-12-03; 163.4 MB). Metadata archive HWRM_meta.zip at the same directory. DL-DE Zero 2.0.
- GovData metadata for HQ100: https://data.gov.de/suche/daten/kartenlayer-hochwasser-gefahrenkarte-nrw-mittlere-wahrscheinlichkeit-hq100
- Geobasis NRW, Amtliche Basiskarte NW 1:5 000 Farbe: https://data.gov.de/suche/daten/amtliche-basiskarte-nw-1-5-000-farbec7293 ; WMS https://www.wms.nrw.de/geobasis/wms_nw_abk ; WMS license metadata https://www.distributions.informationgrid.eu/trefferanzeige?docuuid=281dec59-e324-4ed7-b9dc-6a38854872ac . DL-DE Zero 2.0.
- License text: https://www.govdata.de/dl-de/zero-2-0

Metadata reviewed 2026-12-09. [Successful source inspection](https://github.com/Lycidas91/applied-ai-public-administration/actions/runs/48208225826) confirmed the shapefile layer `ueberflutungsgrenzen_mittlere_wahrscheinlichkeit` (Polygon, EPSG:25832; fields `ueberflutu`, `szenario`) and ABK color layer `nw_abk_col`. Verify the exact selected polygon layer represents the intended inundation footprint, not line-only boundaries, depth, protected areas or a legally designated floodplain. If the archive cannot supply that geometry, stop and identify an appropriate licensed polygon source; do not silently polygonize arbitrary lines. Select the ABK color layer from capabilities and record any source substitutions. Review actual images for coverage and legibility.

## Composition

Real official base maps and inundation polygons; fictional rectangular proposals, not actual submissions. Geometry supplies overlap labels. Each base map contributes two matched triplets. Raster masks: proposal, flood, buffered relevance. Separate challenge set for near-boundary overlaps when obtainable. No personal applicant records used.

## Reproducibility

Store the original source archive and metadata, checksums, WMS capability snapshot, cached raster tiles (data/raw/tiles), generation configuration, manifest, geometry WKT and hashes locally. The generator records exact image and mask checksums and reuses cached base map tiles. Do not put bulk data into Git history. Generated samples may be distributed only after confirming the actual resource licenses and checking the output; attribute providers voluntarily. The MIT license covers original code, not third-party data or weights.

Synthetic smoke data are explicitly marked and isolated. They test software behavior only.

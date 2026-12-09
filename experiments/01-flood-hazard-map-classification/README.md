# 01 | Explainable AI for Flood Hazard Map Classification

**Status:** implementation and validation in progress. No measured official-data results are published yet.

## Motivation

Administrative applications often contain raster maps rather than machine-readable geometry. This educational experiment asks whether a neural image classifier can recognize the relation between a fictional proposal and a mapped HQ100 inundation area, and whether its explanations provide useful evidence of relevant image features.

This is not flood prediction or a legal floodplain determination. Where the source geometries are available, deterministic GIS intersection is the appropriate solution. The neural network is intentionally restricted to RGB images.

## Design

Real North Rhine-Westphalian official base maps (ABK) and HQ100 blue modeled inundation geometry are combined with synthetic proposal footprints. Yellow protected areas are excluded; the outside class refers only to the selected blue footprint. Classes: outside (0), partial overlap (1), fully inside (2). All classes occur on each base map. Geographically disjoint blocks prevent near-duplicate leakage; geometry defines reference labels and masks but is never passed to the classifier.

Target: 1,000 base maps, six variants each, 512 × 512 pixels, 1,024 m extent. ResNet18 with ImageNet initialization, head training followed by layer4 fine-tuning, three fixed seeds, Macro-F1 as the primary metric. Grad-CAM, regional attribution, occlusion, controlled counterfactuals and an untrained-model sanity check complement classification metrics.

Read the [research protocol](docs/methodology.md), [dataset card](data/README.md), [model card](docs/model-card.md), [limitations](docs/limitations.md) and [references](docs/references.md) before running the official-data experiment.

## Reproduce

From the repository root:

```bash
cd experiments/01-flood-hazard-map-classification
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pytest -q
```

A small synthetic fixture is for software verification only, never a substitute for official-data research:

```bash
python -m src.generate_dataset --synthetic --out data/smoke
python -m src.train --smoke --data data/smoke --out results/smoke
python -m src.evaluate --data data/smoke --out results/smoke
python -m src.explainability --data data/smoke --out results/smoke --limit 3
python -m src.robustness --data data/smoke --out results/smoke --limit 3
python -m src.report --data data/smoke --out results/smoke
```

For official data, first run source inspection. The optional [Official data inspection workflow](../../.github/workflows/official-data-inspection.yml) also runs this command on a GitHub-hosted runner and retains the layer report and source metadata. It is separate from network-independent software CI:

```bash
python -m src.generate_dataset --inspect
```

Inspect the downloaded metadata and layer schema, identify the intended **polygon** resource and ABK color layer, and review the licensing and data coverage. If necessary supply the local polygon resource using `--flood` and the WMS layer with `--wms-layer`. The real-data command deliberately requires an explicit source confirmation:

```bash
python -m src.generate_dataset --confirm-source --pilot --out data/pilot
```

Review all pilot contact sheets (up to five PNG pages covering the 30 maps), source manifest, class balance, spatial split and geometrically unambiguous labels. Check that the coverage audit confirms every tile is inside the official DVG1 footprint with a 25 m margin. The optional [Official map pilot workflow](../../.github/workflows/official-map-pilot.yml) generates the same 30-map pilot and retains the data and provenance as a downloadable artifact. The pilot uses only blocks assigned to future training, never final validation or test blocks. After documenting that review, generate the full dataset with the same verified source parameters. The generator verifies the existing pilot manifest and source checksums before proceeding (use `--pilot-dir` if stored elsewhere):

```bash
python -m src.generate_dataset --confirm-source --approve-pilot --out data/generated
python -m src.train
python -m src.evaluate
python -m src.explainability
python -m src.robustness
python -m src.report
```

The generator prints source preparation and per-tile geometry/WMS timings, and writes a partial manifest after each accepted tile. An interrupted run is not an approved dataset. Cached source archives and ABK tiles can be reused with a new output directory. The generator refuses to overwrite an existing dataset. Use a new output directory for another version. Pin the source archive, cached base map tiles, manifest and configuration to reproduce a particular data release. The full pipeline is intended for local GPU execution; CI uses only a small synthetic fixture, no live data or pretrained weights.

## Results

See [results](results/README.md). Metrics and plots are generated by the evaluation modules. No placeholder accuracy or invented heatmaps are reported.

The notebooks provide a guided walkthrough; Python modules remain the single source of implementation logic.

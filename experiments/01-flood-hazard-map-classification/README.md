# 01 | Explainable AI for Flood Hazard Map Classification

**Status:** completed measured experiment, with documented limitations and an archived evidence package. The final dataset is identified by its original manifest. The exact training commit was not recorded.

## Motivation

Administrative applications often contain raster maps rather than machine-readable geometry. Can a neural image classifier identify the spatial relation between a fictional proposal and a mapped HQ100 inundation area? What can its explanations tell us about the image information behind its classifications?

This is a controlled educational research project, not flood prediction or a legal floodplain determination. Where the source geometries are available, deterministic GIS intersection is the appropriate solution. The neural network is intentionally restricted to RGB images.

![Original test example: unchanged map and proposal shape, changed proposal position, correct outside-to-partial predictions](results/figures/05_counterfactual_pair.png)

*An actual controlled test pair from the experiment: the red outline marks a fictional proposal, and blue shading marks the selected mapped HQ100 inundation area. Only the proposal's position changes.*

## Main results

| Finding | Measured result |
| --- | ---: |
| Held-out accuracy (3 seeds, mean ± sample SD) | **96.52% ± 0.36 pp** |
| Held-out Macro-F1 | 0.9651 ± 0.0036 |
| Majority / histogram baseline accuracy | 33.33% / 33.56% |
| False outside among affected regular cases | 1.56% |
| Mean Grad-CAM enrichment in the local reference region | 9.39× uniform |
| Both predictions correct after proposal relocation | 96.89% |
| Unchanged prediction after distant background edit | 100.00% |
| Unchanged prediction after reduced blue overlay opacity | 91.00% |
| Recall on deliberately difficult partial-overlap cases | **44.56%** |

The numerical results come from the full evaluation. The displayed cases illustrate individual predictions. Three trained models evaluated the same geographically held-out 900 images plus 300 partial-only challenge images. Results do not generalize automatically beyond the controlled map style and sample.

**[Read the full scientific results and limitations](results/summary.md)** · **[Original figures and selected cases](results/figures/README.md)** · **[Recorded evidence](results/evidence/README.md)**

### Why explanations require scrutiny

![Reference partial, incorrect outside prediction, trained and untrained Grad-CAM, and true-class map](results/figures/03_incorrect_partial_gradcam.png)

*Actual failure case (seed 2026, map_00925_01_02). The model highlights a plausible area yet predicts outside instead of partial. A visually plausible explanation is not proof of correct reasoning.*

## Design

Real North Rhine-Westphalian official base maps (ABK) and HQ100 blue modeled inundation geometry are combined with synthetic proposal footprints. Yellow protected areas are excluded; the outside class refers only to the selected blue footprint, not flood safety. Classes: outside (0), partial overlap (1), fully inside (2). All classes occur on each base map. Geographically disjoint blocks prevent identical and overlapping tiles across splits; geometry defines reference labels and masks but is never passed to the classifier.

1,000 base maps, six variants each, 512 × 512 pixels, 1,024 m extent; 4,200 training, 900 validation, 900 test, plus 300 challenge images. ResNet18 with ImageNet initialization, head training followed by layer4 fine-tuning, three fixed seeds, Macro-F1 as the primary metric. Grad-CAM, regional attribution, occlusion, controlled counterfactuals and an untrained-model sanity check complement classification metrics.

Read the [research protocol](docs/methodology.md), [dataset card](data/README.md), [model card](docs/model-card.md), [limitations](docs/limitations.md) and [references](docs/references.md).

## Reproduce

From the repository root:

```bash
cd experiments/01-flood-hazard-map-classification
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pytest -q
python -m src.verify_evidence
```

The evidence verifier uses only the Python standard library: it checks all archived file hashes and recalculates headline measurements from recorded CSVs without model weights, geodata or GPU. It verifies the evidence, not an independent reproduction of model behavior. For CUDA training, install the matching PyTorch and torchvision wheels for the local platform; the measured run used torch 2.5.1+cu124 and torchvision 0.20.1+cu124. If reusing an existing Jupyter environment, check package compatibility; the actual run used JupyterLab 4.6.7.

A small synthetic fixture is for software verification only, never a substitute for official-data research:

```bash
python -m src.generate_dataset --synthetic --out data/smoke
python -m src.train --smoke --data data/smoke --out results/smoke
python -m src.evaluate --data data/smoke --out results/smoke
python -m src.explainability --data data/smoke --out results/smoke --limit 3
python -m src.robustness --data data/smoke --out results/smoke --limit 3
python -m src.report --data data/smoke --out results/smoke
```

For official data, first run source inspection:

```bash
python -m src.generate_dataset --inspect
python -m src.generate_dataset --confirm-source --pilot --out data/pilot
```

Inspect source metadata, licenses, and the five pilot contact sheets. Verify complete DVG1 coverage and label validity before approving the pilot. The [source inspection](../../.github/workflows/official-data-inspection.yml) and [pilot workflow](../../.github/workflows/official-map-pilot.yml) are optional GitHub-hosted data preparation checks. The pilot uses only future training geography. The generator verifies source and pilot manifest hashes before creating the full dataset.

```bash
python -m src.generate_dataset --confirm-source --approve-pilot --out data/generated
python -m src.train --device cuda
python -m src.evaluate
python -m src.explainability
python -m src.robustness
python -m src.report
```

Use CPU or a suitable CUDA device as appropriate. The generator refuses to overwrite an existing dataset and prints per-tile timing. Training/evaluation write to `results/full/`, excluded from Git. The archive under `results/evidence/` preserves measured outputs from the original experiment. Preserve the exact source archives, tile cache, full manifest, provenance, checkpoint files and configuration for bit-level reproduction. The [original provenance](results/evidence/dataset/provenance.json), [full manifest (gzip)](results/evidence/dataset/manifest.csv.gz) and [fresh evaluation of the saved checkpoints](results/re-evaluation.md) document the measured dataset and results. The exact training commit remains unknown.

The two notebooks guide readers through dataset and model logic. The Python modules remain the single source of implementation logic.

## Data licensing

Cartographic data: Land NRW / Geobasis NRW (ABK and DVG1) and official NRW HWRM datasets, DL-DE Zero 2.0. Fictional proposals and overlays are experimental additions. The code is MIT-licensed; data and pretrained weights retain their own terms. See the [dataset card](data/README.md).

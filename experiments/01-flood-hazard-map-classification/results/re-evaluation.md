# Re-evaluation of the saved models

On 9 December 2026 the full evaluation was restarted in an empty output directory using the [reviewed source revision](https://github.com/Lycidas91/applied-ai-public-administration/commit/e8e03925771cc76451fcdac8c4ede5e09e5baec7). The three original checkpoints were evaluated on the retained maps using the local RTX 4060 Ti and PyTorch 2.5.1+cu124. Training and model selection had already finished. Each seed saw the same 900 regular test images and the same 300 partial-overlap challenge images.

## What reproduced

| Fresh computation | Comparison with the archived run |
| --- | --- |
| Majority and RGB-histogram baselines, ResNet18 classification and geographic block bootstrap | All per-image class predictions and scores, per-seed metrics, intervals and baseline outputs matched. Mean regular accuracy was 96.52%, Macro-F1 was 0.9651 and partial recall on the challenge was 44.56%. |
| Grad-CAM and the untrained-network control | All 2,700 model–image rows and selected-case tables matched. Mean positive attribution density inside the buffered proposal was 9.39 times the uniform reference. |
| Sliding-window occlusion | All 270 rows matched. Masking windows near the proposal reduced the target logit more than distant windows on 241 of 270 model–image evaluations. |
| Relocation, distant background patches and overlay opacity | All 2,700 intervention rows matched. Reducing blue opacity from 0.48 to 0.36 lowered accuracy on that subset from 98.33% to 89.78%. |

A byte comparison covered 31 regenerated files: the baselines, classification aggregates and generated report, plus nine classification, attribution, case-selection and intervention files per seed. All 31 matched. The comparison excludes files carried into the run, including training histories.

The ten Python modules retained alongside the training data and the experiment configuration match the reviewed GitHub source after normalizing line endings. This ties the local copy to specific source content while leaving the exact revision at training time unknown.

## Which data were checked

The [original provenance](evidence/dataset/provenance.json) was recovered from the full dataset directory. The SHA-256 of the decompressed [manifest](evidence/dataset/manifest.csv.gz) agrees with the provenance and the metadata of all three checkpoints. The retained HQ100, HWRM metadata and DVG1 archives and the ABK capabilities document match their recorded digests. All 20,900 distinct map, rendered-image and mask files referenced by the manifest passed their individual SHA-256 checks.

The original [generation audit](evidence/dataset/audit.json) agrees with the earlier transcription. Rechecking the manifest confirmed disjoint base maps and spatial blocks across the three regular splits, no overlapping map tiles between splits, and two regular examples of every class per base map. The challenge shares its 150 base maps with the regular test split.

The provenance lists 82 training, 18 validation and 17 test blocks assigned before map selection. The manifest contains accepted maps from 58, 17 and 13 of those blocks respectively. The 13 populated test blocks are the sampling units for the reported bootstrap intervals.

An additional GIS check intersected each saved proposal geometry with the selected blue HQ100 polygons from the original source archive. All 6,300 class labels agreed. The maximum absolute difference in overlap fraction was 3.08 × 10⁻¹². All 1,000 tile footprints, extended by the specified 25 m margin, fell inside the retained DVG1 coverage geometry.

## Repeating the checks

From the experiment directory, `python -m src.verify_evidence` uses the Python standard library to verify the archived evidence, join prediction IDs and reference labels to the final manifest, and recompute the published aggregate.

For full inference, the original generated dataset and local weights are required. In a fresh output directory create `seed_42`, `seed_123` and `seed_2026`. Copy each seed's original `checkpoint.pt`, `run.json`, `history.csv` and `git_commit.txt` into its corresponding directory. With the experiment dependencies installed, run the following commands, replacing the two paths with your directories.

```bash
python -m src.evaluate --data PATH_TO_DATA --out PATH_TO_OUTPUT
python -m src.explainability --data PATH_TO_DATA --out PATH_TO_OUTPUT
python -m src.robustness --data PATH_TO_DATA --out PATH_TO_OUTPUT
python -m src.report --data PATH_TO_DATA --out PATH_TO_OUTPUT
```

| Seed | SHA-256 of the checkpoint used |
| --- | --- |
| 42 | `7ac2e65f0ddbbcf2dc780a29b51421c794f5f77c27d30462cd81621a610aa616` |
| 123 | `28b6f80dd5cd12739099be61839cbd46716c91055dcd60d4a81451e456693b25` |
| 2026 | `5c59ba3dc4c54e961d20ce1c722e441732ce2d1b36fe205cc4cc2689ce8e40aa` |

## Interpretation for an external reader

The published evidence supports a controlled image-classification experiment. Exact inference results can be reproduced with the retained inputs. A reader cloning the repository can independently verify the recorded measurements and underlying labels in the manifest. Repeating inference from that clone alone requires obtaining the original images and trained weights. The exact Git revision used in training was not captured.

The same geographic split and cartographic style are reused throughout. The 300 challenge images expose a substantial loss of sensitivity near boundaries. In 22 cases, rasterization turns a genuine fractional geometric overlap into 0% or 100% in the masks. Across the other 278 cases partial recall is still only 47.12%. The red outline and the blue overlay both occur near the reference region, so localized activation alone cannot establish that the network computes geometric overlap. Transfer to actual application maps remains an open empirical question.


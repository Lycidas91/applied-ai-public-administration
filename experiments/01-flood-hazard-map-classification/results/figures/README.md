# Original figures and case gallery

These files are original exported visualizations, preserved byte-for-byte from the result archive (except the pilot overview, supplied separately by the operator as WebP). All are checksum-verified. They are measured experiment outputs, not synthetic illustrations. The map data are from Land NRW / Geobasis NRW and the NRW HWRM datasets (DL-DE Zero 2.0). Proposal outlines are fictional.

The five examples below are a documented illustrative selection from the predeclared gallery after evaluation, not a statistically representative subsample. All 27 preselected case IDs and their metrics can be inspected in the per-seed `xai/selected_cases.csv` files in [evidence](../evidence/README.md).

## Data generation

[Actual pilot contact sheet (six of the 30 basemaps, three classes each)](pilot_contact_sheet.webp). This is a development sample, not the held-out test set.

## Training and quantitative evaluation (all three runs)

| Seed | Learning curve | Confusion matrix | Regional enrichment |
| --- | --- | --- | --- |
| 42 | [PNG](seed_42_learning_curves.png) | [PNG](seed_42_confusion_matrix.png) | [PNG](seed_42_enrichment.png) |
| 123 | [PNG](seed_123_learning_curves.png) | [PNG](seed_123_confusion_matrix.png) | [PNG](seed_123_enrichment.png) |
| 2026 | [PNG](seed_2026_learning_curves.png) | [PNG](seed_2026_confusion_matrix.png) | [PNG](seed_2026_enrichment.png) |

## 1. Correct classification with localized attribution

![Seed 42 partial case, localized Grad-CAM](01_correct_partial_gradcam.png)

Seed 42, `map_00861_00_02`. Reference partial, prediction partial. Regional enrichment 12.1021×. Original archive: `seed_42/xai/map_00861_00_02_gradcam.png`.

## 2. Correct classification with distant attribution

![Seed 42 outside case, distant Grad-CAM activation](02_correct_outside_distant_heatmap.png)

Seed 42, `map_00928_01_02`. Reference outside, prediction outside. Regional enrichment 0.0870×. Untrained positive map undefined (no positive mass). Original archive: `seed_42/xai/map_00928_01_02_gradcam.png`.

## 3. Incorrect classification with localized attribution

![Seed 2026 partial case incorrectly predicted outside, including reference class heatmap](03_incorrect_partial_gradcam.png)

Seed 2026, `map_00925_01_02`. Reference partial, prediction outside. Regional enrichment 8.4604×. The fourth panel targets the true class; the second panel targets the prediction. Original archive: `seed_2026/xai/map_00925_01_02_gradcam.png`.

## 4. Occlusion sensitivity for the same failure case

![Occlusion map showing positive outside-logit drop near the proposal](04_incorrect_partial_occlusion.png)

Seed 2026, `map_00925_01_02`. Mean relevant/distant logit drop 1.7871 / −0.0008. Original archive: `seed_2026/xai/map_00925_01_02_occlusion.png`. Positive values indicate a reduction of the selected class logit when the image window is covered.

## 5. Controlled proposal relocation

![Actual matched outside to partial pair](05_counterfactual_pair.png)

Base map `map_00981`, `map_00981_00_02` → `map_00981_00_01`, outside→partial. Both labels correct, all three seeds. Original archive: `seed_42/robustness/pair_1.png` (byte-identical in the other two exports).

**Interpretation:** Grad-CAM panels normalize positive activation separately for visual display and interpolate the native 16 × 16 map; colors cannot be read as absolute cross-panel scores. These images do not certify correctness or causality. Refer to the [full scientific interpretation](../summary.md) and [case-level metrics](../evidence/README.md).

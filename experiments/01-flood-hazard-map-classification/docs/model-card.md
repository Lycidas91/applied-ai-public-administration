# Model card | ResNet18 map classifier

**Status:** three trained runs completed and measured on the controlled official-data benchmark. Original checkpoints retained locally; no weights are distributed in Git.

## Model and intended use

- Educational research on image classification and explainability with rasterized fictional administrative proposals.
- Inputs: RGB images (512 × 512) with fixed map styling, no geometry, mask, label or coordinates supplied to the classifier.
- Outputs: three logits for outside, partial overlap and inside relative to selected blue modeled HQ100 inundation. Outside does not mean flood-safe. Softmax scores are uncalibrated.
- torchvision ResNet18, ImageNet initialization, 512→3 classification head. Head training then layer4 fine-tuning; Adam; cross-entropy; three seeds; validation Macro-F1 selects checkpoints.
- Dataset: 4,200 training images, 900 validation, 900 test, 300 partial-only challenge images. Geographic blocks are disjoint between splits. See [dataset card](../data/README.md) and [protocol](methodology.md).
- Execution: Python 3.11.9, RTX 4060 Ti, PyTorch 2.5.1+cu124 on Windows; [run records](../results/evidence/README.md).

## Measured performance

| Seed | Selected epoch | Test accuracy | Macro-F1 | False-outside rate | Challenge partial recall |
| --- | ---: | ---: | ---: | ---: | ---: |
| 42 | 21 | 96.78% | 0.9678 | 1.17% | 50.67% |
| 123 | 17 | 96.67% | 0.9667 | 1.67% | 41.67% |
| 2026 | 22 | 96.11% | 0.9610 | 1.83% | 41.33% |
| Mean | — | 96.52% | 0.9651 | 1.56% | 44.56% |

Across-seed sample SD for accuracy 0.36 pp; Macro-F1 SD 0.0036. Regular partial recall 94.56%. The model is sensitive to the tested opacity change (91% prediction stability, after-edit accuracy 89.78%). Grad-CAM localizes strongly on average (9.39× enrichment), but plausible maps occur on both correct and incorrect predictions. See [full results](../results/summary.md) for per-class metrics, block-bootstrap intervals and controls.

## Limitations and out-of-scope uses

Do not use for real-world permitting, flood forecasts, risk estimates, legal boundaries, automated decisions, untested map styles or jurisdictions. Artificially balanced classes and selected map geography do not represent actual applications. Boundary cases are particularly unreliable. No human performance comparison, fairness/deployment study or calibration analysis was conducted. Attribution is not a causal explanation, and the source geometry is the appropriate deterministic reference. See [limitations](limitations.md).

## Reproducibility and licensing

All run records report the same dataset manifest SHA-256 `c413d75f990f1a3399da8eb01baded0ed4791a8e9d44bc168036f5db4051ec97`. The [dataset records](../results/evidence/dataset/) identify the final source snapshot. The exact training commit is unknown. Checkpoints and complete source data are not included. Code is MIT; pretrained weights and source data retain applicable terms. Torchvision supplies the ImageNet initialization. The three locally trained checkpoints were used for the [re-evaluation](../results/re-evaluation.md). See the [reproducibility record](../results/summary.md#6-reproducibility-and-transparency).

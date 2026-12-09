# Measured experiment report

**Official-data experiment; interpret with the protocol and limitations.**

- Dataset manifest SHA-256: c413d75f990f1a3399da8eb01baded0ed4791a8e9d44bc168036f5db4051ec97
- Main images: 6000; base maps: 1000; challenge: 300
- Training commits: unavailable

## H1 — Classification on held-out geography

| Seed | Accuracy | Macro-F1 | Block-bootstrap 95% interval | False outside rate |
| --- | ---: | ---: | --- | ---: |
| 42 | 0.9678 | 0.9678 | [0.9547, 0.9778] | 0.0117 |
| 123 | 0.9667 | 0.9667 | [0.9566, 0.9744] | 0.0167 |
| 2026 | 0.9611 | 0.9610 | [0.9507, 0.9686] | 0.0183 |

Macro-F1 across seeds (mean ± sample SD where applicable): 0.9651 ± 0.0036.
Majority baseline Macro-F1: 0.1667.
RGB histogram baseline Macro-F1: 0.2812.
These are descriptive comparisons; neither accuracy nor baseline superiority demonstrates causal reasoning.

## H2 — Regional attribution and sanity check

| Seed | n | Trained enrichment | Random enrichment | Paired difference | Undefined trained/random | Occlusion drop difference |
| --- | ---: | ---: | ---: | ---: | --- | ---: |
| 42 | 900 | 8.8494 | 1.2346 | 10.5139 | 0/599 | 1.4602 |
| 123 | 900 | 9.9045 | 1.0473 | 7.7576 | 0/300 | 1.5840 |
| 2026 | 900 | 9.4066 | 0.9252 | 8.4887 | 0/13 | 1.6148 |

Uniform activation has enrichment 1.0. Undefined maps are excluded from means and counted above.
Mask agreement and occlusion are complementary plausibility evidence, not proof of an internal decision rule.

## H3 — Counterfactual behavior

| Seed | Edit | n | Both correct | Prediction stability |
| --- | --- | ---: | ---: | ---: |
| 42 | background | 300 | 0.9800 | 1.0000 |
| 42 | move_proposal | 300 | 0.9633 | 0.0133 |
| 42 | style_alpha | 300 | 0.9133 | 0.9300 |
| 123 | background | 300 | 0.9833 | 1.0000 |
| 123 | move_proposal | 300 | 0.9700 | 0.0100 |
| 123 | style_alpha | 300 | 0.8800 | 0.8933 |
| 2026 | background | 300 | 0.9867 | 1.0000 |
| 2026 | move_proposal | 300 | 0.9733 | 0.0133 |
| 2026 | style_alpha | 300 | 0.8933 | 0.9067 |

For proposal movement, both-correct transitions are the central measure. For label-preserving edits, stability alone is insufficient if the original prediction was wrong.

## Reproducibility and interpretation

Each seed directory contains detailed metrics, predictions, learning curves, confusion matrix, selected explanations and counterfactual examples.
Inspect challenge results and failure cases separately. Report achieved sample sizes, any protocol deviations, model limitations and the actual source snapshot.
A deterministic GIS intersection is preferable whenever vector geometry is available. These results do not authorize any administrative decision.

This report was generated directly from recorded outputs; it does not replace qualitative review.

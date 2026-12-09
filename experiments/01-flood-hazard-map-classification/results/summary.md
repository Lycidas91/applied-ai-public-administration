# Results and interpretation | Flood hazard map classification

**Completed measured experiment (9 December 2026).** This report interprets the archived official-geodata results; it is not a forecast of flooding, legal floodplain determination, or operational validation. All three prespecified training seeds are included. No retraining or hyperparameter selection was performed after reviewing the test outcomes.

**Evidence:** [recorded outputs](evidence/README.md) · [machine-verified aggregate](evidence/verified_aggregate.json) · [generated report](evidence/summary.md) · [original figures](figures/README.md) · [research protocol](../docs/methodology.md)

## 1. Dataset and experimental setup

Official NRW ABK color maps and the blue HQ100 inundation polygons were combined with fictional rectangular proposals. Labels were determined by geometric intersection, independently of the model. The yellow protected-area category was excluded. All images are 512 × 512 pixels over 1,024 × 1,024 m. The model receives only rendered RGB images.

The completed dataset contains 1,000 base maps and 6,000 regular images, plus 300 deliberately difficult partial-overlap challenge images. Each base map has two matched triplets (same shape/angle, different location), two examples per class. The generation audit records disjoint geographic blocks and base maps, no cross-split tile overlap, balance per base map, and complete DVG1 coverage with a 25 m margin.

| Split | Base maps | Images | Geographic blocks | Images per class |
| --- | ---: | ---: | ---: | ---: |
| Training | 700 | 4,200 | 58 | 1,400 |
| Validation | 150 | 900 | 17 | 300 |
| Test | 150 | 900 | 13 | 300 |
| Challenge (test geography) | 150 | 300 | same held-out blocks | 300 partial only |

The generator examined 13,146 candidate tiles, accepted 1,000 (7.61%) and rejected 1,834 for geographic coverage; 10,312 did not meet other selection criteria. This is a deliberately selected benchmark, not a representative sample of real administrative applications.

Across the three regular classes, the reported mean width (89.15 m), height (89.74 m), angle (88.92°) and flood coverage (33.15%) are identical by construction. Mean relative proposal positions are close but not exactly identical. Mean raster overlap is 0%, 51.49% and 100% respectively. Balancing these variables reduces specific shortcuts without proving that all shortcuts are absent. See the [original audit](evidence/dataset/audit.json).

### Training

ResNet18 initialized with ImageNet weights, three output logits; Adam, cross-entropy, batch size 16; 5 epochs with frozen feature extractor followed by up to 20 epochs fine-tuning layer4 and the classifier. Early stopping patience 5; best validation Macro-F1 selects the checkpoint. Local GPU: RTX 4060 Ti, PyTorch 2.5.1+cu124, Python 3.11.9, Windows. All three run records have the same dataset manifest hash and configuration.

| Seed | Epochs | Selected epoch | Validation accuracy | Validation Macro-F1 | Validation loss |
| --- | ---: | ---: | ---: | ---: | ---: |
| 42 | 25 | 21 | 96.67% | 0.9667 | 0.0942 |
| 123 | 22 | 17 | 95.89% | 0.9586 | 0.1095 |
| 2026 | 25 | 22 | 96.89% | 0.9687 | 0.0883 |

72 epochs in total; early stopping occurred only for seed 123. Mean selected validation accuracy: 96.48% (sample SD 0.53 percentage points). The transition to fine-tuning in epoch 6 produced a sharp improvement in all three runs. This is descriptive evidence for the training schedule, not an isolated ablation of trainable layers: learning rate and training duration also differ.

![Recorded seed 42 training and validation learning curves](figures/seed_42_learning_curves.png)

*Original training plot, seed 42. The other seeds' plots and full epoch logs are also archived.*

## 2. H1 — Classification on geographically held-out data

| Model / seed | Test accuracy | Macro-F1 | 95% block-bootstrap interval for Macro-F1 | False-outside rate |
| --- | ---: | ---: | --- | ---: |
| Majority-class baseline | 33.33% | 0.1667 | — | 100.00% |
| RGB histogram + logistic regression | 33.56% | 0.2812 | — | 42.00% |
| ResNet18, 42 | 96.78% | 0.9678 | [0.9547, 0.9778] | 1.17% |
| ResNet18, 123 | 96.67% | 0.9667 | [0.9566, 0.9744] | 1.67% |
| ResNet18, 2026 | 96.11% | 0.9610 | [0.9507, 0.9686] | 1.83% |
| **Mean ± sample SD across seeds** | **96.52% ± 0.36 pp** | **0.9651 ± 0.0036** | — | **1.56% ± 0.35 pp** |

The test set contains 900 images in 13 geographic blocks. The bootstrap intervals were computed per model with 1,000 whole-block resamples. They are conditional on this dataset and the fitted models, not a guarantee of geographic transfer elsewhere. The three seeds use the same test images and split; the SD describes training variability, not three independent data replications or a confidence interval of the population mean.

The global color histogram baseline performs near the balanced chance accuracy of one third. This rules out the tested histogram-only explanation of the high accuracy, not all forms of shortcut learning.

### Class-specific errors

Mean precision, recall and F1 across the three seeds:

| Reference class | Precision | Recall | F1 |
| --- | ---: | ---: | ---: |
| Outside | 96.89% | 96.89% | 0.9689 |
| Partial | 94.98% | 94.56% | 0.9476 |
| Inside | 97.68% | 98.11% | 0.9789 |

Summed confusion counts across model-image evaluations (rows = reference, columns = prediction):

| | Outside | Partial | Inside |
| --- | ---: | ---: | ---: |
| Outside | 872 | 28 | 0 |
| Partial | 28 | 851 | 21 |
| Inside | 0 | 17 | 883 |

There are 2,606 correct and 94 incorrect model-image evaluations (2,700 total, not 2,700 distinct images). All 28 false-outside cases arose from the partial class; no fully inside case was classified outside in this sample. False-outside rate is 28/1,800 affected model-image evaluations (1.56%), not 28/2,700 or a deployment risk estimate.

![Original confusion matrix, seed 42](figures/seed_42_confusion_matrix.png)

### Challenge cases

Each challenge image is truly partial, with overlap below 5% or above 95% but strictly between zero and one. These are deliberately withheld near-boundary cases from test geography.

| Seed | Predicted outside | Correct partial | Predicted inside | Partial recall |
| --- | ---: | ---: | ---: | ---: |
| 42 | 58 | 152 | 90 | 50.67% |
| 123 | 83 | 125 | 92 | 41.67% |
| 2026 | 78 | 124 | 98 | 41.33% |
| Total (900 model-image evaluations) | 219 | 401 | 280 | **44.56%** |

The regular partial-class recall is 94.56%; the challenge partial-class recall is only 44.56%. The challenge set contains only partial labels, so this is not a balanced three-class accuracy; a trivial always-partial classifier would score 100% on this challenge alone. A post hoc check of the manifest found 22 of 300 geometrically partial cases with raster overlap exactly 0% or 100%. The models recognized 8 of 66 evaluations in this group (12.12%) and 393 of 834 in the other 278 cases (47.12%). The performance loss extends to cases where the masks retain fractional overlap. This finding is a major limitation, particularly for any administrative interpretation.

**H1: supported for the controlled benchmark.** High held-out performance and low across-seed variability exceed the prespecified baselines; hard-boundary cases remain unreliable.

## 3. H2 — Regional attribution and sanity checks

Grad-CAM uses positive class-specific activations of layer4, native 16 × 16, interpolated to 512 × 512. The primary target is the predicted class logit; selected misclassified examples additionally show the true-class map. The relevance region is the proposal footprint plus a 64 m buffer. Regional enrichment is the fraction of total positive activation inside that region divided by the region's fraction of image area. Uniform positive activation gives 1; maps with zero positive mass are undefined.

Across 2,700 trained model-image evaluations:
- Mean relevance region: 4.16% of pixels.
- Mean positive attribution mass in the region: 38.97%.
- Mean per-image enrichment: **9.39×** relative to a uniform map (mean of individual ratios, not the ratio of the two means).
- 2,679/2,700 (99.22%) have enrichment above 1.
- Mean enrichment by reference class: outside 7.33×; partial 11.73×; inside 9.10×.
- Correct predictions: 9.40× (n=2,606); incorrect predictions: 8.90× (n=94). High concentration is not a correctness certificate.

| Seed | Trained enrichment | Random enrichment (defined maps only) | Valid paired n | Paired mean difference | Undefined trained / random | Native-map correlation (valid pairs) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 42 | 8.8494 | 1.2346 | 301 | +10.5139 | 0 / 599 | 0.1737 |
| 123 | 9.9045 | 1.0473 | 600 | +7.7576 | 0 / 300 | 0.1317 |
| 2026 | 9.4066 | 0.9252 | 887 | +8.4887 | 0 / 13 | 0.1020 |

Untrained networks are independently initialized, explaining the same target index as the trained model. Across the 1,788 pairs with a defined random map, mean trained enrichment is 9.6025 versus 1.0182 for the random comparator; paired difference +8.5843, with trained enrichment higher in 1,775 pairs. The 912 undefined random maps are not zero-valued measurements; the valid subset is selective, particularly for seed 42. The full-untrained comparison is a limited sanity check, not a cascading layer-randomization or random-label experiment.

![Original trained vs untrained enrichment distribution, seed 42](figures/seed_42_enrichment.png)

### Contrasting visual examples

The plots below are original outputs, not synthesized explanations. They were chosen after evaluation from the recorded fixed-seed correct/error/extreme-enrichment gallery for pedagogical contrast. The full metric tables and all preselected case IDs are archived. These examples illustrate possible behavior; they do not estimate case frequencies.

**A. Correct prediction and localized positive attribution** — seed 42, `map_00861_00_02`: reference partial, predicted partial, enrichment 12.10×.

![Correct partial classification and Grad-CAM comparison](figures/01_correct_partial_gradcam.png)

**B. Correct prediction with distant positive attribution** — seed 42, `map_00928_01_02`: reference outside, predicted outside, enrichment 0.087×. The highlighted area lies away from the proposal; the random target map has no positive attribution. This is a warning signal for the regional plausibility criterion, not proof that the model used an irrelevant feature.

![Correct outside classification with distant attribution](figures/02_correct_outside_distant_heatmap.png)

**C. Incorrect prediction with localized positive attribution** — seed 2026, `map_00925_01_02`: reference partial, predicted outside, enrichment 8.46×. The fourth panel explains the reference class instead of the predicted class. Spatially plausible attribution can accompany an incorrect decision.

![Incorrect partial classification and predicted/true-class Grad-CAM](figures/03_incorrect_partial_gradcam.png)

### Occlusion sensitivity

A fixed label-stratified 90-image sample per seed (270 model-image evaluations) is analyzed with equal-size 64 × 64 windows, stride 32. The window is replaced with the normalized neutral value; the original target logit minus the edited target logit is recorded. Windows overlapping the relevance region by at least 30% are compared with those having no overlap. Equal window size controls area but does not match all other image properties.

| Seed | Mean relevant logit drop | Mean distant logit drop | Mean paired difference |
| --- | ---: | ---: | ---: |
| 42 | 1.4854 | 0.0252 | 1.4602 |
| 123 | 1.5969 | 0.0129 | 1.5840 |
| 2026 | 1.6355 | 0.0206 | 1.6148 |
| Mean | **1.5726** | **0.0196** | **1.5530** |

241/270 (89.26%) have a larger average drop for relevant windows. These are logit differences, not probabilities or percentages. Occlusion introduces artificial inputs, so its result is complementary evidence rather than definitive causal proof.

![Actual occlusion sensitivity map for the incorrectly classified partial example](figures/04_incorrect_partial_occlusion.png)

For case C the relevant/distant drops are 1.7871 and -0.0008 respectively; the attribution and intervention agree that the local region matters for the *incorrect outside logit*. This does not imply the classifier correctly interprets the geometry.

**H2: supported for spatial plausibility and localized sensitivity.** Results from attribution and occlusion converge, but attribution neither reconstructs the complete internal reasoning nor establishes causality or correctness.

## 4. H3 — Controlled changes of the map

The fixed sample contains 100 test base maps, with 300 comparisons per edit per model. The matched triplet uses identical proposal shape and angle. For relocation, all three pairwise class transitions are evaluated. For label-preserving changes, the target remains the same. The same map sample is reused across seeds; comparisons are not independent observations.

| Edit | Seed 42 both correct / stable | Seed 123 both correct / stable | Seed 2026 both correct / stable | Mean both correct / stable |
| --- | --- | --- | --- | --- |
| Move proposal (label changes) | 96.33% / 1.33% | 97.00% / 1.00% | 97.33% / 1.33% | **96.89% / 1.22%** |
| Change distant background (same label) | 98.00% / 100% | 98.33% / 100% | 98.67% / 100% | **98.33% / 100%** |
| Reduce inundation alpha (same label) | 91.33% / 93.00% | 88.00% / 89.33% | 89.33% / 90.67% | **89.56% / 91.00%** |

“Both correct” requires correct classification before and after the edit; stability alone can preserve an incorrect prediction. Moving the proposal changes predictions in 889/900 comparisons and yields correct endpoints in 872/900. The particular distant patch edit leaves all 900 predictions unchanged, but only 885/900 are correct at both endpoints. These results concern specified edits only, not universal invariance.

![Original controlled proposal movement, outside to partial](figures/05_counterfactual_pair.png)

*Base map `map_00981`, outside→partial; this original pair is identical in all three seed exports because both endpoints were classified correctly.*

The alpha edit reduces the overlay's opacity from 0.48 to 0.36 (25% relative reduction), without changing the hazard geometry or proposal. The classification accuracy on that subset changes from 98.33% to 89.78%.

| True class | Original accuracy | Changed-opacity accuracy |
| --- | ---: | ---: |
| Outside | 97.67% | 98.00% |
| Partial | 98.00% | 89.00% |
| Inside | 99.33% | 82.33% |

The result exposes sensitivity to a semantically unchanged representation. It is not a claim that the model fails every style change. A future generalization study could investigate broader styles and real scanned maps, but no such retraining is part of this experiment.

**H3: supported for the specified position and distant-patch interventions, qualified by clear opacity sensitivity.** The relevant edit changes outputs in the expected direction far more often than preserving them. Label-preserving edits are not universally robust; color intensity affects decisions.

## 5. Conclusion and scope

The experiment shows that a vision classifier can learn a useful image-based spatial task in a controlled benchmark. Regional Grad-CAM and occlusion reveal consistent localization, while controlled proposal movement provides additional evidence of sensitivity to the intended relation. Crucially, a plausible heatmap does not certify a correct answer; a correct answer can have a surprising attribution, and high aggregate accuracy can hide substantial errors under near-boundary or styling changes.

Where structured geometries exist, deterministic GIS intersection is the appropriate solution and the reference here. None of these results demonstrates legal or hydrological decision-making ability, calibrated probabilities, generalization to arbitrary application documents or safety for deployment.

## 6. Reproducibility and transparency

- Original dataset manifest SHA-256: `c413d75f990f1a3399da8eb01baded0ed4791a8e9d44bc168036f5db4051ec97`, identical in all run records.
- The accepted [coverage-constrained pilot](https://github.com/Lycidas91/applied-ai-public-administration/actions/runs/48305279615) produced 180 regular and 10 challenge images from 30 training-geography maps. All five pilot contact sheets were reviewed; the initial blank-border issue was resolved before full generation. One supplied pilot contact sheet is archived.
- The [original provenance](evidence/dataset/provenance.json), [generation audit](evidence/dataset/audit.json) and [full manifest (gzip)](evidence/dataset/manifest.csv.gz) were recovered from the full run. Their identities and the four local source-file hashes were checked against the run records. The [checkpoint re-evaluation](re-evaluation.md) reports fresh inference and label checks.
- The recorded training Git commit is `unavailable` (ZIP download, no Git metadata). The coverage-constrained implementation commit `1c1aa6a904e101052ab85ee400ef43dfacdd0937` is consistent with the known downloaded project and recorded configuration, but exact execution revision is not independently established.
- The reused local Python environment included JupyterLab 4.6.7 instead of the pinned 4.4.7, to resolve an existing Notebook dependency conflict; see the actual environment logs. No training hyperparameters were changed. Absolute local editable-install paths were redacted.
- The archived measurements and selected original figures are checksum-verified; `python -m src.verify_evidence` recomputes headline statistics without downloading data or training. The original software test suite passed 15/15 locally and in CI. The evidence check verifies archived files and arithmetic, not an independent rerun of the model or the underlying geodata.
- All three seeds, per-image predictions, class metrics, confidence intervals, case-selection records, attribution metrics and counterfactual outcomes are available. No claimed test or model value was fabricated.

See [limitations](../docs/limitations.md), [dataset card](../data/README.md), [model card](../docs/model-card.md), [references](../docs/references.md) and [evidence](evidence/README.md).

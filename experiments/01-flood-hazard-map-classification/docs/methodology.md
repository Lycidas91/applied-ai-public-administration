# Research protocol

## Research question and hypotheses

Can a neural network classify the relation between a rasterized proposal and a mapped HQ100 inundation area on unseen geographic blocks, and can attribution methods provide useful evidence about the features involved?

- H1: held-out Macro-F1 exceeds the majority baseline; compare to a train-only color histogram logistic regression to detect global color shortcuts.
- H2: positive Grad-CAM activation is enriched near the proposal (64 m buffer) relative to uniform mass, and differs from an independently initialized untrained model. A high enrichment is not causal proof.
- H3: moving the same proposal between classes leads to correctly changed predictions; label-preserving background or moderate flood styling edits preserve correct predictions more often than relevant class changes preserve the original prediction. Report rates, paired changes and class breakdowns, not arbitrary success thresholds.

## Dataset

Source: official NRW ABK color WMS (nw_abk_col) and HQ100 modeled blue inundation polygons (ueberflutu = ueberflutet (blau), szenario = mittlere Wahrscheinlichkeit). The source also contains yellow protected areas, which are excluded from the target. Source schema, category counts and licenses are documented before generation. EPSG:25832. Each square tile covers 1,024 m at 512 pixels. Render blue translucent flood polygons and red proposal outlines on an unchanged base map. For each of two shape/angle draws per tile, place the same shape in each class. Ensure the entire proposal and relevance buffer fit within the image. For computational efficiency, intersect source polygons with a local window plus a halo larger than the classification clearance before union. This preserves reference overlap and clearance tests for proposals inside the tile; regression tests compare local and full geometries. Select only tiles supporting all three classes. Require the complete map footprint plus a 25 m margin to be covered by the official high-density DVG1 NRW administrative polygon. This excludes tiles crossing the state border, where the ABK WMS can have large blank regions. DVG1 is a selection constraint only and is neither a model input nor a hazard label. The first official development pilot revealed blank border areas; this change was made before generating the final dataset and without inspecting any final validation or test map. Keep proposal size and angle balanced by construction; audit position, flood coverage and raster overlap. Sampling is conditional on visible boundaries and is not representative of actual applications.

Let r = area(proposal ∩ inundation) / area(proposal). Outside: r=0 and no boundary contact; inside: r=1. Partial: 0<r<1; main partial cases 5–95%, and complete/nonoverlap cases have ≥4 m boundary distance. Exclude pixel-ambiguous main cases; collect near-boundary cases separately on held-out tiles when feasible. No label information is embedded in the model input filenames or render styles. Masks and metadata are reference-only.

Assign 20 km spatial blocks before generating images; retain tiles within a 1,024 m internal guard band. All variants of the same tile remain together. Target split 70/15/15 by base map count, not by individual image. Fixed dataset seed 42. A pilot of 30 tiles from final training blocks only must be inspected before full generation. The final geographic assignment is frozen independently of the pilot. Pilot-internal splits are for software and visualization checks, not final evaluation. Any parameter changes after the pilot are documented and require a new pilot before test evaluation. Freeze dataset manifest and configuration before training; verify image and mask hashes before fitting.

## Model and baselines

ImageNet ResNet18, 3 logits, no image crop, ImageNet normalization. Train FC head (5 epochs, Adam 1e-3); fine-tune layer4 and FC (≤20 epochs, Adam 1e-4; patience 5). Batch 16, cross-entropy, validation Macro-F1 model selection; frozen BatchNorm statistics in frozen modules. Fixed seeds 42, 123, 2026. Training-only 90° rotations and flips. Save seed, environment, epoch metrics and selected checkpoint. Report all seeds, mean and standard deviation. Majority and global RGB histogram logistic regression use training labels only. GIS intersection is the reference, not a competing raster model.

## Evaluation

Report accuracy, Macro-F1, precision/recall/F1 per class, confusion matrix, false-outside rate among affected proposals and geographic-block bootstrap 95% intervals. Use test only for final evaluation. Challenge data are separate. Report the seed-specific metrics and aggregate; use geographically clustered bootstrap, not independent samples.

Grad-CAM uses layer4 features and gradients of a class logit, yielding native 16×16 maps at 512 px. Upsampling adds no true resolution. Explain the predicted class, and additionally the true class on errors. Report activation mass in the buffered proposal and enrichment relative to area. Zero maps are undefined, counted explicitly. Compare same-target maps from the trained and random model (including map correlation). For fixed stratified sample (up to 90), occlude 64px windows at stride 32 and compare relevant vs matched-area distant occlusions using the fixed class logit. Occlusions may be out of distribution.

Counterfactuals: on up to 100 held-out base maps, compare same-shape proposal positions with changed true class, remove/alter unrelated distant background, vary flood alpha moderately. Score both-correct transitions, prediction stability, correctness and score change. Preserve source geometry and report selection rule. Challenge set: partial overlaps near thresholds; explicitly report achieved size.

## Reporting gate

Freeze provenance and split manifest; record source inspection and pilot review; run unit tests and synthetic integration checks; perform actual official-data training/evaluation; publish all runs, selection rules, observed failures and limitations. No assumed accuracy or fabricated graphics. Select qualitative cases by fixed seed and predeclared categories (correct, incorrect, paired and extreme relevance) and identify any undersupplied category.

## Execution record

The protocol above remains the planned design. All three official-data training runs and evaluations have been completed. The [results report](../results/summary.md) records achieved sample sizes, selection rules, observed results and residual provenance limitations. In the actual implementation, predicted-class Grad-CAM is evaluated across all regular test images; true-class visualizations are additionally generated for selected misclassified cases. The archived figure gallery is an explicitly illustrative subset of the recorded case-selection output. No model or hyperparameter change was made after test evaluation.

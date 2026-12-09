# Limitations

## Administrative and hydrological scope

This is a controlled raster-classification benchmark, not an operational assessment. HQ100 modeled inundation extents are not legally designated floodplains, do not capture all flooding mechanisms, and are not a prediction or a guarantee of safety outside mapped coverage. The target deliberately excludes the yellow protected category. An outside prediction therefore only indicates no overlap with the selected blue footprint; it does not establish safety, lack of flooding behind defenses, coverage of unmodeled waterways or legal admissibility. A fictional footprint is not an actual application. Deterministic GIS is preferable when geometry is available.

## Data and generalization

The dataset is artificially balanced and restricted to tiles supporting all classes and fully covered by the NRW administrative footprint plus a 25 m margin. This excludes many sites and does not guarantee complete hydrological or cartographic coverage everywhere inside NRW. It does not estimate actual administrative class prevalence. Visual style, proposal placement, spatial autocorrelation, rasterization, base-map labels and regional characteristics may still induce shortcuts. Geographic grouping mitigates but cannot eliminate correlation. Training on synthetic overlays does not establish performance on scanned or heterogeneous real application maps. The 13 test blocks provide limited geographic coverage; three seeds measure training variability on the same test set, not independent data replication.

## Observed failure modes

- **Boundary cases:** regular partial recall 94.56%, challenge partial recall 44.56%. The challenge images are all partial; 219/900 model-image evaluations are falsely outside and 280/900 falsely inside. Some cases may be pixel-ambiguous.
- **False outside:** 28/1,800 affected regular model-image evaluations are wrongly predicted outside; absence of inside→outside errors in this sample does not ensure that such errors cannot occur.
- **Map style:** a 25% relative reduction in flood overlay alpha changes 9% of predictions, with inside recall dropping from 99.33% to 82.33% in the intervention subset. Generalization to other legends, colors, scales, scan artifacts or map sources remains untested.
- **Explanations:** plausible Grad-CAM localization occurs on errors (mean enrichment 8.90×) and correct predictions can have distant positive activation. Spatial plausibility is not a correctness or causal reasoning guarantee.

## Attribution and intervention methodology

Grad-CAM identifies coarse positive class-associated activation (native 16 × 16), not an internal reasoning trace or proof of causal geometric computation. Mask agreement is a plausibility proxy; the reference buffer includes some irrelevant context and may exclude legitimately relevant distant features. A full-untrained-model comparison is a limited sanity check, not a full cascading randomization or random-label study. Undefined random maps (912/2,700) are excluded; valid-pair comparisons are conditional on a nonzero map. Occlusion can create out-of-distribution images. Equal window sizes do not control all visual content. Controlled background patches and alpha edits address particular interventions only. Heatmap overlays are independently normalized for display. No softmax calibration, user study, formal causal identification, or statistically independent replication on other data was attempted.

## Reproducibility

The [original provenance and full manifest](../results/evidence/dataset/) identify the sources, split and individual files used by all three models. The raster files and trained weights are held locally. The [re-evaluation](../results/re-evaluation.md) uses the same checkpoints and held-out geography, which limits what its agreement can establish about transfer to new maps. ZIP download prevented automatic Git revision capture. Source versions and WMS tiles can change; exact reproduction requires the original archives and cache. Numerical nondeterminism may remain across hardware. The evidence verifier checks stored results and arithmetic, not independent rerunning of the experiment.

See [measured results](../results/summary.md). These limitations preclude operational administrative use.

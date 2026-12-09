# Limitations

This is a controlled raster-classification benchmark, not an operational assessment. HQ100 modeled inundation extents are not legally designated floodplains, do not capture all flooding mechanisms, and are not a prediction or a guarantee of safety outside mapped coverage. Technical flood protection and coverage must be interpreted using source metadata. A fictional footprint is not an application or a legally meaningful proposal. Deterministic GIS is preferable when geometry is available.

The dataset is artificially balanced and restricted to tiles supporting all classes. It does not estimate actual administrative class prevalence. Visual style, proposal placement, spatial autocorrelation, rasterization, base-map labels and regional characteristics may still induce shortcuts. Geographic grouping mitigates but cannot eliminate correlation. Training on synthetic overlays does not establish performance on scanned or heterogeneous real application maps.

Grad-CAM identifies coarse positive class-associated activation, not an internal reasoning trace or proof of causal geometric computation. Mask agreement is a plausibility proxy. An untrained-model comparison is a limited sanity check, not a full cascading randomization study. Occlusion can create out-of-distribution images. Counterfactuals address specific controlled edits, not all potential deployment shifts. Softmax scores are uncalibrated. No legal or administrative decision should depend on this model.

Source versions can change. Preserve exact archives and WMS tile cache for bit-level data reproduction. Numerical nondeterminism may remain across hardware. Findings are exploratory until official-data execution and evaluation have been completed.

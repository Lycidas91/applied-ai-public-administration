# Results

The official-data experiment is complete. These pages document measured results, not the synthetic CI fixture.

- **[Scientific results and interpretation](summary.md)** — hypotheses, classification baselines, class-specific errors, challenge cases, Grad-CAM, occlusion, counterfactuals and reproducibility limitations.
- **[Original figure gallery](figures/README.md)** — original pilot overview, all three training curves, confusion matrices and enrichment plots, and five contrasting test visualizations.
- **[Recorded evidence](evidence/README.md)** — original JSON/CSV outputs for all seeds, full case-level measurements, generated report, and environment records (absolute local paths redacted).
- **[Verified aggregate](evidence/verified_aggregate.json)** — central statistics recomputed from CSV records by the evidence verifier.

From the experiment directory, run `python -m src.verify_evidence` to verify the 61 files in the integrity manifest and headline measurements without model weights, GPU or geodata. This checks the recorded evidence rather than independently repeating training or reconstructing the dataset.

The [original dataset records](evidence/dataset/) identify each input and label. The [checkpoint re-evaluation](re-evaluation.md) describes the local rerun. Rerunning inference requires the original raster files and weights, which are kept locally. The training ZIP did not record its Git revision. The [results report](summary.md#6-reproducibility-and-transparency) documents these limits. Re-running the pipeline writes to the ignored `results/full/` directory, separate from the published evidence.

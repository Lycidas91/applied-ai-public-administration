# Results

The official-data experiment is complete. These pages document measured results, not the synthetic CI fixture.

- **[Scientific results and interpretation](summary.md)** — hypotheses, classification baselines, class-specific errors, challenge cases, Grad-CAM, occlusion, counterfactuals and reproducibility limitations.
- **[Original figure gallery](figures/README.md)** — original pilot overview, all three training curves, confusion matrices and enrichment plots, and five contrasting test visualizations.
- **[Recorded evidence](evidence/README.md)** — original JSON/CSV outputs for all seeds, full case-level measurements, generated report, and environment records (absolute local paths redacted).
- **[Verified aggregate](evidence/verified_aggregate.json)** — central statistics recomputed from CSV records by the evidence verifier.

From the experiment directory, run `python -m src.verify_evidence` to verify the 58 archived files and headline measurements without model weights, GPU or geodata. This checks the recorded evidence rather than independently repeating training or reconstructing the dataset.

The full underlying source snapshot, cached maps, final manifest and weights are not in Git; exact training commit was not automatically recorded. The [results report](summary.md#6-reproducibility-and-transparency) documents these limits. Re-running the pipeline writes to the ignored `results/full/` directory, separate from the published evidence.

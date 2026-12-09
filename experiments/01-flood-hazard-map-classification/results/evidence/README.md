# Recorded experimental evidence

The files here are the measured official-data outputs from the local Windows/CUDA run, not the synthetic CI fixture. Source: operator-supplied result archive `experiment-results.zip` (90 files, SHA-256 `885e3c934698c65631a79517d17a24497057ea2b6b3835aa0ac9a17a9658280a`). All three runs report the same dataset manifest SHA-256 `c413d75f990f1a3399da8eb01baded0ed4791a8e9d44bc168036f5db4051ec97`, CUDA device, RTX 4060 Ti and torch 2.5.1+cu124.

- Each `seed_*` folder preserves all supplied tabular/JSON/text outputs: training history, configuration, per-image predictions, challenge predictions, classification metrics, attribution metrics, predeclared case-selection output, occlusion metrics, and controlled-edit results.
- `summary.md` is the original generated report; `classification_summary.json`, `metrics.csv` and `baselines.json` are the original aggregate outputs.
- `dataset_audit_record.json` is explicitly a transcription of the operator's reported audit, not a byte-identical copy of the original audit file. The separately recovered [original audit](dataset/audit.json) agrees with every transcribed value. The [original provenance](dataset/provenance.json) and [full manifest (gzip)](dataset/manifest.csv.gz) came from the completed dataset directory. Provenance SHA-256 is `44ac14c19bab8220a7a9d96501f09fbbef131109d89d4b5eb627c8252c3fd638`. The two absolute input paths are retained as recorded by the generator.
- `environment.txt` files are preserved except for a redacted absolute local editable-install path. `git_commit.txt` records `unavailable` because the repository was downloaded as ZIP rather than cloned.
- Original selected PNGs and a user-supplied pilot contact sheet are in [figures](../figures/). They are byte-for-byte copies of the supplied images, not newly generated maps or simulated results. The examples are a documented illustrative subset of the preselected gallery, not a random estimate of typical explanation quality. All selected case IDs and attribution metrics remain in the tables for all seeds.
- The full source archives, dataset, trained weights and bulk occlusion arrays are not distributed here. Keep the local data, manifest, provenance and checkpoints to enable exact reruns. This archive supports review of the reported measurements, not independent end-to-end rerunning without the underlying inputs.

The original map data are supplied by Land NRW / Geobasis NRW (ABK and DVG1) and the official NRW HWRM datasets, under Datenlizenz Deutschland – Zero 2.0; see [dataset card](../../data/README.md). Code is MIT licensed; the data license is separate.

The [file manifest](file_manifest.json) records size, SHA-256 and Git blob SHA for the 58 original evidence entries plus the three recovered dataset records. The [verified aggregate](verified_aggregate.json) was recomputed from the per-image CSVs. From the experiment directory, run `python -m src.verify_evidence` to repeat these consistency and integrity checks.

See the [interpreted results](../summary.md) and [protocol](../../docs/methodology.md).

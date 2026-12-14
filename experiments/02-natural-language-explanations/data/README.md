# Inputs and provenance

The immutable reference is [Experiment 01 at ad59ee4](https://github.com/Lycidas91/applied-ai-public-administration/tree/ad59ee406c1dfde015409a2befd112424fbdf66c/experiments/01-flood-hazard-map-classification). This revision documents the measurements. The original training commit is unknown. The [dataset card](../../01-flood-hazard-map-classification/data/README.md) describes the official NRW HQ100, ABK and DVG1 sources, attribution and DL-DE Zero 2.0 terms. Geometry supplies reference labels. Each classifier receives RGB pixels alone.

## Local original files

Pass the original Experiment 01 directory to `--original`. Keep all of the following files there. No copying into Experiment 02 is needed.

| Path relative to Experiment 01 | Expected content |
| --- | --- |
| `data/generated/manifest.csv` | Exact original CSV bytes for 6,300 records |
| `data/generated/provenance.json` | Official full-run metadata and configuration |
| `data/generated/images/`, `base/`, `flood/`, `proposal/`, `relevance/` | 6,300 RGB maps, 1,000 base maps, 1,000 flood masks, 6,300 proposal masks and 6,300 buffered masks |
| `results/full/seed_42/`, `seed_123/`, `seed_2026/` | Each has its original `checkpoint.pt` and `run.json` |

The verifier reads relative file names from the archived, hash-checked manifest. It verifies all 20,900 distinct assets and checks the run configs before loading any model. The [recorded weight hashes](../../01-flood-hazard-map-classification/results/re-evaluation.md) identify the original checkpoints. The original images and weights stay outside version control. Re-fetching a base map can produce different bytes even for the same coordinates.

## Spatial eligibility before inference

The [initial pilot](https://github.com/Lycidas91/applied-ai-public-administration/actions/runs/48301870327) and [coverage-corrected pilot](https://github.com/Lycidas91/applied-ai-public-administration/actions/runs/48305279615) preceded the final sample. We kept both, including the rejected pilot, in the exclusion set. [The compact record](pilot_blocks.json) contains artifact and manifest SHA-256 values plus counts of distinct base maps by spatial block. For each artifact we matched its ZIP digest, checked the manifest against its provenance and verified the 630 distinct referenced files. Each pilot contained 30 base maps and 190 images. The original artifacts have limited retention.

We remove every block appearing in the original sample or either pilot from the 117 assigned blocks. The two grids use 1,024 m tiles with origins at (0, 0) and (512, 512) in EPSG:25832. The 1,024 m guard band, 25 m coverage margin and open interval (8%, 92%) for the blue HQ100 area fraction are applied before considering any proposal. The screen counts even mutually overlapping tiles across the grids, then caps each block at nine. That produces an upper bound. Any further eligibility condition can only reduce it.

To rerun the screen, point to a local folder containing the two original archives named `HQ100.zip` and `DVG1.zip`. The program checks the source digests and performs no download. Geometry repair can take several minutes.

```bash
python -m src.check_geography --raw ../01-flood-hazard-map-classification/data/raw
```

See the [geographic decision](../results/README.md). This operation does not generate test pictures or run a classifier.

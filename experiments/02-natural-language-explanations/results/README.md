# Technical checks · 14 December 2026

The [archive check](archive.json) describes the inputs and expected file counts. Its scope is limited to the public archive. The flag `local_replay_passed` stays false in archive-only mode. There are no decoder results.

## Decision on new test geography

The [geographic screen](geography.json) used the original HQ100 and DVG1 archive hashes from [Experiment 01](../../01-flood-hazard-map-classification/data/README.md) and the [two development pilots](../data/pilot_blocks.json). Python 3.11, GeoPandas 1.0.1, pyogrio 0.10.0 and Shapely 2.0.6 were used.

| Selection step | Blocks | Tiles |
| --- | ---: | ---: |
| Assigned in Experiment 01 | 117 | — |
| Unoccupied in the original sample | 29 | — |
| After removing pilot blocks 22_290 and 26_287 | 27 | — |
| At least one tile passes the area and coverage rules | 7 | 18 original + 18 shifted |
| After the limit of nine per block | 7 | At most 33 |
| Required for G | At least 12 | 100 |

**Use sample R for the next stage.** Even before testing overlap between grids or placing fictional buildings, G falls short on both criteria. Even if both excluded pilot blocks had qualifying tiles, the total could reach only nine blocks. We keep the frozen protocol unchanged.

R targets six new placements per original test map, at most 900 images on 150 maps across 13 known blocks. Later generation must check the original base and flood-mask hashes, unique placement masks and rendered images. Below 100 complete maps or twelve blocks the analysis is descriptive only. R evaluates new proposals on familiar geography. Generalization to unseen regions remains open. No original test prediction counts as a new result.

## What remains to be verified locally

A successful full check requires all three original checkpoints and all referenced local assets. The existing original prediction CSVs are the comparison standard. A successful synthetic test establishes software behavior only.

| Check | Acceptance |
| --- | --- |
| Input identity | All hashes match and the stored model configurations agree |
| Output | Exact class agreement for each of 3,600 model and image combinations. Maximum absolute softmax difference is diagnostic |
| Intermediate values | Finite nonempty FP32 activations of shape 512 × 16 × 16 per image and three logits |
| Margin | Signed cell contributions plus bias difference recover the winner versus runner-up margin within the protocol tolerance |
| Model stability | Identical state digests before and after the replay, including BatchNorm buffers |

Reports written by `--report` stay in `results/local/` and are excluded from Git. Exit code 0 means the selected check succeeded, 1 indicates an archive or setup problem and 2 indicates a failed local check or invalid command arguments. Only a full report with `local_replay_passed` set to true confirms replay. Keep the report with the exact code revision used.

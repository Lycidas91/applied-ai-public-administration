# Applied Artificial Intelligence in Public Administration

A collection of reproducible, independently scoped experiments exploring practical applications of artificial intelligence in public administration, with an emphasis on transparency, explainability, reliability and methodological rigor.

## Experiments

| Experiment | Research question | Status |
| --- | --- | --- |
| [01 – Flood hazard map classification](experiments/01-flood-hazard-map-classification/) | Can a vision model identify the spatial relationship of a hypothetical proposal to a mapped HQ100 inundation area, and how informative are its explanations? | Implementation and validation in progress |

Each experiment has its own research protocol, data provenance, configuration, executable code, tests, notebooks and results. New experiments will be added when implemented; no results are claimed before evaluation.

## Getting started

Open the experiment README for installation, data preparation, training, evaluation and reproducibility instructions. The repository is a personal research and educational project; it is not an official administrative system, legal assessment or operational decision-making tool.

## Scientific principles

- Document hypotheses and evaluation rules before examining held-out results.
- Separate model inputs, reference information and evaluation data.
- Prefer reproducible configurations, simple baselines and explicit uncertainty over isolated impressive examples.
- Publish limitations and negative results alongside successful cases.
- Attribute external resources and keep their licenses separate from the code license.

## License and citation

The original source code is licensed under [MIT](LICENSE). External datasets, pretrained weights and other third-party resources retain their own terms. Cite the specific experiment, version or commit used; see [CITATION.cff](CITATION.cff).

For contributions, see [CONTRIBUTING.md](CONTRIBUTING.md).

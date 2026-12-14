# Applied Artificial Intelligence in Public Administration

A collection of reproducible, independently scoped experiments exploring practical applications of artificial intelligence in public administration, with an emphasis on transparency, explainability, reliability and methodological rigor.

## Experiments

| Experiment | Research question | Status |
| --- | --- | --- |
| [01 – Flood hazard map classification](experiments/01-flood-hazard-map-classification/) | Can a vision model identify the spatial relationship of a hypothetical proposal to a mapped HQ100 inundation area, and how informative are its explanations? | Measured results documented (3 seeds) |
| [02 – Natural language explanations](experiments/02-natural-language-explanations/) | Can German explanations faithfully describe a frozen classifier’s decisions and help readers check how it responds to a map edit? | Technical checks in progress · Original replay pending |

### Experiment 01: key findings

A ResNet18 classifier trained on maps derived from official NRW geodata achieved **96.52% mean accuracy on 900 held-out test images**. Grad-CAM and controlled image edits provide evidence of localized sensitivity, but the model recognized only **44.56% of deliberately difficult partial-overlap cases** and was sensitive to the intensity of the inundation overlay.

[Read the experiment and its actual results](experiments/01-flood-hazard-map-classification/results/summary.md) · [Explore original test figures](experiments/01-flood-hazard-map-classification/results/figures/README.md)

### Experiment 02 · From map features to words

The second experiment compares two learned explanation methods with a score-only control and a fixed template. The [study protocol and technical checks](experiments/02-natural-language-explanations/README.md) distinguish faithful reporting of model behavior from accurate geographic classification. Decoder results are pending.

## Getting started

To check the published measurements from a clone using Python 3.11 and its standard library, run the following commands.

```bash
cd experiments/01-flood-hazard-map-classification
python -m src.verify_evidence
```

The [evaluation of the saved models](experiments/01-flood-hazard-map-classification/results/re-evaluation.md) describes which results were reproduced. The [experiment guide](experiments/01-flood-hazard-map-classification/README.md#reproduce) covers installation, data preparation and training. This is a personal research and educational project; it is not an official administrative system, legal assessment or operational decision-making tool.

## Scientific principles

- Document hypotheses and evaluation rules before examining held-out results.
- Separate model inputs, reference information and evaluation data.
- Prefer reproducible configurations, simple baselines and explicit uncertainty over isolated impressive examples.
- Publish limitations and negative results alongside successful cases.
- Attribute external resources and keep their licenses separate from the code license.

## License and citation

The original source code is licensed under [MIT](LICENSE). External datasets, pretrained weights and other third-party resources retain their own terms. Cite the specific experiment, version or commit used; see [CITATION.cff](CITATION.cff).

For contributions, see [CONTRIBUTING.md](CONTRIBUTING.md).

# 02 | Natural language explanations for flood map classifications

**Technical preparation · Original checkpoint replay pending**

Can a short German explanation help someone check how a vision model classified a proposed building on an NRW flood hazard map? We keep the three [Experiment 01 classifiers](../01-flood-hazard-map-classification/) fixed. The text is generated after the model chooses outside, partial overlap or fully inside.

A useful test case is a change in blue opacity. In the archived comparisons, a rule that predicts a class change only when the building moves gets **2,608 of 2,700** outcomes right. It misses **all 81** changes after the blue overlay is faded. We therefore evaluate each edit separately. These counts come from Experiment 01. There are no measured decoder results yet.

[Study protocol (German PDF)](docs/XAI_Teil_2_Versuchsprotokoll_v1.0.pdf) · [Readable Markdown](docs/XAI_Teil_2_Versuchsprotokoll_v1.0.md) · [Parameters](config/XAI_Teil_2_Pruefparameter_v1.0.json) · [Windows guide (German)](docs/Windows.md)

## Planned comparisons

| Method | Input to the text generator | Question |
| --- | --- | --- |
| A · Direct decoder | Final 16 × 16 feature grid and three logits | Can the decoder report case-specific spatial information? |
| S · Score control | Same decoder design, zero grid and the same logits | How much can the scores alone explain? |
| B · Structured decoder | Measured fields derived from those same model runs | Does explicit measurement improve factual accuracy? |
| C · Fixed template | Exactly the fields available to B | Do people answer more accurately with learned wording? |

The technical comparisons are A versus S and B versus A. The optional reader study compares B with C. A correct report about a model can describe a mistaken classification. Geometry is reserved for rendering and independent assessment. The spatial contributions describe the final classification layer and do not identify an exact flood boundary.

## What has been checked

- The frozen protocol, 6,300 manifest records, three saved model configurations and archived prediction references agree. [Archive report](results/archive.json)
- The original source archives and both development pilots constrain the test geography. Even a generous count yields at most 33 eligible tiles across seven new blocks. The protocol therefore calls for new proposal footprints on the existing test geography (sample R). [Evidence and scope](results/README.md)
- The CPU smoke test uses temporary random weights and synthetic pixels. Inference with the three trained checkpoints requires the original local files.

## Run the checks

From the repository root with Python 3.11, verify the archive using only the standard library.

```bash
cd experiments/02-natural-language-explanations
python -m src.preflight --archive-only
```

For the synthetic tests, create an isolated Python 3.11 environment or use the existing Experiment 01 environment. Install [requirements.txt](requirements.txt) if needed. The replay uses the same PyTorch and torchvision releases as Experiment 01. Retain the matching CUDA builds on a GPU workstation.

```bash
python -m unittest discover -s tests -v
```

For the original models, see the [input layout](data/README.md). With the original assets in the adjacent experiment, use the following command. An existing separate copy can be selected with `--original PATH`.

```bash
python -m src.preflight --report
```

The check compares 900 regular and 300 challenge predictions per seed, verifies the final activation shape and signed logit decomposition for each image, and checks for changes to model weights and buffers. It writes one local report. No training, network requests or uploads occur. The next step requires a successful original replay.

[Inspect the archived comparisons in a notebook](notebooks/01_archive_checks.ipynb) · [Input and source documentation](data/README.md) · [Verification status and limitations](results/README.md)

This educational experiment uses fictional proposals. Its results cannot establish flood safety or decide an administrative application. The repository [MIT license](../../LICENSE) covers the original code. Source data and pretrained weights retain their own terms.

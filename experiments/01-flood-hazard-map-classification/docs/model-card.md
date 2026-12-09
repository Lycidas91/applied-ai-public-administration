# Model card | ResNet18 map classifier

**Status:** planned configuration; no validated checkpoint or measured official-data performance available.

- Intended use: educational research on image classification and explainability with rasterized synthetic administrative proposals.
- Inputs: RGB images with a fixed map legend/style; no geometry, mask, label or coordinates supplied to model.
- Outputs: three logits for outside, partial overlap and inside relative to mapped inundation. Softmax scores are not calibrated probabilities of actual flood occurrence.
- Architecture: torchvision ResNet18, ImageNet initialization, 512→3 classification head. Head training then layer4 fine-tuning.
- Training/evaluation: see [protocol](methodology.md); geographically held-out test blocks and three seeds. Actual metrics and checkpoints must be associated with the dataset manifest, commit and run configuration.
- Out-of-scope: real-world permitting, flood forecasting, risk estimates, legal boundaries, automated decisions, untested cartographic styles and jurisdictions.
- Known risks: shortcut learning, misleading saliency maps, missing hazard coverage, class imbalance outside benchmark, uncertainty from raster resolution.
- License: original code MIT; pretrained weights and source data retain applicable terms. Obtain weights through torchvision; no weights are distributed here.

import numpy as np
import pandas as pd
import torch

from src.train import build_model, configure_phase, training_mode
from src.explainability import gradcam, regional_mass, map_correlation, occlusion
from src.evaluate import metrics, bootstrap
from src.robustness import compare


torch.set_num_threads(2)


def test_freezing_and_output():
    model = build_model()
    configure_phase(model, 1)
    assert all(not p.requires_grad for p in model.layer4.parameters())
    assert all(p.requires_grad for p in model.fc.parameters())
    configure_phase(model, 2)
    training_mode(model, 2)
    assert all(p.requires_grad for p in model.layer4.parameters())
    assert not model.bn1.training
    assert model.layer4.training
    model.eval()
    with torch.inference_mode():
        assert model(torch.randn(2, 3, 128, 128)).shape == (2, 3)


def test_gradcam_finite_and_hooks_removed():
    model = build_model()
    x = torch.randn(3, 128, 128)
    native, heat, pred, target = gradcam(model, x, 1)
    assert native.shape == (4, 4)
    assert heat.shape == (128, 128)
    assert np.isfinite(heat).all() and (heat >= 0).all()
    assert target == 1
    assert not model.layer4._forward_hooks
    assert pred in range(3)


def test_mass_and_zero_heatmap():
    heat = np.ones((4, 4))
    region = np.zeros_like(heat, dtype=bool)
    region[:2, :2] = True
    assert regional_mass(heat, region) == (.25, 1.0)
    assert regional_mass(np.zeros_like(heat), region) == (None, None)
    assert map_correlation(heat, heat) is None


def test_occlusion_shape():
    model = build_model().eval()
    x = torch.randn(3, 64, 64)
    region = np.zeros((64, 64), bool)
    region[:32, :32] = True
    heat, stats = occlusion(model, x, 1, region, 32, 32)
    assert heat.shape == (64, 64) and np.isfinite(heat).all()
    assert stats["relevant_windows"] == 1
    assert stats["distant_windows"] == 3


def test_metrics_and_cluster_bootstrap():
    frame = pd.DataFrame({"label": [0, 1, 2, 0, 1, 2],
                          "prediction": [0, 0, 2, 0, 1, 2],
                          "spatial_block_id": ["a"]*3+["b"]*3})
    result = metrics(frame.label, frame.prediction)
    assert result["false_outside_rate"] == .25
    assert result["confusion_matrix"][1][0] == 1
    interval = bootstrap(frame, repeats=20)["interval"]
    assert 0 <= interval[0] <= interval[1] <= 1


def test_counterfactual_pair_scoring():
    a, b = np.array([.8, .1, .1]), np.array([.1, .8, .1])
    result = compare(a, b, 0, 1)
    assert result["both_correct"] and result["prediction_changed"]
    assert result["original_true_score_change"] < 0

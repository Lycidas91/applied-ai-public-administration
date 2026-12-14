"""Frozen Experiment 01 forward pass and checks. No feature or training-data export."""

from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np
import torch
import torchvision
from PIL import Image
from torchvision.models import resnet18

from .archive import SPLITS, digest, predictions, require


def environment(requested: str) -> tuple[torch.device, dict]:
    if requested == "auto":
        requested = "cuda" if torch.cuda.is_available() else "cpu"
    require(requested != "cuda" or torch.cuda.is_available(), "CUDA unavailable. Try --device cpu")
    return torch.device(requested), {
        "torch": torch.__version__,
        "torchvision": torchvision.__version__,
        "device": requested,
        "numpy": np.__version__,
        "pillow": Image.__version__,
    }


def state_hash(model) -> str:
    """Include parameters and persistent buffers, including BatchNorm counters."""
    result = hashlib.sha256()
    for name, value in sorted(model.state_dict().items()):
        result.update(str((name, tuple(value.shape), value.dtype)).encode())
        result.update(value.detach().cpu().contiguous().numpy().tobytes())
    return result.hexdigest()


def load_frozen(path: Path, expected: str, device):
    require(digest(path) == expected, "Refusing an unrecognized checkpoint")
    model = resnet18(weights=None, num_classes=3)
    state = torch.load(path, weights_only=True, map_location="cpu")
    model.load_state_dict(state, strict=True)
    return model.requires_grad_(False).eval().to(device)


def image_tensor(path: Path):
    # Same RGB order, scaling and normalization as Experiment 01, without augmentation.
    with Image.open(path) as image:
        require(image.size == (512, 512), f"Wrong image dimensions in {path.name}")
        raw = np.array(image.convert("RGB"), dtype=np.float32) / 255
    rgb = torch.from_numpy(raw).permute(2, 0, 1)
    mean = torch.tensor([0.485, 0.456, 0.406]).view(3, 1, 1)
    std = torch.tensor([0.229, 0.224, 0.225]).view(3, 1, 1)
    return (rgb - mean) / std


@torch.inference_mode()
def inspect_batch(model, images, *, atol: float, rtol: float):
    """Check actual layer4 output against the signed winner/runner-up logit decomposition."""
    require(
        not any(m.training for m in model.modules())
        and not any(p.requires_grad for p in model.parameters()),
        "Model is not frozen",
    )
    captured = []
    handle = model.layer4.register_forward_hook(lambda module, args, data: captured.append(data))
    try:
        logits = model(images)
    finally:
        handle.remove()
    require(len(captured) == 1, "Expected exactly one layer4 activation")
    grid = captured[0]
    n = len(images)
    require(
        tuple(grid.shape) == (n, 512, 16, 16) and tuple(logits.shape) == (n, 3),
        "Unexpected activation or logit shape",
    )
    require(
        grid.dtype == logits.dtype == torch.float32
        and torch.isfinite(grid).all().item()
        and torch.isfinite(logits).all().item(),
        "Expected finite FP32 outputs",
    )
    require((grid.abs().flatten(1).amax(1) > 0).all().item(), "Empty activation map")
    order = logits.argsort(dim=1, descending=True, stable=True)
    c, r = order[:, 0], order[:, 1]
    # Accumulate in double precision to avoid introducing another FP32 reduction error.
    weights, bias = model.fc.weight.double(), model.fc.bias.double()
    diff = (weights[c] - weights[r]).view(n, 512, 1, 1)
    cells = (diff * grid.double()).sum(dim=1) / 256
    reconstructed = cells.sum(dim=(1, 2)) + bias[c] - bias[r]
    actual = logits.double().gather(1, order[:, :2])
    margin = actual[:, 0] - actual[:, 1]
    error = (reconstructed - margin).abs()
    require(
        (error <= atol + rtol * margin.abs()).all().item(),
        "Signed spatial contributions do not recover the logit margin",
    )
    return logits.softmax(1).cpu(), error.max().item()


def replay_split(model, device, selected, reference, data: Path, batch_size: int, tolerances):
    require(
        len(selected) == len(reference) > 0 and {r["image_id"] for r in selected} == set(reference),
        "Replay IDs differ from archived predictions",
    )
    changed = []
    max_score_delta = max_margin_error = 0.0
    for start in range(0, len(selected), batch_size):
        batch = selected[start : start + batch_size]
        images = torch.stack([image_tensor(data / item["image"]) for item in batch])
        scores, err = inspect_batch(model, images.to(device), **tolerances)
        max_margin_error = max(max_margin_error, err)
        for row, score in zip(batch, scores, strict=True):
            image_id = row["image_id"]
            ref = reference[image_id]
            if score.argmax().item() != int(ref["prediction"]):
                changed.append(image_id)
            for i, value in enumerate(score.tolist()):
                max_score_delta = max(max_score_delta, abs(value - float(ref[f"score_{i}"])))
    return {
        "images": len(selected),
        "class_mismatches": len(changed),
        "first_mismatches": changed[:10],
        "max_abs_softmax_delta": max_score_delta,
        "max_abs_margin_error": max_margin_error,
    }


def replay(seed, checkpoint, expected, rows, data, batch_size, device, tolerances):
    model = load_frozen(checkpoint, expected, device)
    before = state_hash(model)
    reports = {}
    for split in SPLITS:
        selected = [r for r in rows if r["split"] == split]
        reports[split] = replay_split(
            model, device, selected, predictions(seed, split), data, batch_size, tolerances
        )
    after = state_hash(model)
    require(before == after, "Model state changed during replay")
    return {
        "state_sha256_before": before,
        "state_sha256_after": after,
        "layer4_chw": [512, 16, 16],
        "splits": reports,
        "passed": all(item["class_mismatches"] == 0 for item in reports.values()),
    }

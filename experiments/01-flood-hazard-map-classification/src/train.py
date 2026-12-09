"""Two-phase transfer learning with validation-only checkpoint selection."""
from __future__ import annotations

import argparse
import copy
import json
import os
import platform
import subprocess
import sys
from pathlib import Path

os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")
import pandas as pd
import torch
from sklearn.metrics import f1_score
from torch import nn
from torchvision.models import resnet18, ResNet18_Weights

from .common import ROOT, load_config, seed_everything, sha256, write_json
from .dataset import loader, verify_dataset


def build_model(pretrained: bool = False) -> nn.Module:
    model = resnet18(weights=ResNet18_Weights.IMAGENET1K_V1 if pretrained else None)
    model.fc = nn.Linear(model.fc.in_features, 3)
    return model


def configure_phase(model: nn.Module, phase: int) -> None:
    for param in model.parameters():
        param.requires_grad_(False)
    for param in model.fc.parameters():
        param.requires_grad_(True)
    if phase == 2:
        for param in model.layer4.parameters():
            param.requires_grad_(True)


def training_mode(model: nn.Module, phase: int) -> None:
    """Freeze both parameters and BatchNorm running statistics in frozen modules."""
    model.eval()
    model.fc.train()
    if phase == 2:
        model.layer4.train()


def epoch(model, batches, device, phase, optimizer=None) -> dict:
    if optimizer is None:
        model.eval()
    else:
        training_mode(model, phase)
    total, truth, pred = 0.0, [], []
    loss_fn = nn.CrossEntropyLoss()
    with torch.set_grad_enabled(optimizer is not None):
        for images, labels, _ in batches:
            images, labels = images.to(device), labels.to(device)
            if optimizer is not None:
                optimizer.zero_grad(set_to_none=True)
            logits = model(images)
            loss = loss_fn(logits, labels)
            if optimizer is not None:
                loss.backward()
                optimizer.step()
            total += loss.item() * len(labels)
            truth.extend(labels.cpu().tolist())
            pred.extend(logits.argmax(dim=1).cpu().tolist())
    if not truth:
        raise ValueError("Empty split")
    return {"loss": total / len(truth), "accuracy": sum(a == b for a, b in zip(truth, pred)) / len(truth),
            "macro_f1": float(f1_score(truth, pred, labels=[0, 1, 2], average="macro", zero_division=0))}


def train_seed(data: Path, out: Path, config: dict, seed: int, smoke: bool, device: torch.device) -> None:
    seed_everything(seed)
    train_cfg = config["training"]
    batch = 4 if smoke else train_cfg["batch_size"]
    model = build_model(config["model"]["pretrained"] and not smoke).to(device)
    train_batches = loader(data, "train", batch, seed, augment=True)
    val_batches = loader(data, "val", batch, seed)
    out.mkdir(parents=True, exist_ok=False)
    history, best_score, best_state, best_epoch = [], -1.0, None, None
    phases = [(1, 1 if smoke else train_cfg["head_epochs"], train_cfg["head_learning_rate"]),
              (2, 1 if smoke else train_cfg["finetuning_epochs"], train_cfg["finetuning_learning_rate"])]
    for phase, epochs, lr in phases:
        # Fine-tune the best head checkpoint, not necessarily the last epoch.
        if phase == 2 and best_state is not None:
            model.load_state_dict(best_state)
        configure_phase(model, phase)
        optimizer = torch.optim.Adam([p for p in model.parameters() if p.requires_grad], lr=lr)
        stalled = 0
        for _ in range(epochs):
            tr = epoch(model, train_batches, device, phase, optimizer)
            va = epoch(model, val_batches, device, phase)
            row = {"epoch": len(history) + 1, "phase": phase,
                   **{f"train_{k}": v for k, v in tr.items()},
                   **{f"val_{k}": v for k, v in va.items()}}
            history.append(row)
            print(f"seed {seed}: {row}", flush=True)
            if va["macro_f1"] > best_score:
                best_score, best_epoch, stalled = va["macro_f1"], row["epoch"], 0
                best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
            else:
                stalled += 1
            if phase == 2 and stalled >= train_cfg["early_stopping_patience"]:
                break
    torch.save(best_state, out / "checkpoint.pt")
    pd.DataFrame(history).to_csv(out / "history.csv", index=False)
    write_json(out / "run.json", {"seed": seed, "smoke": smoke, "best_epoch": best_epoch,
              "val_macro_f1": best_score, "device": str(device), "python": sys.version,
              "platform": platform.platform(), "torch": str(torch.__version__),
              "gpu": torch.cuda.get_device_name(device) if device.type == "cuda" else None,
              "dataset_sha256": sha256(data / "manifest.csv"), "config": config})
    (out / "environment.txt").write_text(subprocess.check_output(
        [sys.executable, "-m", "pip", "freeze"], text=True), encoding="utf-8")
    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    except (OSError, subprocess.CalledProcessError):
        commit = "unavailable"
    (out / "git_commit.txt").write_text(commit + "\n", encoding="utf-8")


def load_checkpoint(path: Path, device: torch.device, data: Path | None = None):
    if data is not None:
        run = json.loads((path.parent / "run.json").read_text(encoding="utf-8"))
        if run["dataset_sha256"] != sha256(data / "manifest.csv"):
            raise ValueError("Checkpoint belongs to another dataset")
    model = build_model(False)
    model.load_state_dict(torch.load(path, map_location="cpu", weights_only=True))
    return model.to(device).eval()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "config/experiment.yaml")
    parser.add_argument("--data", type=Path, default=ROOT / "data/generated")
    parser.add_argument("--out", type=Path, default=ROOT / "results/full")
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--device", default="auto")
    args = parser.parse_args()
    cfg = load_config(args.config)
    verify_dataset(args.data)
    provenance = json.loads((args.data / "provenance.json").read_text(encoding="utf-8"))
    synthetic = provenance["source_mode"] != "official"
    if synthetic != args.smoke or (not synthetic and provenance["pilot"]):
        raise SystemExit("Use --smoke only on synthetic data; full training requires approved non-pilot official data.")
    if not synthetic and provenance["config"] != cfg:
        raise SystemExit("Configuration differs from frozen dataset protocol.")
    device = torch.device(("cuda" if torch.cuda.is_available() else "cpu") if args.device == "auto" else args.device)
    if args.smoke:
        torch.set_num_threads(2)
    seeds = cfg["experiment"]["seeds"][:1] if args.smoke else cfg["experiment"]["seeds"]
    for seed in seeds:
        train_seed(args.data, args.out / f"seed_{seed}", cfg, seed, args.smoke, device)


if __name__ == "__main__":
    main()

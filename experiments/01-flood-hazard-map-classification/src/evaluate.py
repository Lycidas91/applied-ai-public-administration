"""Held-out performance, baselines, geographic-block bootstrap and plots."""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, classification_report

from .common import ROOT, LABELS, write_json
from .dataset import load_manifest, read_image, loader
from .train import load_checkpoint


def metrics(truth, pred) -> dict:
    truth, pred = np.asarray(truth), np.asarray(pred)
    affected = truth != 0
    return {"accuracy": float(accuracy_score(truth, pred)),
            "macro_f1": float(f1_score(truth, pred, labels=[0, 1, 2], average="macro", zero_division=0)),
            "false_outside_rate": float((pred[affected] == 0).mean()) if affected.any() else None,
            "per_class": classification_report(truth, pred, labels=[0, 1, 2], target_names=LABELS,
                                               output_dict=True, zero_division=0),
            "confusion_matrix": confusion_matrix(truth, pred, labels=[0, 1, 2]).tolist()}


def bootstrap(frame: pd.DataFrame, repeats: int = 1000, seed: int = 42) -> dict:
    """Resample whole geographic blocks, preserving within-block dependence."""
    groups = [part.index.to_numpy() for _, part in frame.reset_index(drop=True).groupby("spatial_block_id")]
    if len(groups) < 2:
        return {"blocks": len(groups), "interval": None}
    frame = frame.reset_index(drop=True)
    truth, pred = frame.label.to_numpy(), frame.prediction.to_numpy()
    rng = np.random.default_rng(seed)
    scores = []
    for _ in range(repeats):
        idx = np.concatenate([groups[i] for i in rng.integers(0, len(groups), len(groups))])
        scores.append(f1_score(truth[idx], pred[idx], labels=[0, 1, 2], average="macro", zero_division=0))
    return {"blocks": len(groups), "repeats": repeats, "interval": np.quantile(scores, [0.025, 0.975]).tolist()}


def histogram(data: Path, frame: pd.DataFrame) -> np.ndarray:
    features = []
    for path in frame.image:
        image = np.asarray(read_image(data / path))
        features.append(np.concatenate([np.histogram(image[:, :, ch], bins=16, range=(0, 256))[0]
                                        / image[:, :, ch].size for ch in range(3)]))
    return np.stack(features)


def predict(model, data: Path, split: str, device) -> pd.DataFrame:
    rows = []
    with torch.inference_mode():
        for images, labels, ids in loader(data, split, 16, 42):
            scores = model(images.to(device)).softmax(1).cpu().numpy()
            rows.extend({"image_id": key, "label": int(label), "prediction": int(score.argmax()),
                         **{f"score_{i}": float(v) for i, v in enumerate(score)}}
                        for key, label, score in zip(ids, labels, scores))
    return pd.DataFrame(rows)


def figures(run: Path, matrix: list) -> None:
    history = pd.read_csv(run / "history.csv")
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot(history.epoch, history.train_loss, label="Training")
    ax.plot(history.epoch, history.val_loss, label="Validation")
    ax.set(xlabel="Epoch", ylabel="Cross-entropy")
    ax.legend()
    fig.tight_layout()
    fig.savefig(run / "learning_curves.png", dpi=180)
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(5, 4))
    mat = np.asarray(matrix)
    ax.imshow(mat, cmap="Blues")
    for i in range(3):
        for j in range(3):
            ax.text(j, i, str(mat[i, j]), ha="center", va="center",
                    color="white" if mat[i, j] > mat.max() / 2 else "black")
    ax.set(xticks=range(3), yticks=range(3), xticklabels=LABELS, yticklabels=LABELS,
           xlabel="Predicted", ylabel="Reference")
    fig.tight_layout()
    fig.savefig(run / "confusion_matrix.png", dpi=180)
    plt.close(fig)


def run(data: Path, out: Path, device) -> None:
    frame = load_manifest(data)
    train, test = frame[frame.split == "train"], frame[frame.split == "test"]
    hist = LogisticRegression(max_iter=1000, random_state=42).fit(histogram(data, train), train.label)
    base = {"majority": metrics(test.label, np.full(len(test), train.label.mode().iloc[0])),
            "rgb_histogram_logistic": metrics(test.label, hist.predict(histogram(data, test)))}
    write_json(out / "baselines.json", base)
    summaries = []
    for checkpoint in sorted(out.glob("seed_*/checkpoint.pt")):
        model = load_checkpoint(checkpoint, device, data)
        run_dir = checkpoint.parent
        predictions = predict(model, data, "test", device).merge(
            test[["image_id", "spatial_block_id", "base_map_id"]], on="image_id", validate="one_to_one")
        predictions.to_csv(run_dir / "predictions.csv", index=False)
        score = metrics(predictions.label, predictions.prediction)
        score["macro_f1_bootstrap"] = bootstrap(predictions)
        challenge = predict(model, data, "challenge", device)
        if not challenge.empty:
            challenge.to_csv(run_dir / "challenge_predictions.csv", index=False)
            score["challenge"] = {"n": len(challenge), "accuracy": float(accuracy_score(
                challenge.label, challenge.prediction)), "predicted_counts": {
                str(k): int(v) for k, v in challenge.prediction.value_counts().items()}}
        else:
            score["challenge"] = {"n": 0}
        write_json(run_dir / "classification.json", score)
        figures(run_dir, score["confusion_matrix"])
        summaries.append({"seed": int(run_dir.name.split("_")[1]),
                          **{k: score[k] for k in ("accuracy", "macro_f1", "false_outside_rate")}})
    if not summaries:
        raise FileNotFoundError("No trained checkpoints")
    summary = pd.DataFrame(summaries)
    summary.to_csv(out / "metrics.csv", index=False)
    write_json(out / "classification_summary.json", {"runs": summaries, "mean": summary.drop(columns="seed").mean().to_dict(),
               "sample_sd": summary.drop(columns="seed").std(ddof=1).to_dict() if len(summary) > 1 else None})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ROOT / "data/generated")
    parser.add_argument("--out", type=Path, default=ROOT / "results/full")
    args = parser.parse_args()
    torch.set_num_threads(2)
    run(args.data, args.out, torch.device("cuda" if torch.cuda.is_available() else "cpu"))


if __name__ == "__main__":
    main()

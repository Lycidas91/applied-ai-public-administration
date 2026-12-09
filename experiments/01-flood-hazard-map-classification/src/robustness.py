"""Controlled class-changing and class-preserving counterfactuals."""
from __future__ import annotations

import argparse
import itertools
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
from PIL import Image, ImageDraw

from .common import ROOT, LABELS, write_json
from .dataset import load_manifest, read_image, read_mask, image_tensor
from .generate_dataset import render_map
from .train import load_checkpoint


def score(model, image: Image.Image, device) -> np.ndarray:
    with torch.inference_mode():
        return model(image_tensor(image).unsqueeze(0).to(device)).softmax(1)[0].cpu().numpy()


def background_edit(base: Image.Image, region: np.ndarray, rng) -> Image.Image | None:
    """Alter only a distant background patch, not proposal or hazard geometry."""
    h, w = region.shape
    side = max(8, h // 12)
    for _ in range(200):
        y, x = rng.integers([0, 0], [h-side+1, w-side+1])
        if not region[y:y+side, x:x+side].any():
            changed = base.copy()
            draw = ImageDraw.Draw(changed)
            draw.rectangle((int(x), int(y), int(x+side-1), int(y+side-1)), fill=(174, 170, 161))
            return changed
    return None


def compare(original, changed, true_a, true_b) -> dict:
    a, b = int(original.argmax()), int(changed.argmax())
    return {"true_before": int(true_a), "true_after": int(true_b),
            "pred_before": a, "pred_after": b, "prediction_changed": a != b,
            "both_correct": a == true_a and b == true_b,
            "original_true_score_change": float(changed[true_a]-original[true_a]),
            "after_true_score_change": float(changed[true_b]-original[true_b])}


def run_seed(model, data: Path, run: Path, frame: pd.DataFrame, cfg: dict, limit: int, device):
    out = run / "robustness"
    out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(42)
    test = frame[frame.split == "test"]
    ids = sorted(test.base_map_id.unique())
    selected = rng.choice(ids, size=min(limit, len(ids)), replace=False)
    records = []
    example_pairs = []
    alpha = cfg["dataset"]["flood_alpha"]
    for base_id in selected:
        # Matched shape/angle triplet; vary location only.
        group = test[test.base_map_id == base_id]
        group = group[group.pair_id == sorted(group.pair_id.unique())[0]].sort_values("label")
        samples = []
        for row in group.itertuples():
            image = read_image(data / row.image)
            original = score(model, image, device)
            samples.append((row, image, original))
            base = read_image(data / row.base)
            flood = read_mask(data / row.flood_mask)
            proposal = read_mask(data / row.proposal_mask)
            region = read_mask(data / row.relevance_mask)
            changed_base = background_edit(base, region, rng)
            edits = {"style_alpha": render_map(base, flood, proposal, alpha * 0.75)}
            if changed_base is not None:
                edits["background"] = render_map(changed_base, flood, proposal, alpha)
            for kind, changed in edits.items():
                records.append({"base_map_id": base_id, "image_before": row.image_id,
                                "image_after": row.image_id, "edit": kind,
                                **compare(original, score(model, changed, device), row.label, row.label)})
        for (a, ia, sa), (b, ib, sb) in itertools.combinations(samples, 2):
            records.append({"base_map_id": base_id, "image_before": a.image_id,
                            "image_after": b.image_id, "edit": "move_proposal",
                            **compare(sa, sb, a.label, b.label)})
            if len(example_pairs) < 3 and a.label == 0:
                example_pairs.append((ia, ib, a.label, b.label, int(sa.argmax()), int(sb.argmax())))
    results = pd.DataFrame(records)
    results.to_csv(out / "counterfactuals.csv", index=False)
    summary = {}
    for kind, group in results.groupby("edit"):
        summary[kind] = {"n": len(group), "both_correct_rate": float(group.both_correct.mean()),
                         "prediction_change_rate": float(group.prediction_changed.mean()),
                         "prediction_stability_rate": float(1-group.prediction_changed.mean()),
                         "mean_original_true_score_change": float(group.original_true_score_change.mean()),
                         "mean_after_true_score_change": float(group.after_true_score_change.mean()),
                         "by_transition": {f"{a}->{b}": {"n": len(part),
                               "both_correct_rate": float(part.both_correct.mean())}
                               for (a, b), part in group.groupby(["true_before", "true_after"])}}
    write_json(out / "summary.json", summary)
    for i, (a, b, ta, tb, pa, pb) in enumerate(example_pairs):
        fig, axes = plt.subplots(1, 2, figsize=(8, 4))
        for ax, image, true, pred in zip(axes, (a, b), (ta, tb), (pa, pb)):
            ax.imshow(image)
            ax.set_title(f"Reference: {LABELS[true]}\nPrediction: {LABELS[pred]}")
            ax.axis("off")
        fig.suptitle("Same map and proposal shape; position changed")
        fig.tight_layout()
        fig.savefig(out / f"pair_{i+1}.png", dpi=160)
        plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ROOT / "data/generated")
    parser.add_argument("--out", type=Path, default=ROOT / "results/full")
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()
    torch.set_num_threads(2)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    frame = load_manifest(args.data)
    checkpoints = sorted(args.out.glob("seed_*/checkpoint.pt"))
    if not checkpoints:
        raise FileNotFoundError("No checkpoints")
    for checkpoint in checkpoints:
        metadata = json.loads((checkpoint.parent / "run.json").read_text())
        cfg = metadata["config"]
        model = load_checkpoint(checkpoint, device, args.data)
        run_seed(model, args.data, checkpoint.parent, frame, cfg,
                 args.limit or cfg["explainability"]["counterfactual_limit"], device)


if __name__ == "__main__":
    main()

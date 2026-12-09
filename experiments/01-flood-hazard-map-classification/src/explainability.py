"""Class-specific Grad-CAM, regional attribution, occlusion and sanity checks."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F

from .common import ROOT, LABELS, seed_everything, write_json
from .dataset import load_manifest, read_image, read_mask, image_tensor
from .train import build_model, load_checkpoint


def gradcam(model, image: torch.Tensor, target: int | None = None):
    """Return native and upsampled positive Grad-CAM, predicted and target class.

    A forward hook captures layer4 activations A; a tensor gradient hook
    captures d(logit_c)/dA. Spatially averaged gradients weight channels.
    No softmax is differentiated, and hooks are removed after each call.
    """
    model.eval()
    cache = {}

    def capture(_module, _inputs, output):
        cache["activations"] = output.detach()
        output.register_hook(lambda grad: cache.__setitem__("gradients", grad.detach()))

    hook = model.layer4.register_forward_hook(capture)
    try:
        # Gradients must be enabled even during evaluation.
        with torch.enable_grad():
            x = image.detach().unsqueeze(0).requires_grad_(True)
            model.zero_grad(set_to_none=True)
            logits = model(x)
            predicted = int(logits.argmax(dim=1).item())
            target = predicted if target is None else int(target)
            logits[0, target].backward()
            weights = cache["gradients"].mean(dim=(2, 3), keepdim=True)
            native = (weights * cache["activations"]).sum(dim=1, keepdim=True).relu()
            upsampled = F.interpolate(native, size=image.shape[-2:], mode="bilinear", align_corners=False)
            return native[0, 0].cpu().numpy(), upsampled[0, 0].cpu().numpy(), predicted, target
    finally:
        hook.remove()
        model.zero_grad(set_to_none=True)


def regional_mass(heat: np.ndarray, mask: np.ndarray) -> tuple[float | None, float | None]:
    """Fraction of positive attribution in region and area-normalized enrichment."""
    total, area = float(heat.sum()), float(mask.mean())
    if total <= 1e-12 or not area:
        return None, None
    fraction = float(heat[mask].sum() / total)
    return fraction, fraction / area


def map_correlation(a: np.ndarray, b: np.ndarray) -> float | None:
    if a.std() <= 1e-12 or b.std() <= 1e-12:
        return None
    return float(np.clip(np.corrcoef(a.ravel(), b.ravel())[0, 1], -1, 1))


def stratified(frame: pd.DataFrame, limit: int, seed: int = 42) -> pd.DataFrame:
    """Fixed-seed round robin across labels, independent of model predictions."""
    groups = [part.sample(frac=1, random_state=seed).index.to_list()
              for _, part in frame.groupby("label")]
    indices = []
    while len(indices) < limit and any(groups):
        for group in groups:
            if group and len(indices) < limit:
                indices.append(group.pop())
    return frame.loc[indices].copy()


def occlusion(model, image: torch.Tensor, target: int, region: np.ndarray,
              window: int, stride: int) -> tuple[np.ndarray, dict]:
    """Signed target-logit drop for equal-size sliding windows.

    Zero in normalized space corresponds to the ImageNet channel means.
    Relevant and distant windows have identical sizes.
    """
    h, w = image.shape[-2:]
    window = min(window, h, w)
    ys = sorted(set(range(0, h-window+1, stride)) | {h-window})
    xs = sorted(set(range(0, w-window+1, stride)) | {w-window})
    coords = [(y, x) for y in ys for x in xs]
    total, counts = np.zeros((h, w)), np.zeros((h, w))
    near, far = [], []
    with torch.inference_mode():
        original = model(image.unsqueeze(0))[0, target].item()
        for start in range(0, len(coords), 16):
            batch_coords = coords[start:start+16]
            batch = image.unsqueeze(0).repeat(len(batch_coords), 1, 1, 1)
            for i, (y, x) in enumerate(batch_coords):
                batch[i, :, y:y+window, x:x+window] = 0
            drops = original - model(batch)[:, target].cpu().numpy()
            for (y, x), drop in zip(batch_coords, drops):
                sl = np.s_[y:y+window, x:x+window]
                total[sl] += drop
                counts[sl] += 1
                fraction = region[sl].mean()
                if fraction >= 0.3:
                    near.append(float(drop))
                elif fraction == 0:
                    far.append(float(drop))
    a, b = (float(np.mean(v)) if v else None for v in (near, far))
    return total / np.maximum(counts, 1), {"relevant_drop": a, "distant_drop": b,
                 "drop_difference": a-b if a is not None and b is not None else None,
                 "relevant_windows": len(near), "distant_windows": len(far)}


def heat_figure(path: Path, image, heat, random_heat, row, predicted: int, target: int,
                true_heat=None):
    panels = 4 if true_heat is not None else 3
    fig, axes = plt.subplots(1, panels, figsize=(3.6 * panels, 4))
    axes[0].imshow(image)
    axes[0].set_title(f"Reference: {LABELS[row.label]}\nPrediction: {LABELS[predicted]}")
    for ax, hm, title in zip(axes[1:], [heat, random_heat, true_heat],
                             [f"Trained: {LABELS[target]}", "Untrained, same target", "Trained: true class"]):
        ax.imshow(image)
        normalized = hm / max(float(hm.max()), 1e-12)
        ax.imshow(normalized, cmap="inferno", vmin=0, vmax=1, alpha=0.6 * normalized)
        ax.set_title(title)
    for ax in axes:
        ax.axis("off")
    fig.suptitle("Positive Grad-CAM (interpolated; not a causal explanation)")
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def pick_cases(frame: pd.DataFrame) -> pd.DataFrame:
    correct = frame[frame.correct]
    wrong = frame[~frame.correct]
    pieces = [correct.sample(n=min(3, len(correct)), random_state=42),
              wrong.sample(n=min(3, len(wrong)), random_state=42)]
    remaining = frame[~frame.image_id.isin(pd.concat(pieces).image_id)].dropna(subset=["enrichment"])
    if len(remaining):
        pieces += [remaining.nsmallest(2, "enrichment"), remaining.nlargest(1, "enrichment")]
    return pd.concat(pieces).drop_duplicates("image_id")


def safe_mean(series) -> float | None:
    valid = pd.Series(series).dropna()
    return float(valid.mean()) if len(valid) else None


def analyze_seed(model, random_model, data: Path, run: Path, frame: pd.DataFrame, cfg: dict, device):
    output = run / "xai"
    output.mkdir(parents=True, exist_ok=True)
    records, occlusions = [], []
    occ_ids = set(stratified(frame, cfg["occlusion_limit"]).image_id)
    for row in frame.itertuples():
        image = read_image(data / row.image)
        x = image_tensor(image).to(device)
        region = read_mask(data / row.relevance_mask)
        native, heat, pred, target = gradcam(model, x)
        rn, rh, _, _ = gradcam(random_model, x, target)
        mass, enrichment = regional_mass(heat, region)
        rmass, renrich = regional_mass(rh, region)
        records.append({"image_id": row.image_id, "label": row.label, "prediction": pred,
                        "correct": pred == row.label, "target": target, "region_area": float(region.mean()),
                        "mass": mass, "enrichment": enrichment, "random_mass": rmass,
                        "random_enrichment": renrich, "native_correlation": map_correlation(native, rn),
                        "native_height": native.shape[0], "native_width": native.shape[1]})
        if row.image_id in occ_ids:
            omap, stat = occlusion(model, x, target, region, cfg["occlusion_window"], cfg["occlusion_stride"])
            occlusions.append({"image_id": row.image_id, "target": target, **stat})
            np.save(output / f"{row.image_id}_occlusion.npy", omap.astype(np.float32))
    result = pd.DataFrame(records)
    result.to_csv(output / "gradcam_metrics.csv", index=False)
    occ = pd.DataFrame(occlusions)
    occ.to_csv(output / "occlusion_metrics.csv", index=False)
    categories = {}
    for label, group in result.groupby("label"):
        categories[LABELS[label]] = {"n": len(group), "enrichment_mean": safe_mean(group.enrichment),
                                    "random_enrichment_mean": safe_mean(group.random_enrichment)}
    paired = result.dropna(subset=["enrichment", "random_enrichment"])
    stats = {"n": len(result), "uniform_enrichment": 1.0,
             "zero_or_undefined_trained": int(result.enrichment.isna().sum()),
             "zero_or_undefined_random": int(result.random_enrichment.isna().sum()),
             "trained_enrichment_mean": safe_mean(result.enrichment),
             "random_enrichment_mean": safe_mean(result.random_enrichment),
             "paired_enrichment_difference": safe_mean(paired.enrichment-paired.random_enrichment),
             "mean_native_correlation": safe_mean(result.native_correlation),
             "correct_enrichment_mean": safe_mean(result[result.correct].enrichment),
             "incorrect_enrichment_mean": safe_mean(result[~result.correct].enrichment),
             "by_class": categories, "occlusion_n": len(occ),
             "occlusion_mean_drop_difference": safe_mean(occ.drop_difference) if len(occ) else None}
    write_json(output / "summary.json", stats)
    cases = pick_cases(result)
    cases.to_csv(output / "selected_cases.csv", index=False)
    by_id = frame.set_index("image_id")
    for item in cases.itertuples():
        row = by_id.loc[item.image_id]
        image = read_image(data / row.image)
        x = image_tensor(image).to(device)
        _, heat, pred, target = gradcam(model, x)
        _, rh, _, _ = gradcam(random_model, x, target)
        th = gradcam(model, x, int(row.label))[1] if pred != row.label else None
        heat_figure(output / f"{item.image_id}_gradcam.png", image, heat, rh, row, pred, target, th)
        occlusion_file = output / f"{item.image_id}_occlusion.npy"
        if occlusion_file.exists():
            omap = np.load(occlusion_file)
            fig, ax = plt.subplots(figsize=(5, 5))
            ax.imshow(image)
            scale = max(float(np.abs(omap).max()), 1e-9)
            artist = ax.imshow(omap, cmap="coolwarm", alpha=.55, vmin=-scale, vmax=scale)
            fig.colorbar(artist, ax=ax, label="Target logit drop")
            ax.set_title("Occlusion sensitivity")
            ax.axis("off")
            fig.tight_layout()
            fig.savefig(output / f"{item.image_id}_occlusion.png", dpi=160)
            plt.close(fig)
    fig, ax = plt.subplots(figsize=(6, 4))
    series = [result.enrichment.dropna(), result.random_enrichment.dropna()]
    if all(len(values) for values in series):
        ax.boxplot(series, tick_labels=["Trained", "Untrained"])
    ax.axhline(1, color="gray", linestyle="--", label="Uniform baseline")
    ax.set_ylabel("Regional enrichment")
    ax.legend()
    fig.tight_layout()
    fig.savefig(output / "enrichment.png", dpi=160)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ROOT / "data/generated")
    parser.add_argument("--out", type=Path, default=ROOT / "results/full")
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()
    torch.set_num_threads(2)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    all_rows = load_manifest(args.data)
    frame = all_rows[all_rows.split == "test"]
    if args.limit is not None:
        frame = stratified(frame, args.limit)
    checkpoints = sorted(args.out.glob("seed_*/checkpoint.pt"))
    if not checkpoints:
        raise FileNotFoundError("No checkpoints")
    for checkpoint in checkpoints:
        metadata = json.loads((checkpoint.parent / "run.json").read_text())
        model = load_checkpoint(checkpoint, device, args.data)
        seed_everything(913 + metadata["seed"])
        random_model = build_model(False).to(device).eval()
        analyze_seed(model, random_model, args.data, checkpoint.parent, frame,
                     metadata["config"]["explainability"], device)


if __name__ == "__main__":
    main()

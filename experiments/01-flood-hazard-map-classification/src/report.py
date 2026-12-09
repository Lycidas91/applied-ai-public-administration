"""Assemble measured results; never synthesize missing experiment outputs."""
from __future__ import annotations

import argparse
import json
import statistics
from pathlib import Path

from .common import ROOT, sha256


def read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def fmt(value):
    return "N/A" if value is None else f"{value:.4f}"


def aggregate(values):
    values = [value for value in values if value is not None]
    if not values:
        return "N/A"
    mean = statistics.mean(values)
    return fmt(mean) if len(values) == 1 else f"{mean:.4f} ± {statistics.stdev(values):.4f}"


def generate(data: Path, out: Path) -> Path:
    provenance = read(data / "provenance.json")
    audit = read(data / "audit.json")
    synthetic = provenance["source_mode"] != "official"
    expected_seeds = provenance["config"]["experiment"]["seeds"]
    if synthetic:
        expected_seeds = expected_seeds[:1]
    if provenance["manifest_sha256"] != sha256(data / "manifest.csv"):
        raise ValueError("Dataset manifest checksum mismatch")
    baselines = read(out / "baselines.json")
    runs = []
    for seed in expected_seeds:
        run = out / f"seed_{seed}"
        metadata = read(run / "run.json")
        if metadata["dataset_sha256"] != provenance["manifest_sha256"] or metadata["smoke"] != synthetic:
            raise ValueError("Run metadata does not match the dataset")
        runs.append((seed, metadata, read(run / "classification.json"), read(run / "xai/summary.json"),
                     read(run / "robustness/summary.json"), (run / "git_commit.txt").read_text().strip()))
    lines = ["# Measured experiment report", "",
             "**Synthetic software verification only; not scientific findings.**" if synthetic
             else "**Official-data experiment; interpret with the protocol and limitations.**", "",
             f"- Dataset manifest SHA-256: {provenance['manifest_sha256']}",
             f"- Main images: {audit['main_samples']}; base maps: {audit['base_maps']}; challenge: {audit['challenge_samples']}",
             f"- Training commits: {', '.join(sorted(set(run[-1] for run in runs)))}",
             "", "## H1 — Classification on held-out geography", "",
             "| Seed | Accuracy | Macro-F1 | Block-bootstrap 95% interval | False outside rate |",
             "| --- | ---: | ---: | --- | ---: |"]
    for seed, _, score, _, _, _ in runs:
        interval = score["macro_f1_bootstrap"]["interval"]
        ci = "N/A" if interval is None else f"[{interval[0]:.4f}, {interval[1]:.4f}]"
        lines.append(f"| {seed} | {fmt(score['accuracy'])} | {fmt(score['macro_f1'])} | {ci} | {fmt(score['false_outside_rate'])} |")
    lines += ["", f"Macro-F1 across seeds (mean ± sample SD where applicable): {aggregate([r[2]['macro_f1'] for r in runs])}.",
              f"Majority baseline Macro-F1: {fmt(baselines['majority']['macro_f1'])}.",
              f"RGB histogram baseline Macro-F1: {fmt(baselines['rgb_histogram_logistic']['macro_f1'])}.",
              "These are descriptive comparisons; neither accuracy nor baseline superiority demonstrates causal reasoning.",
              "", "## H2 — Regional attribution and sanity check", "",
              "| Seed | n | Trained enrichment | Random enrichment | Paired difference | Undefined trained/random | Occlusion drop difference |",
              "| --- | ---: | ---: | ---: | ---: | --- | ---: |"]
    for seed, _, _, xai, _, _ in runs:
        lines.append(f"| {seed} | {xai['n']} | {fmt(xai['trained_enrichment_mean'])} | {fmt(xai['random_enrichment_mean'])} | "
                     f"{fmt(xai['paired_enrichment_difference'])} | {xai['zero_or_undefined_trained']}/{xai['zero_or_undefined_random']} | "
                     f"{fmt(xai['occlusion_mean_drop_difference'])} |")
    lines += ["", "Uniform activation has enrichment 1.0. Undefined maps are excluded from means and counted above.",
              "Mask agreement and occlusion are complementary plausibility evidence, not proof of an internal decision rule.",
              "", "## H3 — Counterfactual behavior", "",
              "| Seed | Edit | n | Both correct | Prediction stability |",
              "| --- | --- | ---: | ---: | ---: |"]
    for seed, _, _, _, robustness, _ in runs:
        for edit, value in robustness.items():
            lines.append(f"| {seed} | {edit} | {value['n']} | {fmt(value['both_correct_rate'])} | {fmt(value['prediction_stability_rate'])} |")
    lines += ["", "For proposal movement, both-correct transitions are the central measure. For label-preserving edits, stability alone is insufficient if the original prediction was wrong.",
              "", "## Reproducibility and interpretation", "",
              "Each seed directory contains detailed metrics, predictions, learning curves, confusion matrix, selected explanations and counterfactual examples.",
              "Inspect challenge results and failure cases separately. Report achieved sample sizes, any protocol deviations, model limitations and the actual source snapshot.",
              "A deterministic GIS intersection is preferable whenever vector geometry is available. These results do not authorize any administrative decision.",
              "", "This report was generated directly from recorded outputs; it does not replace qualitative review.", ""]
    path = out / "summary.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    print(path)
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ROOT / "data/generated")
    parser.add_argument("--out", type=Path, default=ROOT / "results/full")
    args = parser.parse_args()
    generate(args.data, args.out)


if __name__ == "__main__":
    main()

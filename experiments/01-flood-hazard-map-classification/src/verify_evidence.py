"""Verify archived measurements without loading model weights or map data."""
from __future__ import annotations

import csv
import gzip
import hashlib
import io
import json
import math
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEEDS = (42, 123, 2026)
LABELS = (0, 1, 2)


def require(condition, message: str) -> None:
    if not condition:
        raise ValueError(message)


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def rows(path: Path):
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def truth(value: str) -> bool:
    require(value in {"True", "False"}, f"Invalid boolean: {value}")
    return value == "True"


def number(row, field):
    return float(row[field]) if row[field] else None


def mean(values):
    return statistics.mean(values)


def close(a, b, label):
    require(math.isclose(a, b, rel_tol=1e-8, abs_tol=1e-8), f"Mismatch {label}: {a} != {b}")


def verify(root: Path = ROOT) -> dict:
    evidence = root / "results/evidence"
    manifest = load(evidence / "file_manifest.json")
    for item in manifest:
        data = (root / item["path"]).read_bytes()
        require(len(data) == item["size"], f"Size mismatch: {item['path']}")
        require(hashlib.sha256(data).hexdigest() == item["sha256"], f"SHA-256 mismatch: {item['path']}")
        git_blob = b"blob " + str(len(data)).encode() + b"\x00" + data
        require(hashlib.sha1(git_blob).hexdigest() == item["git_blob_sha"], f"Git blob mismatch: {item['path']}")

    overall = load(evidence / "classification_summary.json")
    dataset = evidence / "dataset"
    provenance = load(dataset / "provenance.json")
    require(provenance["source_mode"] == "official" and provenance["pilot"] is False, "Expected the final official dataset")
    csv_bytes = gzip.decompress((dataset / "manifest.csv.gz").read_bytes())
    manifest_hash = hashlib.sha256(csv_bytes).hexdigest()
    require(manifest_hash == provenance["manifest_sha256"], "Generated manifest checksum mismatch")
    audit = load(dataset / "audit.json")
    transcription = load(evidence / "dataset_audit_record.json")
    require(audit == transcription["audit"] and manifest_hash == transcription["dataset_manifest_sha256"], "Audit record mismatch")
    dataset_rows = list(csv.DictReader(io.StringIO(csv_bytes.decode("utf-8"), newline="")))
    require(len(dataset_rows) == len({row["image_id"] for row in dataset_rows}) == audit["main_samples"] + audit["challenge_samples"], "Dataset IDs or size mismatch")
    references = {
        split: {row["image_id"]: int(row["label"]) for row in dataset_rows if row["split"] == split}
        for split in ("test", "challenge")
    }
    all_grad, all_occ, all_edits = [], [], []
    all_results, all_challenge = [], []
    dataset_hash, config, test_reference, challenge_reference = None, None, None, None
    for seed in SEEDS:
        run = evidence / f"seed_{seed}"
        metadata = load(run / "run.json")
        require(metadata["dataset_sha256"] == manifest_hash and metadata["config"] == provenance["config"], "Training run does not match the final provenance")
        require(metadata["seed"] == seed and not metadata["smoke"], "Unexpected run identity")
        if dataset_hash is None:
            dataset_hash, config = metadata["dataset_sha256"], metadata["config"]
        require(metadata["dataset_sha256"] == dataset_hash and metadata["config"] == config, "Run protocol mismatch")
        history = rows(run / "history.csv")
        best = max(history, key=lambda row: float(row["val_macro_f1"]))
        require(int(best["epoch"]) == metadata["best_epoch"], "Checkpoint epoch mismatch")
        close(float(best["val_macro_f1"]), metadata["val_macro_f1"], "Validation Macro-F1")
        predictions = rows(run / "predictions.csv")
        labels = {row["image_id"]: int(row["label"]) for row in predictions}
        require(labels == references["test"], "Test predictions differ from the dataset manifest")
        require(len(labels) == len(predictions) == 900, "Unexpected test size or duplicate ID")
        if test_reference is None:
            test_reference = labels
        require(labels == test_reference, "Test reference differs across seeds")
        require(all(sum(v == k for v in labels.values()) == 300 for k in LABELS), "Unbalanced test set")
        matrix = [[0] * 3 for _ in LABELS]
        for row in predictions:
            matrix[int(row["label"])][int(row["prediction"])] += 1
        acc = sum(matrix[i][i] for i in LABELS) / 900
        f1 = mean(2 * matrix[i][i] / (sum(matrix[i]) + sum(r[i] for r in matrix)) for i in LABELS)
        false_outside = (matrix[1][0] + matrix[2][0]) / 600
        saved = load(run / "classification.json")
        require(matrix == saved["confusion_matrix"], "Confusion matrix mismatch")
        close(acc, saved["accuracy"], "Test accuracy")
        close(f1, saved["macro_f1"], "Macro-F1")
        close(false_outside, saved["false_outside_rate"], "False-outside rate")
        challenge = rows(run / "challenge_predictions.csv")
        challenge_labels = {row["image_id"]: int(row["label"]) for row in challenge}
        require(challenge_labels == references["challenge"], "Challenge predictions differ from the dataset manifest")
        require(len(challenge_labels) == len(challenge) == 300 and set(challenge_labels.values()) == {1}, "Unexpected challenge composition")
        if challenge_reference is None:
            challenge_reference = challenge_labels
        require(challenge_reference == challenge_labels, "Challenge reference differs across seeds")
        challenge_counts = [sum(int(row["prediction"]) == k for row in challenge) for k in LABELS]
        close(challenge_counts[1] / 300, saved["challenge"]["accuracy"], "Challenge recall")
        all_challenge.extend(challenge)
        grad = rows(run / "xai/gradcam_metrics.csv")
        require(len(grad) == 900 and {row["image_id"]: int(row["label"]) for row in grad} == labels, "Attribution IDs mismatch")
        predicted = {row["image_id"]: int(row["prediction"]) for row in predictions}
        require(all(int(row["prediction"]) == predicted[row["image_id"]] and int(row["target"]) == int(row["prediction"]) for row in grad), "Attribution target mismatch")
        xai = load(run / "xai/summary.json")
        valid = [row for row in grad if number(row, "random_enrichment") is not None]
        close(mean(float(row["enrichment"]) for row in grad), xai["trained_enrichment_mean"], "Trained enrichment")
        close(mean(float(row["random_enrichment"]) for row in valid), xai["random_enrichment_mean"], "Random enrichment")
        close(mean(float(row["enrichment"]) - float(row["random_enrichment"]) for row in valid), xai["paired_enrichment_difference"], "Paired difference")
        require(len(grad) - len(valid) == xai["zero_or_undefined_random"], "Undefined random count mismatch")
        occ = rows(run / "xai/occlusion_metrics.csv")
        require(len(occ) == 90, "Unexpected occlusion count")
        close(mean(float(row["drop_difference"]) for row in occ), xai["occlusion_mean_drop_difference"], "Occlusion mean difference")
        edits = rows(run / "robustness/counterfactuals.csv")
        robustness = load(run / "robustness/summary.json")
        for edit in ("move_proposal", "background", "style_alpha"):
            group = [row for row in edits if row["edit"] == edit]
            require(len(group) == 300, "Unexpected controlled edit count")
            for row in group:
                require(truth(row["both_correct"]) == (row["true_before"] == row["pred_before"] and row["true_after"] == row["pred_after"]), "Both-correct mismatch")
                require(truth(row["prediction_changed"]) == (row["pred_before"] != row["pred_after"]), "Stability mismatch")
            close(mean(truth(row["both_correct"]) for row in group), robustness[edit]["both_correct_rate"], "Both-correct rate")
            close(mean(not truth(row["prediction_changed"]) for row in group), robustness[edit]["prediction_stability_rate"], "Stability rate")
        all_grad.extend(grad)
        all_occ.extend(occ)
        all_edits.extend(edits)
        all_results.append({"seed": seed, "accuracy": acc, "macro_f1": f1, "false_outside_rate": false_outside, "challenge_counts": challenge_counts, "epochs": len(history), "best_epoch": int(best["epoch"]), "val_accuracy": float(best["val_accuracy"]), "val_macro_f1": float(best["val_macro_f1"])})

    metrics = ("accuracy", "macro_f1", "false_outside_rate")
    for field in metrics:
        values = [row[field] for row in all_results]
        close(mean(values), overall["mean"][field], field)
        close(statistics.stdev(values), overall["sample_sd"][field], f"SD {field}")
    valid = [row for row in all_grad if number(row, "random_enrichment") is not None]
    result = {
        "verified_files": len(manifest),
        "dataset_manifest_sha256": dataset_hash,
        "runs": all_results,
        "mean": {field: mean(row[field] for row in all_results) for field in metrics},
        "sample_sd": {field: statistics.stdev(row[field] for row in all_results) for field in metrics},
        "challenge_prediction_counts": {str(k): sum(int(row["prediction"]) == k for row in all_challenge) for k in LABELS},
        "gradcam": {"n": len(all_grad), "mean_region_area": mean(float(row["region_area"]) for row in all_grad), "mean_mass": mean(float(row["mass"]) for row in all_grad), "mean_enrichment": mean(float(row["enrichment"]) for row in all_grad), "enrichment_above_uniform": sum(float(row["enrichment"]) > 1 for row in all_grad), "valid_random_pairs": len(valid), "mean_paired_difference": mean(float(row["enrichment"]) - float(row["random_enrichment"]) for row in valid)},
        "occlusion": {"n": len(all_occ), "mean_relevant_drop": mean(float(row["relevant_drop"]) for row in all_occ), "mean_distant_drop": mean(float(row["distant_drop"]) for row in all_occ), "positive_difference_count": sum(float(row["drop_difference"]) > 0 for row in all_occ)},
        "robustness": {},
    }
    for edit in ("move_proposal", "background", "style_alpha"):
        group = [row for row in all_edits if row["edit"] == edit]
        result["robustness"][edit] = {"n": len(group), "both_correct": mean(truth(row["both_correct"]) for row in group), "stability": mean(not truth(row["prediction_changed"]) for row in group), "before_accuracy": mean(row["true_before"] == row["pred_before"] for row in group), "after_accuracy": mean(row["true_after"] == row["pred_after"] for row in group)}
    return result


if __name__ == "__main__":
    result = verify()
    require(result == load(ROOT / "results/evidence/verified_aggregate.json"), "Published aggregate differs from recalculated measurements")
    print(json.dumps(result, indent=2))

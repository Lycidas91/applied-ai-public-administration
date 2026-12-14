"""Verify the frozen protocol and its inputs without a GPU, network or third-party imports."""

from __future__ import annotations

import csv
import gzip
import hashlib
import io
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIRST = ROOT.parent / "01-flood-hazard-map-classification"
EVIDENCE = FIRST / "results/evidence"
PARAMETERS = ROOT / "config/XAI_Teil_2_Pruefparameter_v1.0.json"
FIELDS = ("image", "base", "flood_mask", "proposal_mask", "relevance_mask")
SPLITS = {"test": "predictions.csv", "challenge": "challenge_predictions.csv"}


def require(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(message)


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_json(path: Path) -> dict:
    return json.loads(path.read_bytes())


def files_by_path(rows) -> dict[str, str]:
    files = {}
    for row in rows:
        for field in FIELDS:
            path, expected = row[field], row[field + "_sha256"]
            require(files.setdefault(path, expected) == expected, f"Conflicting hashes for {path}")
    return files


def predictions(seed: int, split: str) -> dict[str, dict]:
    src = EVIDENCE / f"seed_{seed}" / SPLITS[split]
    with src.open(encoding="utf-8", newline="") as stream:
        items = list(csv.DictReader(stream))
    data = {r["image_id"]: r for r in items}
    require(len(data) == len(items), f"Duplicate ID in {src.name}")
    return data


def verify_archive() -> tuple[dict, list[dict], dict]:
    """Only trust manifest file names after comparing with the pinned protocol."""
    pins = read_json(ROOT / "config/inputs.json")
    for path, expected in pins["sha256"].items():
        require(digest(ROOT / path) == expected, f"Unexpected content in {path}")
    params = read_json(PARAMETERS)
    origin = params["quellen_teil_1"]
    for path, expected in params["dokumente_sha256"].items():
        require(digest(ROOT / "docs" / path) == expected, f"Protocol mismatch in {path}")
    evidence = origin["gepruefte_archivdateien_sha256"]
    for path, expected in evidence.items():
        require(digest(FIRST / path) == expected, f"Archive mismatch in {path}")
    raw = gzip.decompress((EVIDENCE / "dataset/manifest.csv.gz").read_bytes())
    identity = hashlib.sha256(raw).hexdigest()
    prov = read_json(EVIDENCE / "dataset/provenance.json")
    require(
        identity == prov["manifest_sha256"] == origin["manifest_entpackt_sha256"],
        "Unexpected manifest identity",
    )
    rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8"), newline="")))
    require(len(rows) == len({r["image_id"] for r in rows}) == 6300, "Invalid manifest IDs")
    plan = params["plan_teil_2"]
    seeds = plan["bildmodelle"]["seeds"]
    require(
        seeds == prov["config"]["experiment"]["seeds"] == [42, 123, 2026],
        "Unexpected image-model seeds",
    )
    require(
        prov["config"]["model"]
        == {"architecture": "resnet18", "pretrained": True, "num_classes": 3},
        "Unexpected model configuration",
    )
    require(prov["source_mode"] == "official" and prov["pilot"] is False, "Wrong data source")
    for seed in seeds:
        run = read_json(EVIDENCE / f"seed_{seed}/run.json")
        require(
            run["seed"] == seed
            and run["smoke"] is False
            and run["dataset_sha256"] == identity
            and run["config"] == prov["config"],
            f"Seed {seed} configuration mismatch",
        )
        for split in SPLITS:
            expected = {r["image_id"]: r["label"] for r in rows if r["split"] == split}
            got = predictions(seed, split)
            require(
                {key: r["label"] for key, r in got.items()} == expected,
                f"Image and label mismatch for seed {seed}, split {split}",
            )
    counts = {f: len({r[f] for r in rows}) for f in FIELDS}
    require(len(files_by_path(rows)) == sum(counts.values()) == 20900, "Invalid asset inventory")
    decoder = plan["decoder"]
    n = len(seeds) * len(decoder["verfahren_mit_training"]) * len(decoder["starts"])
    require(n == decoder["anzahl_laeufe"] == 27, "Run plan mismatch")
    summary = {
        "protocol_version": params["version"],
        "reference_commit": origin["dokumentations_commit"],
        "image_model_seeds": seeds,
        "manifest_sha256": identity,
        "rows": len(rows),
        "splits": {k: sum(r["split"] == k for r in rows) for k in ("train", "val", *SPLITS)},
        "verified_archive_files_in_protocol": len(evidence),
        "planned_decoder_runs": n,
        "expected_local_files_by_type": counts,
        "expected_local_files": sum(counts.values()),
    }
    return params, rows, summary

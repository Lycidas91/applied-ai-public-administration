"""Check the evidence archive or replay all original held-out cases with local files."""

from __future__ import annotations

import argparse
import json
import platform
import sys
from datetime import UTC, datetime
from pathlib import Path

from .archive import (
    EVIDENCE,
    FIRST,
    ROOT,
    digest,
    files_by_path,
    read_json,
    require,
    verify_archive,
)


def file_status(path: Path, expected: str) -> str:
    try:
        return "ok" if digest(path) == expected else "mismatch"
    except FileNotFoundError:
        return "missing"
    except OSError:
        return "unreadable"


def check_assets(data: Path, rows: list[dict]) -> dict:
    expected_files = files_by_path(rows)
    counts = {"ok": 0, "missing": 0, "mismatch": 0, "unreadable": 0}
    examples = []
    for name, expected in expected_files.items():
        status = file_status(data / name, expected)
        counts[status] += 1
        if status != "ok" and len(examples) < 10:
            examples.append({"file": name, "status": status})
    return {
        "counts": counts,
        "first_issues": examples,
        "passed": counts["ok"] == len(expected_files),
    }


def record_status(path: Path, original: Path, fields: tuple[str, ...]) -> str:
    """Compare relevant values even when paths or JSON formatting differ across machines."""
    try:
        local = read_json(path)
        saved = read_json(original)
        return "ok" if all(local[k] == saved[k] for k in fields) else "mismatch"
    except FileNotFoundError:
        return "missing"
    except (ValueError, KeyError, TypeError, UnicodeError):
        return "invalid"
    except OSError:
        return "unreadable"


def check_local(
    original: Path, params: dict, rows: list[dict], batch_size: int, device: str
) -> dict:
    require(batch_size > 0, "Batch size must be positive")
    data = original / "data/generated"
    runs = original / "results/full"
    origin = params["quellen_teil_1"]
    manifest = file_status(data / "manifest.csv", origin["manifest_entpackt_sha256"])
    provenance = record_status(
        data / "provenance.json",
        EVIDENCE / "dataset/provenance.json",
        (
            "manifest_sha256",
            "config",
            "source_mode",
            "pilot",
            "image_size",
            "coverage_sha256",
            "metadata_sha256",
            "capabilities_sha256",
        ),
    )
    models = {}
    report = {
        "manifest": manifest,
        "provenance": provenance,
        "models": models,
        "batch_size": batch_size,
        "replay": "not_run",
        "passed": False,
    }
    for seed, expected in origin["gewichte_sha256_laut_archiv"].items():
        folder = f"seed_{seed}"
        models[seed] = {
            "checkpoint": file_status(runs / folder / "checkpoint.pt", expected),
            "run_config": record_status(
                runs / folder / "run.json",
                EVIDENCE / folder / "run.json",
                ("seed", "smoke", "dataset_sha256", "best_epoch", "config"),
            ),
        }
    # Always enumerate from the verified archive, even if the local CSV is incomplete.
    print("Checking original image and mask files ...", file=sys.stderr, flush=True)
    report["assets"] = check_assets(data, rows)
    if (
        manifest != "ok"
        or provenance != "ok"
        or not report["assets"]["passed"]
        or any(value != "ok" for model in models.values() for value in model.values())
    ):
        report["reason"] = "Input checks failed. No checkpoint was loaded."
        return report
    try:
        from .replay import environment, replay

        target, report["environment"] = environment(device)
        ref = params["plan_teil_2"]["referenz"]
        limits = {k: ref[k] for k in ("atol", "rtol")}
        test_count = sum(r["split"] == "test" for r in rows)
        challenge_count = sum(r["split"] == "challenge" for r in rows)
        for seed, expected in origin["gewichte_sha256_laut_archiv"].items():
            print(
                f"Checking seed {seed} on {test_count} test and {challenge_count} challenge images ...",
                file=sys.stderr,
                flush=True,
            )
            checkpoint = runs / f"seed_{seed}" / "checkpoint.pt"
            models[seed]["replay"] = replay(
                int(seed), checkpoint, expected, rows, data, batch_size, target, limits
            )
        report["passed"] = all(model["replay"]["passed"] for model in models.values())
        report["replay"] = "passed" if report["passed"] else "class_mismatch"
    except (ImportError, OSError, RuntimeError, ValueError, AttributeError) as error:
        report["replay"] = "error"
        report["reason"] = f"{type(error).__name__}: {error}"
    return report


def choose_original() -> Path:
    """Let a Windows user point a fresh checkout to the original experiment directory."""
    if (FIRST / "data/generated/manifest.csv").is_file():
        return FIRST
    try:
        import tkinter as tk
        from tkinter import filedialog

        try:
            root = tk.Tk()
        except tk.TclError as error:
            raise ValueError("No display available. Use --original PATH") from error
        root.withdraw()
        try:
            chosen = filedialog.askdirectory(
                title="Originalordner 01-flood-hazard-map-classification aus Teil 1 auswählen",
                mustexist=True,
                parent=root,
            )
        finally:
            root.destroy()
    except (ImportError, RuntimeError) as error:
        raise ValueError("No folder picker available. Use --original PATH") from error
    if not chosen:
        raise ValueError("Folder selection cancelled")
    folder = Path(chosen)
    child = folder / "experiments" / FIRST.name
    return child if child.is_dir() else folder


def main(args=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--archive-only", action="store_true", help="No local model or image checks")
    mode.add_argument("--choose", action="store_true", help="Pick an existing Experiment 01 folder")
    mode.add_argument(
        "--original",
        type=Path,
        default=FIRST,
        help="Experiment 01 directory containing data/generated and results/full",
    )
    parser.add_argument("--device", choices=["cpu", "cuda", "auto"], default="auto")
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument(
        "--report", action="store_true", help="Also write a new JSON in results/local"
    )
    options = parser.parse_args(args)
    if options.batch_size < 1:
        parser.error("--batch-size must be positive")
    report = {
        "mode": "archive_only" if options.archive_only else "local_replay",
        "local_replay_passed": False,
    }
    code = 1
    try:
        params, rows, report["archive"] = verify_archive()
        if options.archive_only:
            code = 0
        else:
            report["python"] = platform.python_version()
            report["checker_sha256"] = {
                name: digest(ROOT / "src" / name)
                for name in ("archive.py", "preflight.py", "replay.py")
            }
            original = choose_original() if options.choose else options.original
            local = check_local(original, params, rows, options.batch_size, options.device)
            report["local"] = local
            report["local_replay_passed"] = local["passed"]
            code = 0 if local["passed"] else 2
    except (ValueError, KeyError, TypeError, OSError, EOFError) as error:
        report["error"] = str(error)
    text = json.dumps(report, indent=2, allow_nan=False) + "\n"
    print(text, end="")
    if options.report:
        folder = ROOT / "results/local"
        folder.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S.%fZ")
        path = folder / f"preflight-{stamp}.json"
        with path.open("x", encoding="utf-8") as output:
            output.write(text)
        print(f"Report: {path}", file=sys.stderr)
    return code


if __name__ == "__main__":
    sys.exit(main())

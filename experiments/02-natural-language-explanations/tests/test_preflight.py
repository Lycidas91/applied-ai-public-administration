"""Integrity, split isolation and negative tests with no private files."""

from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.archive import (
    EVIDENCE,
    FIELDS,
    ROOT,
    digest,
    files_by_path,
    read_json,
    verify_archive,
)
from src.check_geography import eligible_blocks, starts
from src.preflight import check_assets, main, record_status


class ArchiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.params, cls.rows, cls.summary = verify_archive()

    def test_inventory_and_recorded_report(self):
        report = read_json(ROOT / "results/archive.json")
        self.assertEqual(self.summary, report["archive"])
        self.assertEqual(
            self.summary["splits"], {"train": 4200, "val": 900, "test": 900, "challenge": 300}
        )
        self.assertFalse(report["local_replay_passed"])
        for attr in ("spatial_block_id", "base_map_id"):
            groups = {
                k: {r[attr] for r in self.rows if r["split"] == k} for k in self.summary["splits"]
            }
            self.assertEqual(groups["test"], groups["challenge"])
            self.assertTrue(groups["train"].isdisjoint(groups["test"] | groups["val"]))
            self.assertTrue(groups["test"].isdisjoint(groups["val"]))

    def test_no_pilot_geography(self):
        p = read_json(EVIDENCE / "dataset/provenance.json")
        pilots = read_json(ROOT / "data/pilot_blocks.json")
        available = set(eligible_blocks(p, self.rows, pilots))
        self.assertEqual(len(available), 27)
        self.assertEqual(set(eligible_blocks(p, self.rows, [])) - available, {"22_290", "26_287"})
        for pilot in pilots:
            self.assertEqual(sum(pilot["base_maps_per_block"].values()), 30)
            self.assertTrue(available.isdisjoint(pilot["base_maps_per_block"]))

    def test_complete_global_grid(self):
        for index in (14, 280, 290):
            for shift in (0, 512):
                lower = 20000 * index + 1024
                upper = 20000 * (index + 1) - 2048
                expected = [n for n in range(lower, upper + 1) if n % 1024 == shift]
                self.assertEqual(list(starts(index, 1024, 20000, 1024, shift)), expected)

    def test_disagreeing_manifest_hash_is_rejected(self):
        other = dict(self.rows[0], base_sha256="0" * 64)
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            files_by_path([self.rows[0], other])

    def test_changed_parameter_file_is_rejected(self):
        with (
            patch("src.archive.digest", return_value="0" * 64),
            self.assertRaisesRegex(ValueError, "Unexpected content"),
        ):
            verify_archive()

    def test_missing_originals_do_not_pass(self):
        out = io.StringIO()
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(out):
            self.assertEqual(main(["--original", tmp]), 2)
        report = json.loads(out.getvalue())
        self.assertFalse(report["local_replay_passed"])
        self.assertEqual(report["local"]["assets"]["counts"]["missing"], 20900)
        self.assertEqual(report["local"]["replay"], "not_run")
        self.assertEqual(set(report["local"]["models"]), {"42", "123", "2026"})

    def test_assets_and_record_corruption(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            row = {}
            for name in FIELDS:
                p = root / name
                p.write_bytes(b"synthetic")
                row[name], row[name + "_sha256"] = name, digest(p)
            self.assertTrue(check_assets(root, [row])["passed"])
            (root / "image").write_bytes(b"changed")
            (root / "base").unlink()
            check = check_assets(root, [row, row])
            self.assertEqual(
                check["counts"], {"ok": 3, "missing": 1, "mismatch": 1, "unreadable": 0}
            )
            self.assertFalse(check["passed"])
            meta = root / "run.json"
            ref = EVIDENCE / "seed_42/run.json"
            meta.write_bytes(ref.read_bytes())
            self.assertEqual(record_status(meta, ref, ("seed", "config")), "ok")
            meta.write_text('{"seed": 123}')
            self.assertEqual(record_status(meta, ref, ("seed",)), "mismatch")
            meta.write_text("invalid")
            self.assertEqual(record_status(meta, ref, ("seed",)), "invalid")

    def test_geography_bound_and_fallback(self):
        rule = self.params["plan_teil_2"]["stichprobe"]["G"]
        screen = read_json(ROOT / "results/geography.json")
        block_counts = screen["counts_by_block_original_shifted"]
        self.assertEqual(
            set(block_counts),
            set(
                eligible_blocks(
                    read_json(EVIDENCE / "dataset/provenance.json"),
                    self.rows,
                    read_json(ROOT / "data/pilot_blocks.json"),
                )
            ),
        )
        available = sum(sum(pair) > 0 for pair in block_counts.values())
        capacity = sum(
            min(rule["max_karten_je_block"], sum(pair)) for pair in block_counts.values()
        )
        self.assertEqual(screen["upper_bound_maps"], capacity)
        self.assertEqual(screen["blocks_with_candidates"], available)
        self.assertEqual((capacity, available), (33, 7))
        self.assertTrue(screen["G_ruled_out"])
        self.assertLess(capacity, rule["grundkarten"])
        self.assertLess(available, rule["neue_bloecke_min"])

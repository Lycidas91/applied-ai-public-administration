"""Synthetic CPU smoke test. All tensors, images and weights are temporary."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import torch
from PIL import Image
from torchvision.models import resnet18

from src.archive import digest
from src.replay import image_tensor, inspect_batch, load_frozen, replay, state_hash


class ReplayTests(unittest.TestCase):
    def test_synthetic_checkpoint_and_inference(self):
        torch.manual_seed(42)
        torch.set_num_threads(2)
        device = torch.device("cpu")
        limits = {"atol": 0.0001, "rtol": 0.00001}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "checkpoint.pt"
            model = resnet18(weights=None, num_classes=3)
            torch.save(model.state_dict(), path)
            sha = digest(path)
            with patch("torch.load") as loader:
                with self.assertRaisesRegex(ValueError, "unrecognized"):
                    load_frozen(path, "0" * 64, device)
                loader.assert_not_called()
            net = load_frozen(path, sha, device)
            self.assertEqual(state_hash(net), state_hash(model))
            self.assertFalse(any(p.requires_grad for p in net.parameters()))
            pixels = np.random.default_rng(42).integers(0, 256, (512, 512, 3), dtype=np.uint8)
            Image.fromarray(pixels).save(root / "test.png")
            image = image_tensor(root / "test.png")
            expected = (pixels[0, 0] / 255.0 - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]
            np.testing.assert_allclose(image[:, 0, 0].numpy(), expected, atol=1e-6)
            model.eval()
            with torch.inference_mode():
                expected_scores = model(image[None]).softmax(1)[0]
            before = state_hash(net)
            scores, error = inspect_batch(net, image[None], **limits)
            torch.testing.assert_close(scores[0], expected_scores)
            self.assertLess(error, 0.0001)
            self.assertEqual(before, state_hash(net))
            self.assertFalse(net.layer4._forward_hooks)
            with self.assertRaisesRegex(ValueError, "shape"):
                inspect_batch(net, image[None, :, :256, :256], **limits)
            self.assertFalse(net.layer4._forward_hooks)
            net.train()
            with self.assertRaisesRegex(ValueError, "frozen"):
                inspect_batch(net, image[None], **limits)
            rows = [{"split": s, "image_id": s, "image": "test.png"} for s in ("test", "challenge")]
            label = int(expected_scores.argmax())
            ref = {f"score_{i}": float(score) for i, score in enumerate(expected_scores)}

            def reference(seed, split):
                pred = label if split == "test" else (label + 1) % 3
                return {split: dict(ref, prediction=pred)}

            with patch("src.replay.predictions", side_effect=reference):
                result = replay(42, path, sha, rows, root, 16, device, limits)
            self.assertEqual(result["splits"]["test"]["class_mismatches"], 0)
            self.assertEqual(result["splits"]["challenge"]["class_mismatches"], 1)
            self.assertFalse(result["passed"])
            self.assertEqual(result["state_sha256_before"], result["state_sha256_after"])

    def test_complete_local_path_on_synthetic_inputs(self):
        """Use the production local gate with a small, isolated set of test-only pins."""
        from src.archive import EVIDENCE, FIELDS, PARAMETERS, read_json
        from src.preflight import check_local

        torch.manual_seed(101)
        torch.set_num_threads(2)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = root / "data/generated"
            data.mkdir(parents=True)
            params = read_json(PARAMETERS)
            origin = params["quellen_teil_1"]
            # The synthetic manifest does not replace the independently verified real archive.
            (data / "manifest.csv").write_bytes(b"synthetic-fixture")
            origin["manifest_entpackt_sha256"] = digest(data / "manifest.csv")
            (data / "provenance.json").write_bytes(
                (EVIDENCE / "dataset/provenance.json").read_bytes()
            )
            rows = []
            for split in ("test", "challenge"):
                row = {"image_id": split, "split": split}
                for field in FIELDS:
                    file = data / f"{split}-{field}.png"
                    Image.new("RGB", (512, 512), (35, 155, 204)).save(file)
                    row[field], row[field + "_sha256"] = file.name, digest(file)
                rows.append(row)
            refs = {}
            for seed in origin["gewichte_sha256_laut_archiv"]:
                target = root / "results/full" / f"seed_{seed}"
                target.mkdir(parents=True)
                (target / "run.json").write_bytes(
                    (EVIDENCE / target.name / "run.json").read_bytes()
                )
                model = resnet18(weights=None, num_classes=3).eval()
                torch.save(model.state_dict(), target / "checkpoint.pt")
                origin["gewichte_sha256_laut_archiv"][seed] = digest(target / "checkpoint.pt")
                with torch.inference_mode():
                    scores = model(image_tensor(data / rows[0]["image"])[None]).softmax(1)[0]
                refs[int(seed)] = {
                    "prediction": int(scores.argmax()),
                    **{f"score_{i}": v for i, v in enumerate(scores.tolist())},
                }
            with patch(
                "src.replay.predictions", side_effect=lambda seed, split: {split: refs[seed]}
            ):
                report = check_local(root, params, rows, 16, "cpu")
            self.assertTrue(report["passed"], report)
            self.assertEqual(len(report["models"]), 3)
            (data / rows[0]["flood_mask"]).write_bytes(b"changed")
            with patch("torch.load") as loader:
                report = check_local(root, params, rows, 16, "cpu")
                self.assertFalse(report["passed"])
                loader.assert_not_called()

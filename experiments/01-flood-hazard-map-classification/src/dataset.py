"""Image-only PyTorch dataset; reference masks remain outside model inputs."""
from __future__ import annotations

import json
import random
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from PIL import Image
from torch.utils.data import Dataset, DataLoader

from .common import sha256

MEAN = torch.tensor([0.485, 0.456, 0.406]).view(3, 1, 1)
STD = torch.tensor([0.229, 0.224, 0.225]).view(3, 1, 1)


def load_manifest(root: Path) -> pd.DataFrame:
    manifest = root / "manifest.csv"
    meta = json.loads((root / "provenance.json").read_text(encoding="utf-8"))
    if sha256(manifest) != meta["manifest_sha256"]:
        raise ValueError("Dataset manifest checksum mismatch")
    return pd.read_csv(manifest)


def verify_dataset(root: Path) -> None:
    """Check all immutable image and mask references before a measured run."""
    frame = load_manifest(root)
    for field in ("image", "base", "flood_mask", "proposal_mask", "relevance_mask"):
        entries = frame[[field, f"{field}_sha256"]].drop_duplicates()
        for filename, expected in entries.itertuples(index=False, name=None):
            if sha256(root / filename) != expected:
                raise ValueError(f"Dataset file checksum mismatch: {filename}")


def read_image(path: Path) -> Image.Image:
    with Image.open(path) as image:
        return image.convert("RGB")


def read_mask(path: Path) -> np.ndarray:
    with Image.open(path) as image:
        return np.asarray(image.convert("L")) > 0


def image_tensor(image: Image.Image, augment: bool = False) -> torch.Tensor:
    """Preserve every pixel; all transforms preserve geometric overlap."""
    tensor = torch.from_numpy(np.array(image, dtype=np.float32) / 255).permute(2, 0, 1)
    if augment:
        tensor = torch.rot90(tensor, random.randrange(4), dims=(1, 2))
        if random.random() < 0.5:
            tensor = tensor.flip(1)
        if random.random() < 0.5:
            tensor = tensor.flip(2)
    return (tensor - MEAN) / STD


class MapDataset(Dataset):
    def __init__(self, root: Path, split: str, augment: bool = False):
        self.root = root
        frame = load_manifest(root)
        self.frame = frame[frame.split == split].reset_index(drop=True)
        self.augment = augment

    def __len__(self) -> int:
        return len(self.frame)

    def __getitem__(self, index: int):
        row = self.frame.iloc[index]
        # Only the rendered RGB image is passed to the network.
        return image_tensor(read_image(self.root / row.image), self.augment), int(row.label), row.image_id


def loader(root: Path, split: str, batch: int, seed: int, augment: bool = False) -> DataLoader:
    dataset = MapDataset(root, split, augment)
    return DataLoader(dataset, batch_size=batch, shuffle=augment, num_workers=0,
                      generator=torch.Generator().manual_seed(seed))

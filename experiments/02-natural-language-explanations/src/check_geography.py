"""Compute a geometric upper bound for sample G. No rendering, inference or case selection."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from .archive import FIRST, ROOT, verify_archive

DATASET = FIRST / "results/evidence/dataset"


def eligible_blocks(provenance: dict, rows, pilots: list[dict]) -> list[str]:
    assigned = set().union(*provenance["block_assignment"].values())
    occupied = {r["spatial_block_id"] for r in rows}
    seen = set().union(*(p["base_maps_per_block"] for p in pilots))
    return sorted(assigned - occupied - seen)


def starts(index: int, step: int, width: int, guard: int, offset: int) -> range:
    """Global grid anchored at offset. The entire tile must clear both edges."""
    lower = index * width + guard
    first = lower + (offset - lower) % step
    return range(first, (index + 1) * width - guard - step + 1, step)


def read_layer(path: Path, expected: str, layer: str):
    import pyogrio

    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
            raise ValueError(f"{path.name} differs from the original source archive")
    frame = pyogrio.read_dataframe(f"/vsizip/{path.resolve().as_posix()}/{layer}.shp")
    if frame.crs is None:
        raise ValueError("Missing coordinate reference system")
    return frame.to_crs("EPSG:25832")


def count_tiles(block, polygons, coverage, cfg):
    import shapely as shp

    bx, by = map(int, block.split("_"))
    width, step, guard = cfg["block_size_m"], cfg["map_extent_m"], cfg["guard_m"]
    margin = cfg["coverage_margin_m"]
    window = shp.box(bx * width, by * width, (bx + 1) * width, (by + 1) * width)
    indices = polygons.sindex.query(window, predicate="intersects")
    local = shp.union_all(shp.intersection(polygons.geometry.iloc[indices].values, window))
    shp.prepare(local)
    counts = []
    for offset in (0, step // 2):
        n = 0
        for x in starts(bx, step, width, guard, offset):
            for y in starts(by, step, width, guard, offset):
                tile = shp.box(x, y, x + step, y + step)
                if not local.intersects(tile):
                    continue
                border = shp.box(x - margin, y - margin, x + step + margin, y + step + margin)
                if not coverage.covers(border):
                    continue
                fraction = local.intersection(tile).area / tile.area
                n += int(0.08 < fraction < 0.92)
        counts.append(n)
    return counts


def screen(raw: Path):
    import shapely as shp

    p = json.loads((DATASET / "provenance.json").read_bytes())
    pilots = json.loads((ROOT / "data/pilot_blocks.json").read_bytes())
    params, rows, _ = verify_archive()
    blocks = eligible_blocks(p, rows, pilots)
    rule = params["plan_teil_2"]["stichprobe"]["G"]
    cfg = p["config"]
    polygons = read_layer(
        raw / "HQ100.zip", next(iter(p["source_files"].values())), cfg["sources"]["flood_layer"]
    )
    for column, value in cfg["sources"]["flood_filters"].items():
        polygons = polygons.loc[polygons[column] == value]
    polygons = polygons.dropna(subset=["geometry"]).copy()
    bad = ~polygons.is_valid
    polygons.loc[bad, "geometry"] = polygons.loc[bad, "geometry"].buffer(0)
    polygons = polygons.loc[~polygons.is_empty]
    if len(polygons) != p["polygon_count"] or not polygons.is_valid.all():
        raise ValueError("HQ100 geometry selection failed")
    boundary = read_layer(raw / "DVG1.zip", p["coverage_sha256"], p["coverage_layer"])
    if len(boundary) != 1 or not boundary.geometry.iloc[0].is_valid:
        raise ValueError("Unexpected NRW coverage geometry")
    coverage = boundary.geometry.iloc[0]
    shp.prepare(coverage)
    counts = {b: count_tiles(b, polygons, coverage, cfg["dataset"]) for b in blocks}
    # Allow overlaps between grids. This can only inflate the number of usable tiles.
    cap = sum(min(rule["max_karten_je_block"], sum(pair)) for pair in counts.values())
    possible = sum(bool(sum(pair)) for pair in counts.values())
    return {
        "remaining_blocks": len(blocks),
        "blocks_with_candidates": possible,
        "upper_bound_maps": cap,
        "G_ruled_out": cap < rule["grundkarten"] or possible < rule["neue_bloecke_min"],
        "counts_by_block_original_shifted": counts,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=FIRST / "data/raw")
    try:
        print(json.dumps(screen(parser.parse_args().raw), indent=2))
    except (OSError, ValueError, ImportError) as error:
        parser.error(str(error))

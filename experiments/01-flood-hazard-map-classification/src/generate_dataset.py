"""Create controlled raster maps and independent geometry-based labels."""
from __future__ import annotations

import argparse
import json
import math
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageFilter
from rasterio.features import rasterize
from rasterio.transform import from_bounds
from shapely import affinity, prepare, union_all, intersection
from shapely.geometry import Polygon, box

from .common import ROOT, LABELS, load_config, sha256, write_json
from .sources import prepare_sources, fetch_basemap, prepare_coverage


def overlap_ratio(proposal, flood) -> float:
    return float(proposal.intersection(flood).area / proposal.area)


def classify(proposal, flood, margin: float, partial_min: float,
             boundary=None) -> tuple[int, float] | None:
    """Use exact topology first; calculate intersection area only for partial cases."""
    if flood.covers(proposal):
        edge = flood.boundary if boundary is None else boundary
        return (2, 1.0) if proposal.distance(edge) >= margin else None
    if flood.disjoint(proposal):
        return (0, 0.0) if proposal.distance(flood) >= margin else None
    ratio = overlap_ratio(proposal, flood)
    if partial_min <= ratio <= 1 - partial_min:
        return 1, ratio
    return None


def local_inundation(polygons, bbox: tuple, halo_m: float):
    """Clip to an expanded window BEFORE union, preserving all relevant geometry.

    Proposals are wholly inside the original tile; the halo exceeds the
    classification clearance margin. Thus clipping cannot change proposal
    intersection area or the distance test against the inundation boundary.
    It avoids repeatedly processing huge, remote sections of river polygons.
    """
    x0, y0, x1, y1 = bbox
    window = box(x0-halo_m, y0-halo_m, x1+halo_m, y1+halo_m)
    indices = polygons.sindex.query(window, predicate="intersects")
    if len(indices) == 0:
        return Polygon()
    clipped = intersection(polygons.geometry.iloc[indices].values, window)
    flood = union_all(clipped)
    return flood


def raster_mask(geometry, bbox: tuple, size: int) -> np.ndarray:
    return rasterize([(geometry, 1)], out_shape=(size, size),
                     transform=from_bounds(*bbox, size, size),
                     fill=0, dtype="uint8").astype(bool)


def render_map(base: Image.Image, flood: np.ndarray, proposal: np.ndarray,
               alpha: float = 0.48) -> Image.Image:
    """All classes use identical cartographic styling; no label encoded in render."""
    pixels = np.asarray(base.convert("RGB"), dtype=np.float32).copy()
    pixels[flood] = (1 - alpha) * pixels[flood] + alpha * np.array([43, 149, 215])
    # Thin red outline. Keep the interior visible to preserve overlap information.
    mask = Image.fromarray(proposal.astype(np.uint8) * 255)
    eroded = np.asarray(mask.filter(ImageFilter.MinFilter(5))) > 0
    outline = proposal & ~eroded
    pixels[outline] = [190, 33, 45]
    return Image.fromarray(np.clip(pixels, 0, 255).astype(np.uint8))


def block_id(x: float, y: float, block: int) -> str:
    return f"{math.floor(x / block)}_{math.floor(y / block)}"


def within_coverage(bbox: tuple, coverage, margin_m: float) -> bool:
    """Require the complete image footprint plus a conservative coverage margin."""
    x0, y0, x1, y1 = bbox
    return bool(coverage.covers(box(x0-margin_m, y0-margin_m,
                                    x1+margin_m, y1+margin_m)))


def tile_candidates(polygons, cfg: dict) -> dict[str, list[tuple]]:
    """Enumerate non-overlapping grid cells from polygon bounding boxes.

    An internal guard band ensures tiles in different spatial blocks cannot touch.
    """
    extent, block, guard = (cfg[k] for k in ("map_extent_m", "block_size_m", "guard_m"))
    cells = set()
    for x0, y0, x1, y1 in polygons.bounds.itertuples(index=False, name=None):
        for ix in range(math.floor(x0 / extent), math.floor(x1 / extent) + 1):
            for iy in range(math.floor(y0 / extent), math.floor(y1 / extent) + 1):
                cells.add((ix, iy))
    grouped = {}
    for ix, iy in sorted(cells):
        x, y = ix * extent, iy * extent
        if not (guard <= x % block <= block - guard - extent and
                guard <= y % block <= block - guard - extent):
            continue
        grouped.setdefault(block_id(x, y, block), []).append((x, y, x + extent, y + extent))
    return grouped


def assign_blocks(blocks: list[str], cfg: dict, rng) -> dict[str, list[str]]:
    """Assign whole geographic blocks before rendering or training."""
    blocks = list(rng.permutation(sorted(blocks)))
    if len(blocks) < 3:
        raise ValueError("At least three spatial blocks are required")
    train = min(len(blocks) - 2, max(1, round(len(blocks) * cfg["train_ratio"])))
    val = min(len(blocks) - train - 1, max(1, round(len(blocks) * cfg["validation_ratio"])))
    return {"train": blocks[:train], "val": blocks[train:train + val], "test": blocks[train + val:]}


def matched_triplet(flood, bbox: tuple, size: int, cfg: dict, rng) -> list | None:
    """Match shape and angle across labels; sample positions independently."""
    x0, y0, x1, y1 = bbox
    w, h = rng.uniform(cfg["proposal_min_m"], cfg["proposal_max_m"], 2)
    angle = float(rng.uniform(0, 180))
    shape = affinity.rotate(box(-w / 2, -h / 2, w / 2, h / 2), angle, origin=(0, 0))
    pad = max(w, h) + 64
    found = {}
    margin = max(cfg["boundary_margin_m"], 2 * (x1 - x0) / size)
    prepare(flood)
    boundary = flood.boundary
    for _ in range(500):
        x, y = rng.uniform([x0 + pad, y0 + pad], [x1 - pad, y1 - pad])
        proposal = affinity.translate(shape, x, y)
        result = classify(proposal, flood, margin, cfg["partial_min"], boundary)
        if result is None or result[0] in found:
            continue
        label, ratio = result
        found[label] = (proposal, label, ratio, w, h, angle)
        if len(found) == 3:
            return [found[i] for i in range(3)]
    return None


def challenge_cases(flood, bbox: tuple, cfg: dict, rng, count: int) -> list:
    """Hold out geometrically partial, near-threshold examples, including raster ambiguities."""
    x0, y0, x1, y1 = bbox
    result = []
    prepare(flood)
    for _ in range(1200):
        w, h = rng.uniform(cfg["proposal_min_m"], cfg["proposal_max_m"], 2)
        angle = float(rng.uniform(0, 180))
        pad = max(w, h) + 64
        x, y = rng.uniform([x0 + pad, y0 + pad], [x1 - pad, y1 - pad])
        proposal = affinity.rotate(box(x-w/2, y-h/2, x+w/2, y+h/2), angle)
        if flood.disjoint(proposal) or flood.covers(proposal):
            continue
        ratio = overlap_ratio(proposal, flood)
        if 1e-8 < ratio < cfg["partial_min"] or 1-cfg["partial_min"] < ratio < 1-1e-8:
            result.append((proposal, 1, ratio, w, h, angle))
            if len(result) == count:
                break
    return result


def synthetic_tile(index: int, extent: int, size: int):
    """Procedural software fixture, never official data or empirical evidence."""
    x0, y0 = index * 30000 + 2000, 2000
    bbox = (x0, y0, x0 + extent, y0 + extent)
    points = [(x0 + extent * (0.46 + 0.06 * math.sin(i / 2 + index)), y0 + i * extent / 12)
              for i in range(13)]
    flood = Polygon(points + [(x0 + extent, y0 + extent), (x0 + extent, y0)])
    base = Image.new("RGB", (size, size), (225, 228, 213))
    draw = ImageDraw.Draw(base)
    rng = np.random.default_rng(index)
    for _ in range(24):
        x, y = rng.integers(0, size - 12, size=2)
        draw.rectangle((int(x), int(y), int(x+8), int(y+5)), fill=(160, 155, 145))
    draw.line((0, size // 4, size, size * 3 // 4), fill="white", width=4)
    return bbox, flood, base


def save_mask(path: Path, mask: np.ndarray) -> None:
    Image.fromarray(mask.astype(np.uint8) * 255).save(path)


def save_tile(out: Path, base_id: str, bbox: tuple, flood, base: Image.Image,
              triplets: list, challenge: list, split: str, block: str, cfg: dict, seed: int) -> list[dict]:
    size = base.width
    flood_mask = raster_mask(flood, bbox, size)
    base_path, flood_path = f"base/{base_id}.png", f"flood/{base_id}.png"
    base.save(out / base_path)
    save_mask(out / flood_path, flood_mask)
    records = []
    for group, variants in enumerate(triplets + ([challenge] if challenge else [])):
        is_challenge = group >= len(triplets)
        for j, (proposal, label, ratio, w, h, angle) in enumerate(variants):
            # IDs are deliberately label-independent; no class folders or class suffix.
            sample_id = f"{base_id}_{group:02}_{j:02}"
            pm = raster_mask(proposal, bbox, size)
            rm = raster_mask(proposal.buffer(cfg["relevance_buffer_m"]), bbox, size)
            pixel_ratio = float((pm & flood_mask).sum() / max(1, pm.sum()))
            if not is_challenge and (not pm.any() or
                (label == 0 and pixel_ratio != 0) or
                (label == 2 and pixel_ratio != 1) or
                (label == 1 and not 0 < pixel_ratio < 1)):
                raise ValueError("Rasterization disagrees with main label; inspect pilot")
            image_path = f"images/{sample_id}.png"
            proposal_path, relevance_path = f"proposal/{sample_id}.png", f"relevance/{sample_id}.png"
            render_map(base, flood_mask, pm, cfg["flood_alpha"]).save(out / image_path)
            save_mask(out / proposal_path, pm)
            save_mask(out / relevance_path, rm)
            records.append({
                "image_id": sample_id, "base_map_id": base_id, "pair_id": f"{base_id}_{group:02}",
                "spatial_block_id": block, "split": "challenge" if is_challenge else split,
                "label": label, "overlap_ratio": ratio, "raster_overlap": pixel_ratio,
                "xmin": bbox[0], "ymin": bbox[1], "xmax": bbox[2], "ymax": bbox[3],
                "proposal_wkt": proposal.wkt, "width_m": w, "height_m": h, "angle_deg": angle,
                "proposal_x": proposal.centroid.x, "proposal_y": proposal.centroid.y,
                "flood_fraction": float(flood_mask.mean()), "seed": seed,
                "image": image_path, "base": base_path, "flood_mask": flood_path,
                "proposal_mask": proposal_path, "relevance_mask": relevance_path,
                "image_sha256": sha256(out / image_path), "base_sha256": sha256(out / base_path),
                "flood_mask_sha256": sha256(out / flood_path),
                "proposal_mask_sha256": sha256(out / proposal_path),
                "relevance_mask_sha256": sha256(out / relevance_path),
            })
    return records


def audit_manifest(frame: pd.DataFrame) -> dict:
    main = frame[frame.split != "challenge"]
    if main.empty:
        raise ValueError("No main samples")
    if main.groupby("base_map_id").split.nunique().max() != 1:
        raise ValueError("Base map leakage")
    if main.groupby("spatial_block_id").split.nunique().max() != 1:
        raise ValueError("Spatial block leakage")
    if set(main.label) != {0, 1, 2} or not (
            main.groupby(["base_map_id", "label"]).size().unstack(fill_value=0) == 2).all().all():
        raise ValueError("Expected two variants of every class per base map")
    if set(main.split) != {"train", "val", "test"}:
        raise ValueError("Missing split")
    tiles = main.drop_duplicates("base_map_id")
    # Compare bounding boxes across splits, independent of block IDs.
    for left in tiles.itertuples():
        other = tiles[tiles.split != left.split]
        overlaps = ((other.xmin < left.xmax) & (other.xmax > left.xmin) &
                    (other.ymin < left.ymax) & (other.ymax > left.ymin))
        if overlaps.any():
            raise ValueError("Cross-split map overlap")
    counts = main.groupby(["split", "label"]).size()
    main = main.assign(relative_x=(main.proposal_x-main.xmin)/(main.xmax-main.xmin),
                       relative_y=(main.proposal_y-main.ymin)/(main.ymax-main.ymin))
    return {"main_samples": int(len(main)), "challenge_samples": int((frame.split == "challenge").sum()),
            "base_maps": int(main.base_map_id.nunique()),
            "blocks_by_split": main.groupby("split").spatial_block_id.nunique().to_dict(),
            "counts": {f"{split}/{LABELS[label]}": int(n) for (split, label), n in counts.items()},
            "means_by_class": main.groupby("label")[["width_m", "height_m", "angle_deg",
                                                     "flood_fraction", "raster_overlap",
                                                     "relative_x", "relative_y"]].mean().to_dict(),
            "checks": ["base maps disjoint across splits", "blocks disjoint across splits",
                       "no cross-split tile overlap", "balanced per tile"]}


def contact_sheet(frame: pd.DataFrame, out: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    ids = frame[frame.split != "challenge"].base_map_id.unique()
    # Provide all 30 pilot base maps for review, not only the first six.
    # Large training datasets need only a small contact sheet.
    pages = [ids[i:i+6] for i in range(0, len(ids), 6)] if len(ids) <= 30 else [ids[:6]]
    for page, page_ids in enumerate(pages):
        fig, axes = plt.subplots(len(page_ids), 3, figsize=(9, 3 * len(page_ids)), squeeze=False)
        for i, base_id in enumerate(page_ids):
            group = frame[frame.base_map_id == base_id].drop_duplicates("label")
            for j, label in enumerate(range(3)):
                row = group[group.label == label].iloc[0]
                axes[i, j].imshow(Image.open(out / row.image))
                axes[i, j].set_title(f"{base_id} | {LABELS[label]} | r={row.overlap_ratio:.2f}")
                axes[i, j].axis("off")
        fig.tight_layout()
        filename = "contact_sheet.png" if page == 0 else f"contact_sheet_{page+1:02}.png"
        fig.savefig(out / filename, dpi=130)
        plt.close(fig)


def generate(args) -> None:
    config = load_config(args.config)
    cfg = {**config["dataset"], **config["explainability"]}
    rng = np.random.default_rng(cfg["seed"])
    out = args.out
    cache = args.cache
    if args.inspect:
        print(json.dumps(prepare_sources(config["sources"], cache, args.flood,
                                         args.flood_layer, args.wms_layer, inspect=True), indent=2))
        return
    if not args.synthetic and not args.confirm_source:
        raise SystemExit("Inspect metadata and confirm exact source semantics with --confirm-source.")
    if not args.synthetic and not args.pilot and not args.approve_pilot:
        raise SystemExit("Review pilot contact sheet and audit before --approve-pilot.")
    if cfg["samples_per_map"] != 6:
        raise ValueError("This protocol requires two matched triplets (six samples) per map.")
    if out.exists():
        raise FileExistsError(f"Refusing to overwrite {out}")
    size = 128 if args.synthetic else cfg["image_size"]
    count = 9 if args.synthetic else cfg["pilot_maps"] if args.pilot else cfg["base_maps"]
    ntrain = int(count * cfg["train_ratio"])
    nval = max(1, int(count * cfg["validation_ratio"]))
    quotas = {"train": ntrain, "val": nval, "test": count - ntrain - nval}
    if args.synthetic:
        provenance = {"source_mode": "synthetic software fixture"}
        grouped = {str(i): [i] for i in range(count)}
        # Explicit quotas for small smoke fixture.
        assignments = {"train": list(grouped)[:ntrain], "val": list(grouped)[ntrain:ntrain+nval],
                       "test": list(grouped)[ntrain+nval:]}
    else:
        source_start = time.perf_counter()
        print("Preparing verified source geometries...", flush=True)
        polygons, client, wms_layer, provenance = prepare_sources(
            config["sources"], cache, args.flood, args.flood_layer, args.wms_layer)
        print(f"Source preparation: {time.perf_counter()-source_start:.1f}s; {len(polygons)} polygons", flush=True)
        grouped = tile_candidates(polygons, cfg)
        print(f"Candidate tiles: {sum(map(len, grouped.values()))} in {len(grouped)} blocks", flush=True)
        # Freeze the final block assignment independently of the pilot sampling.
        final_assignments = assign_blocks(list(grouped), cfg, np.random.default_rng(cfg["seed"]))
        if args.pilot:
            # Pilot internal splits contain only future training blocks. No held-out
            # geographic tile is shown during cartographic tuning and pilot review.
            assignments = assign_blocks(final_assignments["train"], cfg, np.random.default_rng(cfg["seed"] + 1))
        else:
            pilot = json.loads((args.pilot_dir / "provenance.json").read_text(encoding="utf-8"))
            if not (pilot["pilot"] and pilot["source_mode"] == "official" and pilot["source_confirmed_by_operator"]):
                raise ValueError("An inspected official pilot is required.")
            if pilot["config"] != config:
                raise ValueError("Pilot configuration differs from the frozen protocol; rerun pilot.")
            for key in ("metadata_sha256", "wms_layer", "capabilities_sha256", "flood_filters"):
                if pilot[key] != provenance[key]:
                    raise ValueError(f"Pilot and final sources differ: {key}")
            if sorted(pilot["source_files"].values()) != sorted(provenance["source_files"].values()):
                raise ValueError("Pilot and final source file hashes differ")
            if {k: v for k, v in pilot["selected_vector_layer"].items() if k != "path"} != {
                    k: v for k, v in provenance["selected_vector_layer"].items() if k != "path"}:
                raise ValueError("Pilot and final vector layer schema differ")
            if not set(sum(pilot["block_assignment"].values(), [])).issubset(final_assignments["train"]):
                raise ValueError("Pilot contains blocks outside final training assignment.")
            if sha256(args.pilot_dir / "manifest.csv") != pilot["manifest_sha256"]:
                raise ValueError("Pilot manifest checksum mismatch")
            assignments = final_assignments
        provenance["final_block_assignment"] = final_assignments
    if not args.synthetic:
        coverage, coverage_provenance = prepare_coverage(config["sources"], cache, client)
        provenance.update(coverage_provenance)
        print(f"Coverage verified: {coverage_provenance}", flush=True)
        if not args.pilot:
            for key in ("coverage_sha256", "coverage_layer"):
                if pilot[key] != provenance[key]:
                    raise ValueError(f"Pilot and final coverage source differ: {key}")
    for folder in ("base", "images", "flood", "proposal", "relevance"):
        (out / folder).mkdir(parents=True, exist_ok=True)
    records, accepted, attempted, excluded_coverage = [], Counter(), Counter(), Counter()
    for split, blocks in assignments.items():
        # Interleave blocks to avoid concentrating all samples in one location.
        queues = {b: list(grouped[b]) for b in blocks}
        for queue in queues.values():
            rng.shuffle(queue)
        while accepted[split] < quotas[split] and any(queues.values()):
            for block in blocks:
                if accepted[split] >= quotas[split] or not queues[block]:
                    continue
                candidate = queues[block].pop()
                started = time.perf_counter()
                attempted[split] += 1
                if attempted[split] % 50 == 0:
                    print(f"{split}: examined {attempted[split]} candidates; accepted {accepted[split]}", flush=True)
                if args.synthetic:
                    bbox, flood, base = synthetic_tile(candidate, cfg["map_extent_m"], size)
                else:
                    bbox = tuple(candidate)
                    if not within_coverage(bbox, coverage, cfg["coverage_margin_m"]):
                        excluded_coverage[split] += 1
                        continue
                    window = box(*bbox)
                    # A halo larger than the maximum clearance preserves
                    # the original label semantics within the tile.
                    halo = max(cfg["boundary_margin_m"], 2 * cfg["map_extent_m"] / size) + 1
                    flood = local_inundation(polygons, bbox, halo)
                    if flood.is_empty:
                        continue
                    fraction = flood.intersection(window).area / window.area
                    if not 0.08 < fraction < 0.92:
                        continue
                triplets = [matched_triplet(flood, bbox, size, cfg, rng) for _ in range(2)]
                if any(triplet is None for triplet in triplets):
                    continue
                # Reject pixel-ambiguous candidates rather than abort the entire run.
                fm = raster_mask(flood, bbox, size)
                valid = True
                for triplet in triplets:
                    for proposal, label, *_ in triplet:
                        pm = raster_mask(proposal, bbox, size)
                        ratio = float((pm & fm).sum() / max(1, pm.sum()))
                        valid &= bool(pm.any() and ((label == 0 and ratio == 0) or
                                      (label == 1 and 0 < ratio < 1) or (label == 2 and ratio == 1)))
                if not valid:
                    continue
                # Randomize order within each triplet so the filename cannot reveal class.
                for triplet in triplets:
                    rng.shuffle(triplet)
                geometry_seconds = time.perf_counter() - started
                wms_started = time.perf_counter()
                if not args.synthetic:
                    base = fetch_basemap(client, config["sources"]["wms_url"], wms_layer,
                                         bbox, size, cfg["crs"], cache / "tiles")
                wms_seconds = time.perf_counter() - wms_started
                challenge = challenge_cases(flood, bbox, cfg, rng, cfg["challenge_per_map"]) if split == "test" else []
                base_id = f"map_{sum(accepted.values()):05}"
                records.extend(save_tile(out, base_id, bbox, flood, base, triplets, challenge,
                                         split, block, cfg, cfg["seed"]))
                accepted[split] += 1
                # Preserve a reviewable partial manifest even if a run is interrupted.
                partial = out / "manifest.partial.csv"
                temporary = out / "manifest.partial.tmp"
                pd.DataFrame(records).to_csv(temporary, index=False)
                temporary.replace(partial)
                print(f"{split}: {accepted[split]}/{quotas[split]} "
                      f"(attempts={attempted[split]}, geometry={geometry_seconds:.2f}s, "
                      f"WMS={wms_seconds:.2f}s, total={time.perf_counter()-started:.2f}s)", flush=True)
        if accepted[split] != quotas[split]:
            raise RuntimeError(f"Insufficient eligible tiles for {split}: {accepted[split]}/{quotas[split]}. "
                               "Inspect source and revise sampling before freezing protocol.")
    frame = pd.DataFrame(records)
    audit = audit_manifest(frame)
    audit["attempted_tiles_by_split"] = dict(attempted)
    audit["excluded_coverage_by_split"] = {split: excluded_coverage[split] for split in quotas}
    if not args.synthetic:
        audit["coverage_margin_m"] = cfg["coverage_margin_m"]
        audit["all_tiles_within_coverage"] = all(
            within_coverage((row.xmin, row.ymin, row.xmax, row.ymax),
                            coverage, cfg["coverage_margin_m"])
            for row in frame.drop_duplicates("base_map_id").itertuples())
        if not audit["all_tiles_within_coverage"]:
            raise ValueError("Tile coverage audit failed")
    frame.to_csv(out / "manifest.csv", index=False)
    (out / "manifest.partial.csv").unlink(missing_ok=True)
    write_json(out / "audit.json", audit)
    write_json(out / "provenance.json", {**provenance, "generated_utc": datetime.now(timezone.utc).isoformat(),
               "config": config, "image_size": size, "pilot": args.pilot,
               "pilot_approved_by_operator": args.approve_pilot, "source_confirmed_by_operator": args.confirm_source,
               "manifest_sha256": sha256(out / "manifest.csv"), "block_assignment": assignments})
    contact_sheet(frame, out)
    print(json.dumps(audit, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "config/experiment.yaml")
    parser.add_argument("--out", type=Path, default=ROOT / "data/generated")
    parser.add_argument("--cache", type=Path, default=ROOT / "data/raw")
    parser.add_argument("--flood", type=Path)
    parser.add_argument("--flood-layer")
    parser.add_argument("--wms-layer")
    parser.add_argument("--inspect", action="store_true")
    parser.add_argument("--confirm-source", action="store_true")
    parser.add_argument("--pilot", action="store_true")
    parser.add_argument("--approve-pilot", action="store_true")
    parser.add_argument("--pilot-dir", type=Path, default=ROOT / "data/pilot")
    parser.add_argument("--synthetic", action="store_true")
    args = parser.parse_args()
    generate(args)


if __name__ == "__main__":
    main()

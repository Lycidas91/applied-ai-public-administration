from pathlib import Path
from types import SimpleNamespace

import geopandas as gpd
import numpy as np
import pandas as pd
import pytest
from PIL import Image
from shapely.geometry import box

from src.common import ROOT, load_config
from src.generate_dataset import (classify, raster_mask, render_map, tile_candidates,
                                  assign_blocks, audit_manifest, generate, local_inundation,
                                  within_coverage)
from src.sources import select_color_layer, filter_inundation


def test_tile_coverage_rejects_border_and_holes():
    from shapely.geometry import Polygon
    coverage = Polygon([(0, 0), (1000, 0), (1000, 1000), (0, 1000)],
                       holes=[[(400, 400), (500, 400), (500, 500), (400, 500)]])
    assert within_coverage((100, 100, 200, 200), coverage, 25)
    assert not within_coverage((-5, 100, 200, 200), coverage, 0)
    assert not within_coverage((10, 100, 200, 200), coverage, 25)
    assert not within_coverage((350, 350, 550, 550), coverage, 25)
    assert not within_coverage((300, 410, 390, 450), coverage, 25)


def test_geometric_labels_and_ambiguous_boundary():
    flood = box(0, 0, 100, 100)
    assert classify(box(-30, 20, -10, 40), flood, 4, .05) == (0, 0)
    assert classify(box(10, 10, 40, 40), flood, 4, .05) == (2, 1)
    assert classify(box(-10, 10, 10, 30), flood, 4, .05) == (1, .5)
    assert classify(box(-20, 10, 0, 30), flood, 4, .05) is None
    assert classify(box(1, 10, 21, 30), flood, 4, .05) is None


def test_local_clip_preserves_reference_geometry():
    # Long flood polygon, including a hole, far outside the map.
    from shapely.geometry import Polygon
    from shapely import union_all
    source = Polygon([(-10000, -10000), (70, -10000), (70, 10000), (-10000, 10000)],
                     holes=[[(20, 20), (35, 20), (35, 35), (20, 35)]])
    frame = gpd.GeoDataFrame(geometry=[source, box(60, 70, 5000, 80)], crs="EPSG:25832")
    full = union_all(frame.geometry.values)
    tile = (0, 0, 100, 100)
    local = local_inundation(frame, tile, 5)
    assert np.array_equal(raster_mask(full, tile, 100), raster_mask(local, tile, 100))
    for proposal in [box(1, 1, 15, 15), box(75, 40, 90, 50),
                     box(60, 40, 80, 60), box(20, 20, 35, 35),
                     box(71, 40, 75, 45), box(0, 0, 10, 10)]:
        expected = classify(proposal, full, 4, .05)
        observed = classify(proposal, local, 4, .05)
        assert observed == expected


def test_raster_alignment():
    bbox = (0, 0, 100, 100)
    flood = raster_mask(box(50, 0, 100, 100), bbox, 100)
    proposal = raster_mask(box(40, 40, 60, 60), bbox, 100)
    assert flood.sum() == 5000
    assert proposal.sum() == 400
    assert (flood & proposal).sum() == 200
    image = np.array(render_map(Image.new("RGB", (100, 100), "white"), flood, proposal))
    assert tuple(image[40, 40]) == (190, 33, 45)
    assert not np.array_equal(image[50, 45], image[50, 55])


def test_geographic_blocks_have_guard_band():
    cfg = load_config()["dataset"]
    frame = gpd.GeoDataFrame(geometry=[box(0, 0, 60000, 60000)], crs="EPSG:25832")
    groups = tile_candidates(frame, cfg)
    split = assign_blocks(list(groups), cfg, np.random.default_rng(42))
    assert len(set(sum(split.values(), []))) == sum(map(len, split.values()))
    for tiles in groups.values():
        for x, y, x1, y1 in tiles:
            assert x % cfg["block_size_m"] >= cfg["guard_m"]
            assert x1 - x == cfg["map_extent_m"]
            assert y1 - y == cfg["map_extent_m"]


def test_wms_layer_selection():
    layers = [{"name": "abk_color", "title": "ABK Farbe"},
              {"name": "abk_bw", "title": "ABK Schwarz-Weiß"}]
    assert select_color_layer(layers, None) == "abk_color"
    assert select_color_layer(layers, "abk_bw") == "abk_bw"
    with pytest.raises(ValueError):
        select_color_layer(layers, "absent")
    with pytest.raises(ValueError):
        select_color_layer(layers + [{"name": "other", "title": "ABK Farbe"}], None)


def test_flood_filter_excludes_protected_yellow():
    cfg = load_config()["sources"]
    frame = gpd.GeoDataFrame({"ueberflutu": ["ueberflutet (blau)", "geschuetzt (gelb)"],
                             "szenario": ["mittlere Wahrscheinlichkeit"] * 2},
                            geometry=[box(0, 0, 10, 10), box(10, 0, 20, 10)], crs="EPSG:25832")
    selected, counts = filter_inundation(frame, cfg)
    assert len(selected) == 1
    assert selected.iloc[0].ueberflutu == "ueberflutet (blau)"
    assert counts["ueberflutu"]["geschuetzt (gelb)"] == 1
    with pytest.raises(ValueError):
        filter_inundation(frame.drop(columns="szenario"), cfg)


@pytest.fixture(scope="module")
def smoke_data(tmp_path_factory):
    out = tmp_path_factory.mktemp("maps") / "dataset"
    args = SimpleNamespace(config=ROOT / "config/experiment.yaml", out=out, cache=out / "cache",
                           flood=None, flood_layer=None, wms_layer=None, inspect=False,
                           synthetic=True, confirm_source=False, pilot=False, approve_pilot=False)
    generate(args)
    return out


def test_smoke_manifest_and_data_isolation(smoke_data):
    from src.dataset import load_manifest, MapDataset
    frame = load_manifest(smoke_data)
    audit = audit_manifest(frame)
    assert audit["main_samples"] == 54
    assert audit["base_maps"] == 9
    x, y, key = MapDataset(smoke_data, "train")[0]
    assert tuple(x.shape) == (3, 128, 128)
    assert 0 <= y <= 2
    assert isinstance(key, str)
    assert set(frame[frame.split == "challenge"].base_map_id).issubset(
        set(frame[frame.split == "test"].base_map_id))


def test_audit_rejects_split_leakage(smoke_data):
    frame = pd.read_csv(smoke_data / "manifest.csv")
    idx = frame[frame.split == "train"].index[0]
    frame.loc[idx, "split"] = "test"
    with pytest.raises(ValueError, match="leakage"):
        audit_manifest(frame)

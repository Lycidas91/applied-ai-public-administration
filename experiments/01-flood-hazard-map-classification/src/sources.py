"""Retrieve and inspect official inputs; never guess the thematic layer."""
from __future__ import annotations

import hashlib
import io
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import geopandas as gpd
import numpy as np
import requests
from PIL import Image
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from .common import sha256


def session() -> requests.Session:
    client = requests.Session()
    client.headers["User-Agent"] = "AppliedAI-PublicAdministration/0.1 (research; sequential WMS requests)"
    retry = Retry(total=3, backoff_factor=1, status_forcelist=(429, 500, 502, 503, 504))
    client.mount("https://", HTTPAdapter(max_retries=retry))
    return client


def download(client: requests.Session, url: str, dest: Path) -> Path:
    """Cache source bytes; partial downloads never become valid input."""
    if not dest.exists():
        dest.parent.mkdir(parents=True, exist_ok=True)
        temporary = dest.with_suffix(dest.suffix + ".part")
        with client.get(url, stream=True, timeout=(15, 180)) as response:
            response.raise_for_status()
            with temporary.open("wb") as file:
                for chunk in response.iter_content(chunk_size=1024 * 1024):
                    file.write(chunk)
        if dest.suffix == ".zip" and not zipfile.is_zipfile(temporary):
            raise ValueError(f"Expected ZIP archive: {url}")
        temporary.replace(dest)
    return dest


def extract_shapes(archive: Path, folder: Path) -> list[Path]:
    """Extract official ZIP safely and list the available shapefiles."""
    folder.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive) as source:
        for member in source.infolist():
            target = (folder / member.filename).resolve()
            if not target.is_relative_to(folder.resolve()):
                raise ValueError("Unsafe ZIP path")
        source.extractall(folder)
    return sorted(folder.rglob("*.shp"))


def capabilities(client: requests.Session, url: str, cache: Path) -> list[dict]:
    """Use WMS 1.1.1 so projected BBOX uses x/y order."""
    if not cache.exists():
        response = client.get(url, params={"SERVICE": "WMS", "REQUEST": "GetCapabilities",
                                          "VERSION": "1.1.1"}, timeout=(15, 90))
        response.raise_for_status()
        ET.fromstring(response.content)
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_bytes(response.content)
    root = ET.fromstring(cache.read_bytes())
    # Remove namespaces for WMS implementations using qualified elements.
    for node in root.iter():
        node.tag = node.tag.split("}")[-1]
    layers = []
    for layer in root.iter("Layer"):
        name = layer.findtext("Name")
        if name:
            layers.append({"name": name, "title": layer.findtext("Title", ""),
                           "abstract": layer.findtext("Abstract", "")})
    if not layers:
        raise ValueError("No named WMS layers in capabilities")
    return layers


def select_color_layer(layers: list[dict], requested: str | None) -> str:
    names = {layer["name"] for layer in layers}
    if requested:
        if requested not in names:
            raise ValueError(f"WMS layer not listed: {requested}")
        return requested
    candidates = [layer["name"] for layer in layers
                  if "farbe" in layer["title"].lower() and "abk" in
                  (layer["name"] + layer["title"]).lower()]
    if len(candidates) != 1:
        raise ValueError(f"Select the verified color layer explicitly with --wms-layer: {layers}")
    return candidates[0]


def fetch_basemap(client: requests.Session, url: str, layer: str, bbox: tuple,
                  size: int, crs: str, cache: Path | None = None) -> Image.Image:
    # Preserve the exact WMS tile snapshot for deterministic re-rendering.
    key = hashlib.sha256(repr((url, layer, bbox, size, crs)).encode()).hexdigest()
    cached = cache / f"{key}.png" if cache is not None else None
    if cached is not None and cached.exists():
        with Image.open(cached) as image:
            return image.convert("RGB")
    response = client.get(url, params={"SERVICE": "WMS", "VERSION": "1.1.1",
                                      "REQUEST": "GetMap", "LAYERS": layer, "STYLES": "",
                                      "SRS": crs, "BBOX": ",".join(map(str, bbox)),
                                      "WIDTH": size, "HEIGHT": size, "FORMAT": "image/png",
                                      "TRANSPARENT": "FALSE"}, timeout=(15, 90))
    response.raise_for_status()
    image = Image.open(io.BytesIO(response.content)).convert("RGB")
    if image.size != (size, size):
        raise ValueError("Unexpected WMS tile size")
    if np.asarray(image).std() < 2:
        raise ValueError("Blank or nearly uniform WMS tile")
    if cached is not None:
        cached.parent.mkdir(parents=True, exist_ok=True)
        image.save(cached)
    return image


def filter_inundation(polygons, cfg: dict):
    """Select blue HQ100 inundation explicitly; protected yellow areas are excluded."""
    filters = cfg["flood_filters"]
    if not filters:
        raise ValueError("An explicit, metadata-verified flood attribute filter is required")
    counts = {}
    selected = np.ones(len(polygons), dtype=bool)
    for field, value in filters.items():
        if field not in polygons.columns:
            raise ValueError(f"Expected verified source attribute not found: {field}")
        values = polygons[field].astype(str)
        counts[field] = {str(k): int(v) for k, v in values.value_counts(dropna=False).items()}
        if value not in counts[field]:
            raise ValueError(f"Expected value not found in {field}: {value}")
        selected &= values.eq(value).to_numpy()
    result = polygons.loc[selected].copy()
    if result.empty:
        raise ValueError("Verified source filter selected no inundation polygons")
    return result, counts


def prepare_coverage(cfg: dict, cache: Path, client: requests.Session):
    """Load the statewide DVG1 footprint; validate the layer rather than guessing a filename.

    DVG1 contains several administrative levels. The coarsest polygon layer has
    the fewest records. Its union must cover approximately the area of NRW.
    This source is a coverage constraint, not a feature channel or hazard label.
    """
    import pyogrio
    from shapely import prepare, union_all

    archive = download(client, cfg["coverage_url"], cache / "DVG1.zip")
    candidates = extract_shapes(archive, cache / "coverage_shapes")
    layers = []
    for path in candidates:
        for name, geometry_type in pyogrio.list_layers(path):
            if "Polygon" in str(geometry_type):
                info = pyogrio.read_info(path, layer=str(name))
                layers.append((int(info["features"]), str(name), path))
    if not layers:
        raise ValueError("No polygon layers in official coverage archive")
    layers.sort(key=lambda item: (item[0], item[1], str(item[2])))
    count, name, path = layers[0]
    if len(layers) > 1 and layers[1][0] == count:
        raise ValueError(f"Ambiguous coarsest DVG1 polygon layer: {layers[:2]}")
    frame = gpd.read_file(path, layer=name)
    if frame.crs is None:
        raise ValueError("Coverage layer has no CRS")
    frame = frame.to_crs("EPSG:25832")
    valid = frame.geometry[frame.geometry.notna() & ~frame.geometry.is_empty]
    valid = valid.map(lambda geom: geom if geom.is_valid else geom.buffer(0))
    coverage = union_all(valid.values)
    area_km2 = float(coverage.area / 1e6)
    if coverage.is_empty or not coverage.is_valid or not 33000 < area_km2 < 36000:
        raise ValueError(f"Selected DVG1 layer is not a plausible statewide NRW footprint: "
                         f"{name}, {area_km2:.1f} km2")
    prepare(coverage)
    provenance = {
        "coverage_url": cfg["coverage_url"],
        "coverage_sha256": sha256(archive),
        "coverage_layer": name,
        "coverage_layer_records": count,
        "coverage_area_km2": area_km2,
        "coverage_license": "DL-DE Zero 2.0",
    }
    return coverage, provenance


def prepare_sources(cfg: dict, cache: Path, flood_path: Path | None, layer: str | None,
                    wms_layer: str | None, inspect: bool = False):
    """Return inspected polygons, WMS client, color layer and provenance.

    For multiple shapefiles the operator must explicitly select the verified file.
    Non-polygon data are rejected rather than silently converted to a hazard area.
    """
    import pyogrio

    cache.mkdir(parents=True, exist_ok=True)
    client = session()
    metadata = download(client, cfg["metadata_url"], cache / "HWRM_meta.zip")
    source = flood_path or download(client, cfg["flood_url"], cache / "HQ100.zip")
    candidates = extract_shapes(source, cache / "shapes") if source.suffix.lower() == ".zip" else [source]
    if not candidates:
        raise ValueError("No shapefiles in source archive")
    cap_file = cache / "abk_capabilities.xml"
    layers = capabilities(client, cfg["wms_url"], cap_file)
    schemas = []
    for path in candidates:
        for name, geometry_type in pyogrio.list_layers(path):
            info = pyogrio.read_info(path, layer=str(name))
            schemas.append({"path": str(path), "layer": str(name), "geometry_type": str(geometry_type),
                            "fields": [str(field) for field in info["fields"]], "crs": str(info["crs"])})
    if inspect:
        # Attribute codes may distinguish protected and unprotected inundation.
        # Report actual values; no field selection is silently assumed.
        for schema in schemas:
            if "Polygon" in schema["geometry_type"]:
                attributes = pyogrio.read_dataframe(schema["path"], layer=schema["layer"],
                                                    read_geometry=False)
                schema["attribute_counts"] = {
                    field: {str(value): int(count) for value, count in
                            attributes[field].value_counts(dropna=False).head(30).items()}
                    for field in attributes.columns
                }
        return {"metadata_archive": str(metadata), "archive": str(source),
                "archive_sha256": sha256(source), "metadata_sha256": sha256(metadata),
                "capabilities_sha256": sha256(cap_file),
                "vector_layers": schemas, "wms_layers": layers}
    choices = [item for item in schemas if "Polygon" in item["geometry_type"]]
    expected_layer = layer or cfg.get("flood_layer")
    if expected_layer:
        choices = [item for item in choices if item["layer"] == expected_layer]
    if len(choices) != 1:
        raise ValueError(f"Expected one explicitly verified polygon layer; found {choices}. "
                         "Use --flood with a selected polygon file and/or --flood-layer.")
    chosen = choices[0]
    polygons = gpd.read_file(chosen["path"], layer=chosen["layer"])
    all_count = len(polygons)
    polygons, attribute_counts = filter_inundation(polygons, cfg)
    filtered_count = len(polygons)
    if polygons.crs is None:
        raise ValueError("Missing source CRS")
    polygons = polygons.to_crs("EPSG:25832")
    polygons = polygons[polygons.geometry.notna() & ~polygons.geometry.is_empty].copy()
    if not polygons.geom_type.isin(["Polygon", "MultiPolygon"]).all():
        raise ValueError("Unexpected non-polygon geometry")
    invalid = ~polygons.is_valid
    if invalid.any():
        # buffer(0) repairs polygon topology; audit number of repairs.
        polygons.loc[invalid, "geometry"] = polygons.loc[invalid, "geometry"].buffer(0)
    polygons = polygons[~polygons.is_empty].reset_index(drop=True)
    if polygons.empty or not polygons.is_valid.all():
        raise ValueError("No valid polygon data")
    selected = select_color_layer(layers, wms_layer or cfg.get("wms_layer"))
    # Include shapefile sidecars if a local shapefile was supplied.
    source_files = sorted(source.parent.glob(source.stem + ".*")) if source.suffix == ".shp" else [source]
    provenance = {
        "source_mode": "official", "source_url": cfg["flood_url"] if not flood_path else None,
        "source_files": {str(path): sha256(path) for path in source_files if path.is_file()},
        "metadata_url": cfg["metadata_url"], "metadata_sha256": sha256(metadata),
        "selected_vector_layer": chosen, "polygon_count": len(polygons),
        "source_record_count": all_count, "selected_before_geometry_repair": filtered_count,
        "source_attribute_counts": attribute_counts, "flood_filters": cfg["flood_filters"],
        "repaired_polygon_count": int(invalid.sum()),
        "wms_url": cfg["wms_url"], "wms_layer": selected,
        "capabilities_sha256": sha256(cap_file), "license": "DL-DE Zero 2.0 (verify exact sources)",
    }
    return polygons, client, selected, provenance

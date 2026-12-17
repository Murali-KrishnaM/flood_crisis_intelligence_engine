"""Offline verification of the pinned GCC ward features and 2018 maps.

Only XY geometry in EPSG:32644 participates in predicates and measurements.
The PDF reader below targets five individually reviewed and hashed ArcMap exports.
"""

from __future__ import annotations

import json
import re
import zlib
from dataclasses import dataclass, field
from itertools import combinations
from pathlib import Path

import numpy as np
from pyproj import CRS, Transformer
from research_evidence import verify_sources
from shapely.geometry import Point, Polygon, box

SOURCE_ITEM = "53cd1b287dad455da78c8c2b0cbb4abe"
UTM = CRS.from_epsg(32644)
WGS_TO_UTM = Transformer.from_crs("OGC:CRS84", UTM, always_xy=True)
WARD_IDS = ("177", "178")
CONTEXT_IDS = (
    "161",
    "163",
    "165",
    "170",
    "172",
    "173",
    "175",
    "176",
    "177",
    "178",
    "179",
    "180",
    "181",
    "182",
    "184",
    "186",
    "189",
)
# Manually read from the old/new tables on GCC maps G6, G7 and G16-G18.
# A listed division describes possible overlap, not membership of a point.
OLD_PARTS = {
    "175": ["177"],
    "176": ["177", "178"],
    "177": ["177", "178", "179"],
    "178": ["179", "180"],
    "179": ["176", "181"],
}


@dataclass
class WardAudit:
    report: dict
    focus: dict[str, Polygon] = field(default_factory=dict)
    context: dict[str, Polygon] = field(default_factory=dict)
    published: dict[str, Polygon] = field(default_factory=dict)


def check_utm(ref: dict | None) -> None:
    if not ref or ref.get("wkid") != 32644 or ref.get("latestWkid", 32644) != 32644:
        raise ValueError("Expected an explicit EPSG:32644 spatial reference")


def load_wards(layer: dict, response: dict, expected=WARD_IDS) -> dict[str, Polygon]:
    """Narrow schema for the inspected, simple, single-ring features."""
    if (layer.get("id"), layer.get("name"), layer.get("serviceItemId")) != (
        4,
        "Ward_Boundary",
        SOURCE_ITEM,
    ):
        raise ValueError("Unexpected GCC layer or service item")
    if any(doc.get("geometryType") != "esriGeometryPolygon" for doc in (layer, response)):
        raise ValueError("Expected GCC polygon features")
    extent = layer.get("extent", {})
    for ref in (
        layer.get("sourceSpatialReference"),
        layer.get("spatialReference"),
        extent.get("spatialReference"),
        response.get("spatialReference"),
    ):
        check_utm(ref)
    bounds = box(extent["xmin"], extent["ymin"], extent["xmax"], extent["ymax"])
    if response.get("exceededTransferLimit") or len(response.get("features", [])) != len(expected):
        raise ValueError("Expected all wards with no query truncation")
    result = {}
    ids = set()
    for feature in response["features"]:
        attrs = feature.get("attributes", {})
        ward, gid = attrs.get("ward"), attrs.get("objectid")
        if ward not in expected or ward in result or gid is None or gid in ids:
            raise ValueError("Missing, unexpected or duplicate ward or feature ID")
        ids.add(gid)
        rings = (feature.get("geometry") or {}).get("rings") or []
        if len(rings) != 1 or len(rings[0]) < 4 or rings[0][0] != rings[0][-1]:
            raise ValueError("Review changed geometry, expected one closed exterior")
        xy = np.asarray(rings[0], dtype=float)
        if xy.shape != (len(rings[0]), 2) or not np.isfinite(xy).all():
            raise ValueError("Expected finite XY ward vertices")
        polygon = Polygon(xy)
        if (
            polygon.is_empty
            or not polygon.is_valid
            or polygon.exterior.is_ccw
            or not bounds.covers(polygon)
        ):
            raise ValueError(f"Invalid topology, exterior orientation or bounds in {ward}")
        result[ward] = polygon
    if not result["177"].touches(result["178"]):
        raise ValueError("Expected adjacent wards with disjoint interiors")
    if any(a.intersection(b).area > 0 for a, b in combinations(result.values(), 2)):
        raise ValueError("Overlapping ward interiors")
    return result


def locate(point: Point, polygons: dict[str, Polygon], outside="outside_both") -> str:
    """Never allocate boundary points to the first matching ward."""
    edge = sorted(key for key, polygon in polygons.items() if polygon.touches(point))
    if edge:
        return "boundary:" + "+".join(edge)
    matches = sorted(key for key, polygon in polygons.items() if polygon.contains(point))
    if len(matches) > 1:
        return "ambiguous:" + "+".join(matches)
    return matches[0] if matches else outside


def historical_match(point: Point, label: str, audit: WardAudit) -> dict:
    """Screen label compatibility only where the service and map agree."""
    context = locate(point, audit.context, "outside_query") if audit.context else "BLOCKED"
    published = locate(point, audit.published, "outside_maps") if audit.published else "BLOCKED"
    listed = "unknown"
    if context == published and context in OLD_PARTS and label.isdecimal():
        listed = "yes" if label in OLD_PARTS[context] else "no"
    return {"context_ward": context, "map_2018": published, "listed_old_part": listed}


def fit_viewport(bbox: list[float], projected: np.ndarray) -> tuple[np.ndarray, float]:
    """Map PDF coordinates to metres using all four viewport control pairs."""
    x1, y1, x2, y2 = bbox
    source = np.array([[x1, y2, 1], [x1, y1, 1], [x2, y1, 1], [x2, y2, 1]])
    if not np.isfinite(source).all() or not np.isfinite(projected).all():
        raise ValueError("Nonfinite control coordinates")
    matrix, _, rank, _ = np.linalg.lstsq(source, projected, rcond=None)
    if rank != 3 or np.linalg.matrix_rank(matrix[:2]) != 2:
        raise ValueError("Degenerate map control points")
    residual = np.linalg.norm(source @ matrix - projected, axis=1).max()
    return matrix, float(residual)


def _map_outline(data: bytes) -> tuple[Polygon, float]:
    """Read only the verified GCC maps. The first clip is the page, the next the ward.

    All use a single unrotated viewport and an untransformed, linear clipping
    path in the first content stream. This is deliberately not a generic PDF parser.
    """

    def numbers(key: bytes) -> list[float]:
        groups = re.findall(key + rb"\[([^]]+)\]", data)
        if len(groups) != 1:
            raise ValueError("Unexpected geographic viewport structure")
        return [float(x) for x in groups[0].split()]

    wkt = re.findall(rb"/WKT\((PROJCS\[.*?\])\)", data)
    if len(wkt) != 1 or not CRS.from_wkt(wkt[0].decode("ascii")).equals(UTM):
        raise ValueError("Unrecognized map projection")
    if numbers(b"/LPTS") != [0, 1, 0, 0, 1, 0, 1, 1]:
        raise ValueError("Unexpected geographic control order")
    latlon = np.array(numbers(b"/GPTS")).reshape(4, 2)
    ground = np.column_stack(WGS_TO_UTM.transform(latlon[:, 1], latlon[:, 0], errcheck=True))
    matrix, residual = fit_viewport(numbers(b"/Viewport/BBox"), ground)
    content = zlib.decompress(data.split(b"stream\r\n", 1)[1])
    page, path, _ = content.split(b"W* n", 2)
    if b" cm" in page or not re.fullmatch(
        rb"\s*q\s+q\s+[0-9.]+ [0-9.]+ m(?:\s+[0-9.]+ [0-9.]+ l)+\s+h\s*", path
    ):
        raise ValueError("Unexpected map clip path, manual review required")
    coords = re.findall(rb"([0-9.]+) ([0-9.]+) [ml]", path)
    if len(coords) < 4 or coords[0] != coords[-1]:
        raise ValueError("Map outline is not closed")
    points = np.column_stack((np.array(coords, dtype=float), np.ones(len(coords))))
    polygon = Polygon(points @ matrix)
    if polygon.is_empty or not polygon.is_valid:
        raise ValueError("Invalid map clip")
    return polygon, residual


def compare_outlines(ward: Polygon, reference: Polygon) -> dict:
    return {
        "intersection_over_union": ward.intersection(reference).area / ward.union(reference).area,
        "symmetric_difference_m2": ward.symmetric_difference(reference).area,
        "discrete_hausdorff_m": ward.hausdorff_distance(reference),
        "map_area_m2": reference.area,
    }


def boundary_check(folder: Path) -> WardAudit:
    """Fail closed on unreviewed evidence. Other local audits can still run."""
    status = verify_sources(folder)
    result = {
        "source_integrity": status,
        "legal_effective_version": "BLOCKED",
        "comparison": "BLOCKED",
        "analysis_crs": "EPSG:32644",
    }
    audit = WardAudit(report=result)
    required = ("G6", "G7", "G8", "G11")
    if any(status[key] != "matched" for key in required):
        return audit
    layer = json.loads((folder / "gcc_layer.json").read_bytes())
    query = json.loads((folder / "gcc_wards.json").read_bytes())
    audit.focus = load_wards(layer, query)
    if all(status[key] == "matched" for key in ("G12", "G16", "G17", "G18")):
        context = json.loads((folder / "gcc_context.json").read_bytes())
        audit.context = load_wards(layer, context, CONTEXT_IDS)
        if not all(audit.context[key].equals(audit.focus[key]) for key in WARD_IDS):
            raise ValueError("The two GCC queries disagree on focus geometry")
    polygons = audit.context or audit.focus
    comparisons = {}
    for ward in OLD_PARTS if audit.context else WARD_IDS:
        name = "gcc_map.pdf" if ward == "177" else f"gcc_map{ward}.pdf"
        published, error = _map_outline((folder / name).read_bytes())
        audit.published[ward] = published
        polygon = polygons[ward]
        comparisons[ward] = {
            "area_m2": polygon.area,
            "bounds_m": polygon.bounds,
            "control_fit_max_residual_m": error,
            "listed_old_parts": OLD_PARTS[ward],
            **compare_outlines(polygon, published),
        }
    result.update(
        comparison="computed",
        wards=comparisons,
        context_features=len(audit.context),
        shared_boundary_m=polygons["177"].intersection(polygons["178"]).length,
    )
    return audit

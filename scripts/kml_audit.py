"""Read local KML 2.2 into an audit, preserving 1-based placemark lineage."""

from __future__ import annotations

import hashlib
import math
import struct
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

from shapely.geometry import (
    GeometryCollection,
    LineString,
    MultiLineString,
    MultiPoint,
    MultiPolygon,
    Point,
    Polygon,
)
from shapely.validation import explain_validity
from source_provenance import local_digest
from ward_boundary import WGS_TO_UTM, WardAudit, historical_match, locate

NS = "{http://www.opengis.net/kml/2.2}"
HOTSPOTS = "Chennai 2015 GCC Area Flood Hotspots.kml"
GEOMETRIES = {NS + tag for tag in ("Point", "LineString", "Polygon", "MultiGeometry")}


class Unusable(ValueError):
    def __init__(self, reason: str, quality: str = "invalid"):
        self.quality = quality
        super().__init__(reason)


def check_lonlat(lon: float, lat: float) -> None:
    # Broad study-area sanity check only. No spatial clipping to these limits.
    if not (79 <= lon <= 81 and 12 <= lat <= 14):
        raise Unusable("coordinate outside Chennai study envelope or axes swapped")


def _coordinates(node: ET.Element) -> list[tuple[float, float]]:
    fields = node.findall(NS + "coordinates")
    if not fields or not (fields[0].text or "").strip():
        raise Unusable("empty coordinates", "empty")
    if len(fields) != 1:
        raise Unusable("repeated coordinate elements")
    result = []
    for token in fields[0].text.split():
        try:
            values = [float(value) for value in token.split(",")]
        except ValueError as exc:
            raise Unusable("non-numeric coordinate") from exc
        if len(values) not in (2, 3) or not all(map(math.isfinite, values)):
            raise Unusable("expected finite longitude, latitude and optional altitude")
        check_lonlat(*values[:2])
        result.append((values[0], values[1]))
    return result


def _ring(node: ET.Element) -> list[tuple[float, float]]:
    rings = node.findall(NS + "LinearRing")
    if len(rings) != 1:
        raise Unusable("expected one LinearRing per boundary")
    xy = _coordinates(rings[0])
    if len(xy) < 4 or xy[0] != xy[-1]:
        raise Unusable("short or unclosed polygon ring")
    return xy


def _geometry(node: ET.Element):
    if node.tag == NS + "Point":
        xy = _coordinates(node)
        if len(xy) != 1:
            raise Unusable("expected one position per point")
        return Point(xy[0])
    if node.tag == NS + "LineString":
        xy = _coordinates(node)
        if len(xy) < 2:
            raise Unusable("line requires at least two positions")
        return LineString(xy)
    if node.tag == NS + "Polygon":
        outer = node.findall(NS + "outerBoundaryIs")
        if len(outer) != 1:
            raise Unusable("expected one polygon exterior")
        return Polygon(_ring(outer[0]), [_ring(h) for h in node.findall(NS + "innerBoundaryIs")])
    if not len(node):
        raise Unusable("empty MultiGeometry", "empty")
    if any(child.tag not in GEOMETRIES for child in node):
        raise Unusable("unsupported MultiGeometry child")
    parts = [_geometry(child) for child in node]
    types = {part.geom_type for part in parts}
    if len(types) == 1:
        factory = {"Point": MultiPoint, "Polygon": MultiPolygon, "LineString": MultiLineString}
        return factory.get(parts[0].geom_type, GeometryCollection)(parts)
    return GeometryCollection(parts)


def _validated(mark: ET.Element):
    parts = [node for node in mark if node.tag in GEOMETRIES]
    if not parts:
        raise Unusable("missing or unsupported geometry", "missing")
    if len(parts) != 1:
        raise Unusable("ambiguous geometry")
    geom = _geometry(parts[0])
    if geom.is_empty:
        raise Unusable("empty geometry", "empty")
    if not geom.is_valid:
        raise Unusable(f"invalid topology: {explain_validity(geom)}")
    return geom


def audit_layer(
    path: Path, root: Path, wards: dict, audit: WardAudit | None = None
) -> tuple[dict, list[dict], list[dict]]:
    name = path.relative_to(root).as_posix()
    quality = Counter(valid=0, missing=0, empty=0, invalid=0)
    types, issues, hotspots = Counter(), [], []
    sequence = hashlib.sha256()
    count = 0
    extent = None
    events = ET.iterparse(path, events=("start", "end"))
    _, top = next(events)
    if top.tag != NS + "kml":
        raise ValueError(f"Expected a KML 2.2 document in {name}")
    for event, node in events:
        if event != "end" or node.tag != NS + "Placemark":
            continue
        count += 1
        ref = {"source_file": name, "placemark": count}
        overlay = "unusable"
        point = None
        try:
            geom = _validated(node)
            if path.name == HOTSPOTS and geom.geom_type != "Point":
                raise Unusable("expected a hotspot point")
        except Unusable as exc:
            quality[exc.quality] += 1
            issues.append({**ref, "quality": exc.quality, "reason": str(exc)})
        else:
            quality["valid"] += 1
            types[geom.geom_type] += 1
            x1, y1, x2, y2 = geom.bounds
            if extent is None:
                extent = (x1, y1, x2, y2)
            else:
                extent = (min(extent[0], x1), min(extent[1], y1), max(extent[2], x2), max(extent[3], y2))
            if geom.geom_type == "Point":
                sequence.update(struct.pack(">dd", geom.x, geom.y))
                if path.name == HOTSPOTS:
                    point = Point(WGS_TO_UTM.transform(geom.x, geom.y, errcheck=True))
                    overlay = locate(point, wards) if wards else "BLOCKED"
        if path.name == HOTSPOTS:
            label = node.findtext(f".//{NS}SimpleData[@name='ward']") or "unknown"
            row = {**ref, "source_ward": label, "overlay": overlay}
            if audit and point is not None and (label in ("177", "178") or overlay in wards):
                row.update(historical_match(point, label, audit))
            hotspots.append(row)
        node.clear()
    return (
        {
            "source_file": name,
            "sha256": local_digest(path),
            "placemarks": count,
            "quality": dict(quality),
            "valid_geometry_types": dict(types),
            "valid_bounds_lonlat": extent,
            "point_sequence_sha256": sequence.hexdigest() if count and types["Point"] == count else None,
        },
        issues,
        hotspots,
    )


def mark_duplicate_layers(layers: list[dict]) -> None:
    """Collapse only whole, valid point sequences. Preserve every source entry."""
    first = {}
    for layer in sorted(layers, key=lambda x: x["source_file"]):
        key, name = layer["point_sequence_sha256"], layer["source_file"]
        representative = first.setdefault(key, name) if key else name
        layer["representative"] = representative
        layer["unique_layer_rows"] = layer["placemarks"] if name == representative else 0

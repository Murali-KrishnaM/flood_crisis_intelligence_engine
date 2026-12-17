"""Offline Ward 177 spatial audit. Write a new research directory only."""

from __future__ import annotations

import argparse
import csv
import json
import math
from collections import Counter
from pathlib import Path

import pyproj
import shapely
from kml_audit import HOTSPOTS, audit_layer, check_lonlat, mark_duplicate_layers
from pyproj import Transformer
from research_evidence import ROOT, save_report
from risk_config import PROJECT_STATIONS
from shapely.geometry import Point
from source_provenance import local_digest
from ward_boundary import UTM, boundary_check, locate

TO_LONLAT = Transformer.from_crs(3857, "OGC:CRS84", always_xy=True)
TO_UTM = Transformer.from_crs(3857, UTM, always_xy=True)


def _station_point(feature: dict, row: dict) -> Point:
    geometry = feature.get("geometry") or {}
    xy = geometry.get("coordinates") or []
    if geometry.get("type") != "Point" or len(xy) != 2 or not all(map(math.isfinite, xy)):
        raise ValueError("Missing or invalid station point coordinates")
    props = feature["properties"]
    lon, lat = TO_LONLAT.transform(*xy, errcheck=True)
    check_lonlat(lon, lat)
    for ref in (props, row):
        for field, value in (("longitude", lon), ("latitude", lat)):
            if not math.isclose(float(ref[field]), value, abs_tol=1e-6, rel_tol=0):
                raise ValueError(f"{row['station_id']} coordinate mismatch in {field}")
    if props["stationname"] != row["station_name"]:
        raise ValueError(f"{row['station_id']} station name mismatch")
    return Point(TO_UTM.transform(*xy, errcheck=True))


def audit_stations(root: Path, wards: dict, stations=PROJECT_STATIONS, *, published=None) -> dict:
    """Require one matching station per snapshot and identical positions across captures."""
    metadata = root / "Datasets/metadata/stations.csv"
    sources = sorted((root / "Datasets/raw/rtff/arg/_meta").glob("arg_layer_*.json"))
    if not metadata.is_file() or not sources:
        return {"status": "BLOCKED", "reason": "Missing station metadata or ARG layer"}
    with metadata.open(encoding="utf-8-sig", newline="") as stream:
        selected = [r for r in csv.DictReader(stream) if r["station_id"] in stations]
    if Counter(r["station_id"] for r in selected) != Counter(stations):
        raise ValueError("Missing or repeated project station in stations.csv")
    points = {}
    for path in sources:
        layer = json.loads(path.read_bytes())
        crs = layer.get("crs") or {}
        if (
            layer.get("type") != "FeatureCollection"
            or crs.get("type") != "name"
            or crs.get("properties", {}).get("name") != "urn:ogc:def:crs:EPSG::3857"
        ):
            raise ValueError(f"Missing or unexpected station layer CRS in {path.name}")
        for row in selected:
            key = row["station_id"]
            matches = [f for f in layer["features"] if f["properties"].get("argid") == key]
            if len(matches) != 1:
                raise ValueError(f"Expected one {key} in {path.name}, found {len(matches)}")
            point = _station_point(matches[0], row)
            if not point.equals(points.setdefault(key, point)):
                raise ValueError(f"Inconsistent {key} coordinates in {path.name}")
    locations = {}
    for key, point in points.items():
        details = {"overlay": locate(point, wards) if wards else "BLOCKED"}
        if wards:
            ward = wards["177"]
            details.update(
                ward_distance_m=point.distance(ward),
                boundary_distance_m=point.distance(ward.boundary),
                centroid_distance_m=point.distance(ward.centroid),
                ward_178_distance_m=point.distance(wards["178"]),
            )
        if published:
            details["map_overlay"] = locate(point, {k: published[k] for k in ("177", "178")})
        locations[key] = details
    return {
        "status": "checked" if wards else "BLOCKED",
        "source_crs": "EPSG:3857",
        "station_count": len(locations),
        "snapshot_count": len(sources),
        "sources": {p.relative_to(root).as_posix(): local_digest(p) for p in [metadata, *sources]},
        "locations": locations,
    }


def _csv(path: Path, fields: list[str], rows: list[dict]) -> None:
    with path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def run_spatial(root: Path, output: Path) -> dict:
    output.mkdir(parents=True, exist_ok=False)
    audit = boundary_check(root / "Datasets/research/p0c")
    stations = audit_stations(root, audit.focus, published=audit.published)
    layers, exceptions, hotspots = [], [], []
    files = sorted((root / "Datasets/raw/flood").rglob("*.kml"))
    for path in files:
        summary, issues, marks = audit_layer(path, root, audit.focus, audit)
        layers.append(summary)
        exceptions.extend(issues)
        hotspots.extend(marks)
    mark_duplicate_layers(layers)
    counts = Counter((row["source_ward"], row["overlay"]) for row in hotspots)
    history = Counter(
        (row["source_ward"], row["context_ward"], row["map_2018"], row["listed_old_part"])
        for row in hotspots
        if "context_ward" in row
    )
    total = sum(x["placemarks"] for x in layers)
    expected = (
        len(files) == 13
        and sum(p.name == HOTSPOTS for p in files) == 1
        and all(x["placemarks"] for x in layers)
    )
    inventory = {
        "status": "checked" if expected else "BLOCKED",
        "files": len(files),
        "kml_horizontal_crs": "OGC:CRS84",
        "placemarks": total,
        "usable_geometry": total - len(exceptions),
        "geometry_exceptions": len(exceptions),
        "after_layer_deduplication": sum(x["unique_layer_rows"] for x in layers),
        "hotspots": len(hotspots),
        "overlay_counts": dict(Counter(x["overlay"] for x in hotspots)),
        "version_check": [
            {
                "source_ward": key,
                "service_ward": ward,
                "map_2018": published,
                "listed_old_part": listed,
                "count": count,
            }
            for (key, ward, published, listed), count in sorted(history.items())
        ],
        "focus_cross_tab": [
            {"source_ward": key, "overlay": overlay, "count": count}
            for (key, overlay), count in sorted(counts.items())
            if key in ("177", "178") or overlay != "outside_both"
        ],
    }
    report = {
        "version": "p0c-spatial-v1",
        "boundary": audit.report,
        "stations": stations,
        "inventory": inventory,
        "layers": layers,
        "libraries": {
            "shapely": shapely.__version__,
            "geos": shapely.geos_version_string,
            "pyproj": pyproj.__version__,
            "proj": pyproj.proj_version_str,
        },
    }
    _csv(output / "geometry_issues.csv", ["source_file", "placemark", "quality", "reason"], exceptions)
    _csv(
        output / "hotspots.csv",
        [
            "source_file",
            "placemark",
            "source_ward",
            "overlay",
            "context_ward",
            "map_2018",
            "listed_old_part",
        ],
        hotspots,
    )
    save_report(output / "spatial.json", report)
    return report


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="fresh directory for audit files")
    args = parser.parse_args(argv)
    try:
        report = run_spatial(ROOT, args.output)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps(report["inventory"], indent=2))
    print(f"Report saved in {args.output}")
    return int(
        any(report[key]["status"] == "BLOCKED" for key in ("stations", "inventory"))
        or not report["boundary"].get("context_features")
    )


if __name__ == "__main__":
    raise SystemExit(main())

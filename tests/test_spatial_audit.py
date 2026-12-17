"""Synthetic geospatial data exercise all quality branches without network access."""

import csv
import json
import sys
from pathlib import Path

import pytest
from pyproj import Transformer
from shapely.geometry import box

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from kml_audit import HOTSPOTS, audit_layer, mark_duplicate_layers
from spatial_audit import audit_stations, run_spatial
from ward_boundary import WGS_TO_UTM

HEADER = '<kml xmlns="http://www.opengis.net/kml/2.2"><Document>'
FOOTER = "</Document></kml>"


def make_layer(path, geometries):
    path.write_text(
        HEADER + "".join(f"<Placemark>{g}</Placemark>" for g in geometries) + FOOTER, encoding="utf-8"
    )
    return path


def point(xy):
    return f"<Point><coordinates>{xy}</coordinates></Point>"


def ring(xy):
    return (
        "<Polygon><outerBoundaryIs><LinearRing><coordinates>"
        + xy
        + "</coordinates></LinearRing></outerBoundaryIs></Polygon>"
    )


def wards():
    x, y = WGS_TO_UTM.transform(80.2, 13)
    return {"177": box(x - 10, y - 10, x + 10, y + 10), "178": box(x + 10, y - 10, x + 30, y + 10)}


def test_quality_accounting_and_traceable_invalid_geometries(tmp_path):
    path = make_layer(
        tmp_path / "a.kml",
        [
            point("80,13"),
            point("80.5,13,0"),
            "",
            point(""),
            point("13,80"),
            point("nan,13"),
            point("80,13,0,1"),
            ring("80,13 80.2,13 80,13.2"),
            ring("80,13 80.1,13.1 80.1,13 80,13.1 80,13"),
            "<MultiGeometry>" + point("80,13") + point("80.5,13") + "</MultiGeometry>",
            "<LineString><coordinates>80,13 80.2,13</coordinates></LineString>",
        ],
    )
    info, issues, rows = audit_layer(path, tmp_path, {})
    assert info["quality"] == {"valid": 4, "missing": 1, "empty": 1, "invalid": 5}
    assert sum(info["quality"].values()) == info["placemarks"] == 11
    assert [row["placemark"] for row in issues] == list(range(3, 10))
    assert info["point_sequence_sha256"] is None and not rows
    assert "topology" in issues[-1]["reason"]


def test_wrong_namespace_does_not_silently_set_a_crs(tmp_path):
    path = tmp_path / "other.kml"
    path.write_text("<kml><Placemark/></kml>", encoding="utf-8")
    with pytest.raises(ValueError, match="KML"):
        audit_layer(path, tmp_path, {})


def test_deduplicate_entire_ordered_xy_sequences_with_lineage(tmp_path):
    one, two = point("80,13"), point("80.5,13")
    layers = []
    for name, records in [
        ("b", ["<name>z</name>" + one, two]),
        ("a", [point("80.0,13,0"), two]),
        ("c", [two, one]),
    ]:
        path = make_layer(tmp_path / f"{name}.kml", records)
        layers.append(audit_layer(path, tmp_path, {})[0])
    mark_duplicate_layers(layers)
    assert [layer["representative"] for layer in layers] == ["a.kml", "a.kml", "c.kml"]
    assert sum(layer["unique_layer_rows"] for layer in layers) == 4
    assert sum(layer["placemarks"] for layer in layers) == 6


def test_hotspot_keeps_disagreeing_and_invalid_labels(tmp_path):
    label = '<ExtendedData><SimpleData name="ward">178</SimpleData></ExtendedData>'
    path = make_layer(tmp_path / HOTSPOTS, [label + point("80.2,13"), label, point("80,13")])
    _, _, rows = audit_layer(path, tmp_path, wards())
    assert [(r["source_ward"], r["overlay"]) for r in rows] == [
        ("178", "177"),
        ("178", "unusable"),
        ("unknown", "outside_both"),
    ]
    assert audit_layer(path, tmp_path, {})[2][0]["overlay"] == "BLOCKED"


def station_files(tmp_path):
    meta = tmp_path / "Datasets/metadata"
    meta.mkdir(parents=True)
    (meta / "stations.csv").write_text(
        "station_id,latitude,longitude,station_name\nA,13,80.2,Example\n", encoding="utf-8"
    )
    arg = tmp_path / "Datasets/raw/rtff/arg/_meta"
    arg.mkdir(parents=True)
    pos = Transformer.from_crs(4326, 3857, always_xy=True).transform(80.2, 13)
    data = {
        "type": "FeatureCollection",
        "crs": {"type": "name", "properties": {"name": "urn:ogc:def:crs:EPSG::3857"}},
        "features": [
            {
                "type": "Feature",
                "properties": {
                    "argid": "A",
                    "longitude": 80.2,
                    "latitude": 13,
                    "stationname": "Example",
                },
                "geometry": {"type": "Point", "coordinates": pos},
            }
        ],
    }
    (arg / "arg_layer_1.json").write_text(json.dumps(data), encoding="utf-8")
    return arg, data


def test_geographic_matches_require_consistent_projected_station_evidence(tmp_path):
    arg, data = station_files(tmp_path)
    result = audit_stations(tmp_path, wards(), ["A"], published=wards())
    assert result["locations"]["A"]["overlay"] == "177"
    assert result["locations"]["A"]["map_overlay"] == "177"
    assert result["locations"]["A"]["centroid_distance_m"] == pytest.approx(0, abs=1e-6)
    data["features"][0]["geometry"]["coordinates"] = [13, 80.2]
    (arg / "arg_layer_2.json").write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="coordinate"):
        audit_stations(tmp_path, wards(), ["A"])
    del data["crs"]
    (arg / "arg_layer_2.json").write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="CRS"):
        audit_stations(tmp_path, wards(), ["A"])


def test_blocked_offline_output_is_exclusive(tmp_path):
    folder = tmp_path / "Datasets/raw/flood"
    folder.mkdir(parents=True)
    make_layer(folder / HOTSPOTS, [point("80,13")])
    out = tmp_path / "run"
    report = run_spatial(tmp_path, out)
    assert report["boundary"]["comparison"] == "BLOCKED"
    assert report["stations"]["status"] == "BLOCKED"
    assert report["inventory"]["status"] == "BLOCKED"
    with (out / "hotspots.csv").open(encoding="utf-8-sig", newline="") as stream:
        assert next(iter(csv.DictReader(stream)))["overlay"] == "BLOCKED"
    with pytest.raises(FileExistsError):
        run_spatial(tmp_path, out)

"""Known answers for the cartographic cross-check. No network or external files."""

import sys
from pathlib import Path

import numpy as np
import pytest
from shapely.geometry import Point, box

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from research_evidence import verify_sources
from ward_boundary import (
    SOURCE_ITEM,
    WGS_TO_UTM,
    compare_outlines,
    fit_viewport,
    load_wards,
    locate,
)


def examples():
    ref = {"wkid": 32644, "latestWkid": 32644}
    layer = {
        "name": "Ward_Boundary",
        "serviceItemId": SOURCE_ITEM,
        "id": 4,
        "sourceSpatialReference": ref,
        "spatialReference": ref,
        "geometryType": "esriGeometryPolygon",
        "extent": {
            "spatialReference": ref,
            "xmin": 410000,
            "xmax": 420000,
            "ymin": 1430000,
            "ymax": 1440000,
        },
    }
    data = {"geometryType": layer["geometryType"], "spatialReference": ref, "features": []}
    for n, x in [(177, 415000), (178, 416000)]:
        ring = [[x, 1435000], [x, 1436000], [x + 1000, 1436000], [x + 1000, 1435000], [x, 1435000]]
        data["features"].append(
            {"attributes": {"ward": str(n), "objectid": n}, "geometry": {"rings": [ring]}}
        )
    return layer, data


def test_projected_known_answers_with_shared_boundary():
    assert WGS_TO_UTM.transform(81, 0) == pytest.approx((500000, 0), abs=1e-6)
    polygons = load_wards(*examples())
    assert polygons["177"].area == 1_000_000
    assert locate(Point(415500, 1435500), polygons) == "177"
    assert locate(Point(416000, 1435500), polygons) == "boundary:177+178"
    assert locate(Point(417003, 1435500), polygons) == "outside_both"
    assert polygons["178"].distance(Point(417003, 1435500)) == 3


@pytest.mark.parametrize(
    "issue",
    [
        "missing_crs",
        "inconsistent_crs",
        "missing_layer_crs",
        "duplicate",
        "truncated",
        "open",
        "empty",
        "topology",
        "multipart",
        "wrong_bounds",
        "wrong_item",
        "overlap",
    ],
)
def test_reject_unexpected_ward_evidence(issue):
    layer, data = examples()
    first, second = data["features"]
    ring = first["geometry"]["rings"][0]
    if issue == "missing_crs":
        del data["spatialReference"]
    elif issue == "inconsistent_crs":
        data["spatialReference"] = {"wkid": 32644, "latestWkid": 4326}
    elif issue == "missing_layer_crs":
        del layer["sourceSpatialReference"]
    elif issue == "duplicate":
        second["attributes"]["ward"] = "177"
    elif issue == "truncated":
        data["exceededTransferLimit"] = True
    elif issue == "open":
        ring.pop()
    elif issue == "empty":
        ring.clear()
    elif issue == "topology":
        ring[2], ring[3] = ring[3], ring[2]
    elif issue == "multipart":
        first["geometry"]["rings"].append(ring)
    elif issue == "wrong_bounds":
        layer["extent"]["xmin"] = 419000
    elif issue == "wrong_item":
        layer["serviceItemId"] = "different"
    else:
        second["geometry"] = first["geometry"]
    with pytest.raises(ValueError):
        load_wards(layer, data)


def test_affine_control_and_identical_shapes():
    viewport = [0, 100, 200, 0]
    ground = np.array([[10, 50], [10, 250], [410, 250], [410, 50]])
    transform, residual = fit_viewport(viewport, ground)
    assert np.array([100, 50, 1]) @ transform == pytest.approx([210, 150])
    assert residual < 1e-10
    square = box(10, 50, 410, 250)
    assert compare_outlines(square, square)["intersection_over_union"] == 1
    assert compare_outlines(square, box(10, 50, 210, 250))["intersection_over_union"] == 0.5
    with pytest.raises(ValueError):
        fit_viewport([0, 0, 0, 0], ground)


def test_missing_and_changed_sources_never_used(tmp_path):
    (tmp_path / "gcc_map.pdf").write_bytes(b"different")
    status = verify_sources(tmp_path)
    assert status["G6"] == "changed"
    assert status["G11"] == "missing"


def test_legend_support_requires_map_and_query_agreement():
    from ward_boundary import WardAudit, historical_match

    point = Point(3, 4)
    area = box(1, 1, 5, 5)
    audit = WardAudit({}, context={"176": area}, published={"176": area})
    assert historical_match(point, "177", audit)["listed_old_part"] == "yes"
    assert historical_match(point, "190", audit)["listed_old_part"] == "no"
    assert historical_match(point, "unknown", audit)["listed_old_part"] == "unknown"
    audit.published["177"] = area
    assert historical_match(point, "177", audit)["listed_old_part"] == "unknown"
    audit.published.pop("176")
    assert historical_match(point, "177", audit)["listed_old_part"] == "unknown"
    assert historical_match(Point(1, 4), "177", audit)["listed_old_part"] == "unknown"


def synthetic_map(crs=32644, close=True):
    """Minimal reviewed layout. Page and map paths differ by a factor of four."""
    import zlib

    from pyproj import CRS, Transformer

    transform = Transformer.from_crs(32644, "OGC:CRS84", always_xy=True)
    points = [(415000, 1435000), (415000, 1435100), (415100, 1435100), (415100, 1435000)]
    corners = " ".join(f"{lat} {lon}" for lon, lat in [transform.transform(*p) for p in points])
    projection = CRS.from_epsg(crs).to_wkt("WKT1_ESRI")
    end = "25 25" if close else "20 25"
    stream = f"0 0 m 100 0 l 100 100 l 0 100 l 0 0 l h W* n q q 25 25 m 75 25 l 75 75 l 25 75 l {end} l h W* n"
    header = (
        f"/Viewport/BBox[0 100 100 0]/WKT({projection})/LPTS[0 1 0 0 1 0 1 1]"
        f"/GPTS[{corners}]\nstream\r\n"
    )
    return header.encode() + zlib.compress(stream.encode())


def test_known_projected_clip_without_an_external_pdf():
    from ward_boundary import _map_outline

    shape, residual = _map_outline(synthetic_map())
    assert residual < 1e-6
    assert shape.area == pytest.approx(2500, abs=1e-5)
    assert shape.bounds == pytest.approx([415025, 1435025, 415075, 1435075], abs=1e-6)
    with pytest.raises(ValueError, match="projection"):
        _map_outline(synthetic_map(crs=32643))
    with pytest.raises(ValueError, match="closed"):
        _map_outline(synthetic_map(close=False))

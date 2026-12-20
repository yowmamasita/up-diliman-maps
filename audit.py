"""Check map coordinates against measured drone reference points and the source."""

import csv
import xml.etree.ElementTree as ET
from pathlib import Path
from statistics import median

import osmium as osm
import rasterio
from shapely.geometry import Point, Polygon

from geography import project
from terrain import H, W, X, Y

# Explicit members for the SW business school, NW Vinzons and NW grandstand corners.
corners = {"w30605393": 338420913, "w97654153": 1130536256, "w209304069": 2195312695}
render_ids = {
    "n17216442": "w4095389",
    "w129624180": "r1749293",
    "w331674955": "r8092763",
}


def measure():
    with Path("checkpoints.csv").open() as fp:
        points = list(csv.DictReader(fp))
    by_id = {p["osm"]: p for p in points}
    found = {}
    for obj in osm.FileProcessor("source/diliman.osm.pbf").with_locations():
        key = f"{obj.type_str()}{obj.id}"
        if key not in by_id:
            continue
        a = by_id[key]
        anchor = Point(project.transform(float(a["lon"]), float(a["lat"])))
        assert anchor.distance(Point(float(a["easting"]), float(a["northing"]))) < 0.001
        if obj.is_node():
            match = Point(project.transform(obj.lon, obj.lat))
        elif a["method"] == "centroid":
            match = Polygon(
                [project.transform(n.lon, n.lat) for n in obj.nodes]
            ).centroid
        else:
            node = next(n for n in obj.nodes if n.ref == corners[key])
            match = Point(project.transform(node.lon, node.lat))
        found[key] = (match, anchor.distance(match))
    assert by_id.keys() == found.keys(), (
        f"Missing checkpoints {by_id.keys() - found.keys()}"
    )
    return points, found


def verify(stem, found):
    root = ET.parse(stem + ".svg").getroot()
    assert root.get("viewBox") == f"0 0 {W} {H}"
    assert all(
        t.get("fill-rule") == "nonzero"
        for t in root.iter()
        if t.get("transform", "").startswith("translate")
        and "scale(" in t.get("transform")
    )
    geoms = {el.get("data-osm"): el for el in root.iter() if el.get("data-osm")}
    with rasterio.open(stem + ".png") as data:
        assert data.crs.to_epsg() == 32651 and data.shape == (H * 4, W * 4)
        assert tuple(data.bounds) == (X, Y - H, X + W, Y)
        for key, (match, _) in found.items():
            shape = geoms[render_ids.get(key, key)]
            if shape.get("cx"):
                p = Point(float(shape.get("cx")), float(shape.get("cy")))
            else:
                rings = [
                    [
                        tuple(map(float, pair.split(",")))
                        for pair in ring.rstrip("Z").split()
                    ]
                    for ring in shape.get("d").split("M")
                    if ring
                ]
                if key.startswith("w") and key not in corners:
                    p = Polygon(rings[1 if key == "w129624180" else 0]).centroid
                else:
                    p = min(
                        (Point(pt) for pt in rings[0]),
                        key=Point(match.x - X, Y - match.y).distance,
                    )
            assert Point(X + p.x, Y - p.y).distance(match) < 0.02, key
            row, col = data.index(match.x, match.y)
            assert Point(*data.xy(row, col)).distance(match) < 0.18, key


if __name__ == "__main__":
    points, found = measure()
    for stem in ["UP-Diliman", "UP-Diliman-base"]:
        verify(stem, found)
    for a in points:
        print(f"{a['point']}: {found[a['osm']][1]:.2f} m")
    errors = [err for _, err in found.values()]
    print(f"Median {median(errors):.2f} m. Largest {max(errors):.2f} m.")
    # Snapshot regression checks, not a threshold for inferring survey accuracy.
    assert len(errors) == 10 and sum(e < 2.5 for e in errors) == 9
    assert round(max(errors), 2) == 6.33 and round(median(errors), 2) == 1.38

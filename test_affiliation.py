"""Regression checks for the December snapshot and the offline building explorer."""

import csv
from collections import Counter
import json
from pathlib import Path
from xml.etree import ElementTree as ET

from playwright.sync_api import sync_playwright
from shapely import Point, STRtree, from_geojson

from affiliation import DUPLICATES, business, classes, classify, read_groups
from counts import expected
from facilities import read_table
from geography import Feature, read

N = expected()


def verify_palette():
    """Every category colour is a saturated, high-visibility hue, never a near-white or grey."""
    import colorsys
    import re

    seen = set()
    viewer = Path("site/index.html").read_text()
    for k, (_, _, hex_) in classes.items():
        r, g, b = (int(hex_[i : i + 2], 16) / 255 for i in (1, 3, 5))
        _, s, v = colorsys.rgb_to_hsv(r, g, b)
        assert s >= 0.6 and v >= 0.55, (k, hex_, s, v)
        assert hex_ not in seen, hex_
        seen.add(hex_)
        # The imagery viewer repeats the palette and must stay in step.
        assert re.search(rf'{k}: \["[^"]+", "{hex_}"\]', viewer), (k, hex_)


def verify_files():
    with Path("buildings.csv").open() as fp:
        rows = list(csv.DictReader(fp))
    records = {r["osm_id"]: r for r in rows}
    table = {r["osm_id"]: r for r in read_table("affiliations")}
    for k in table.keys() & records.keys():
        assert records[k]["category"] == table[k]["category"], k
    assert len(rows) == len(records) == N["footprints"]
    assert not DUPLICATES.keys() & records.keys()
    assert set(DUPLICATES.values()) <= records.keys()
    for key, cat in {
        "r1749295": "up",
        "w27261906": "up",
        "w97654153": "up",
        "w30605411": "up",
        "w37022557": "up",
        "w291275378": "up",
        "w27835917": "external",
        "w82480447": "external",
        "w416850639": "mixed",
        "w104749030": "mixed",
        "w28843790": "site",
        "w97654154": "unknown",
        "w542682576": "mixed",
        # Libunao Hall has a directory pin. The arcade it replaced is demolished.
        "w1303594736": "up",
        "w117041548": "site",
        "r11166376": "external",
        "w306779581": "external",
        "w258068902": "up",
        "w1304746092": "mixed",
        "w258071796": "external",
    }.items():
        # The evidence table decides for a building that has its own row.
        if key in table:
            cat = table[key]["category"]
        assert records[key]["category"] == cat, (
            f"{key} is {records[key]['category']}, but should be {cat}. "
            "The build no longer follows the evidence for it."
        )
    assert {r["category"] for r in rows} == classes.keys()
    assert Counter(r["category"] for r in rows) == N["categories"]
    for r in rows:
        if r["category"] == "up":
            assert r["match"] == "building" and "openstreetmap" not in r["source"]
        if r["match"] == "area":
            assert r["at_edge"] == "False" and float(r["inside_pct"]) >= 90
        assert r["basis"] and r["source"].startswith("https://")
    for stem in ["UP-Diliman", "UP-Diliman-base"]:
        root = ET.parse(stem + ".svg").getroot()
        paths = [e for e in root.iter() if e.get("data-use")]
        assert len(paths) == len(records)
        assert {e.get("data-osm"): e.get("data-use") for e in paths} == {
            k: r["category"] for k, r in records.items()
        }
        for e in paths:
            assert e.get("fill") == classes[e.get("data-use")][2]
    geo = json.loads(Path("buildings.geojson").read_text())
    assert len(geo["features"]) == len(records)
    for f in geo["features"]:
        r = records[f["id"]]
        assert f["properties"]["category"] == r["category"]
        g = from_geojson(json.dumps(f["geometry"]))
        assert (
            g.is_valid
            and g.distance(Point(float(r["longitude"]), float(r["latitude"]))) < 1e-6
        ), f["id"]
    verify_groups(records)
    verify_businesses(records)
    for key, name in {
        "w542682576": "Magno Hall · JoeMag’s",
        "w1303594736": "Atencio-Libunao Hall",
        "r11166376": "PARDEC Building · Commission on Human Rights",
        "w1160431731": "UP Resilience Institute Building",
        # OSM still names both Libunao blocks after the demolished arcade.
        "w117041548": "Atencio-Libunao Hall complex · east block",
    }.items():
        # The reviewed name replaces the map's, and follows later edits to the row.
        if key in table:
            name = table[key]["site_name"]
        assert records[key]["name"] == name, key
    print("Verified overlays, source coverage, categories and geometry.")


def verify_groups(records):
    """Reviewed groups cover exactly their listed buildings and skip every hold."""
    groups, members = read_groups()
    grouped = {k: r["reference"] for k, r in records.items() if r["match"] == "group"}
    with open("source/affiliations.tsv", newline="") as f:
        rules = {r["osm_id"]: r for r in csv.DictReader(f, delimiter="\t")}
    # A building with its own row must follow that row, not its group.
    own = members.keys() & rules.keys()
    assert all(records[k]["category"] == rules[k]["category"] for k in own)
    areas = {k for k in members if records[k]["match"] == "area"}
    assert grouped == {k: g for k, g in members.items() if k not in own | areas}
    features = [f for f in read() if f.geom.area > 0]
    # No member may overlap a mapped site of another class, even partly.
    keys = [f for f in features if f.id in grouped]
    tree = STRtree([f.geom for f in keys])
    for site in features:
        rule = rules.get(site.id)
        if site.tags.get("building") or not rule:
            continue
        for i in tree.query(site.geom, predicate="intersects"):
            if records[keys[i].id]["category"] == rule["category"]:
                continue
            shared = keys[i].geom.intersection(site.geom).area / keys[i].geom.area
            assert shared < 0.02, (keys[i].id, site.id, shared)
    # A mapped area added later takes over from the group without an error.
    place = next(f for f in features if f.id in grouped)
    area = Feature("w999999999999", {"landuse": "residential"}, place.geom.buffer(1))
    assert classify([*features, area])[place.id]["match"] == "area"
    for k, g in grouped.items():
        r = records[k]
        assert r["category"] == groups[g]["category"] and r["at_edge"] == "False", k
        assert r["name"] == r["osm_name"], f"{k}: an area name is not a building name"
    with open("source/settlements.tsv", newline="") as f:
        holds = {r["osm_id"]: r["hold"] for r in csv.DictReader(f, delimiter="\t")}
    held = {k for k, reason in holds.items() if reason}
    assert held == holds.keys() - members.keys()
    # Buildings that a blanket settlement rule would get wrong.
    for k in (
        "w800189343",  # beside Camp Karingal
        "w797793575",  # overlaps Camp Karingal
        "w537577795",  # inside the formal U.P. Bliss housing
        "w533361196",  # beside San Vicente Elementary School
        "w529409693",  # beside the Philippine Coconut Authority
        "w796876026",  # near the hydraulic research centre
        "w524809367",  # shed by the BAI compound
        "w531615708",  # UP Bonsai Garden shed
        "w532155410",
    ):
        # A row with new evidence for the building itself settles it.
        if records[k]["match"] == "building":
            continue
        assert k in held and records[k]["category"] == "unknown", k
    for k, group in {
        "w117163458": "aguinaldo",
        "w117163461": "aguinaldo",
        "w794285663": "village-b",
        "w794277595": "village-b-court",
        "w530228697": "amorsolo",
        "w261670136": "amorsolo",  # south frontage, still inside the estate
        "w798194155": "amorsolo-sbu",
    }.items():
        assert k in own | areas or grouped[k] == group, k
    # The plan's Village A block is housing. The settlement south of it is not.
    # The Pook Amorsolo blocks lie between Manansala and C.V. Francisco Streets.
    for site in ("w140796247", "w799346053", "w799346054", "w799346088",
                 "w799346089", "w799346090", "w799346091"):
        village = [r for r in records.values() if r["reference"] == site]
        assert village and all(r["category"] == "housing" for r in village), site


def verify_businesses(records):
    """A mapped business inside a footprint outranks an inherited area class."""
    assert business({"shop": "bakery"}) and business({"amenity": "cafe"})
    assert not business({"shop": "kiosk"}) and not business({"amenity": "bench"})
    assert business({"disused:amenity": "fast_food", "amenity": "restaurant"})
    assert not business({"disused:amenity": "fast_food"})
    assert not business({"disused": "yes", "amenity": "cafe"})
    assert not business({"shop": "kiosk", "amenity": "fast_food"})
    assert not business({"shop": "vacant", "amenity": "cafe"})
    assert business({"amenity": "pub"})
    assert business({"amenity": "recycling", "description": "junkshop"})
    assert not business({"amenity": "recycling"})
    assert business({"amenity": "fixme", "fixme:type": "Carinderia"})
    assert not business({"shop": "bakery", "abandoned": "yes"})
    assert not business({"shop": "closed"}) and not business({"craft": "vacant"})
    assert not business({"craft": "no"}) and not business({"tourism": "hostel"})
    features = {f.id: f for f in read()}
    # A building's own row is a decision about it, so only inherited classes count.
    keys = [
        k
        for k, r in records.items()
        if r["category"] in ("community", "housing") and r["match"] != "building"
    ]
    tree = STRtree([features[k].geom for k in keys])
    missed = {k for k in keys if business(features[k].tags)}
    for f in features.values():
        if f.id[0] == "n" and business(f.tags):
            missed |= {keys[i] for i in tree.query(f.geom, predicate="within")}
    # Each citation must point at a business in, or tagged on, its own footprint.
    for k, r in records.items():
        if "OSM maps a business inside" in r["basis"]:
            assert "openstreetmap.org/node/" in r["source"], k
            f = features["n" + r["source"].rsplit("/", 1)[1]]
            assert business(f.tags) and f.geom.within(features[k].geom), k
        elif "OSM tags this footprint or a point" in r["basis"]:
            f = features[r["source"].split("/")[-2][0] + r["source"].rsplit("/", 1)[1]]
            assert business(f.tags) and (f.id == k or f.geom.within(features[k].geom)), k
    # OSM sometimes draws a building twice. Each one may count only once.
    ids = list(records)
    shapes = [features[k].geom for k in ids]
    for i, j in STRtree(shapes).query(shapes, predicate="intersects").T:
        if i < j:
            shared = shapes[i].intersection(shapes[j]).area
            assert shared / max(shapes[i].area, shapes[j].area) < 0.9, (ids[i], ids[j])
    assert not missed, f"Add a mixed row for {sorted(missed)}"


def verify_browser():
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for w, h in [(1350, 890), (360, 760)]:
            p = b.new_page(viewport={"width": w, "height": h})
            errors = []
            p.on("pageerror", lambda e, sink=errors: sink.append(str(e)))
            p.goto(Path("buildings.html").resolve().as_uri())
            # With no hash the explorer opens on UP facilities, as the site home does.
            assert p.locator("[data-filter=up]").get_attribute("aria-pressed") == "true"
            assert p.locator("#buildings path:not(.dim)").count() == N["up_facilities"]
            assert p.locator('nav a[href="map-viewer.html"]').count() == 1
            assert p.evaluate("document.documentElement.scrollWidth") == w
            q = p.locator("#query")
            q.fill("Quezon Hall")
            q.press("Enter")
            assert "UP facility" in p.locator("#info").inner_text()
            p.locator("[data-filter=up]").click()
            assert p.locator("#buildings path:not(.dim)").count() == N["up_facilities"]
            q.fill("UP Town Center")
            q.press("Enter")
            assert "lease" in p.locator("#info").inner_text()
            q.fill("DiliMall")
            q.press("Enter")
            assert "no current building outline" in p.locator("#info").inner_text()
            q.fill("Main Library")
            q.press("Enter")
            assert "Gonzalez Hall" in p.locator("#info").inner_text()
            q.fill("no-such-building")
            assert p.locator("#count").inner_text().startswith("0 of")
            p.locator('[data-filter=""]').click()
            p.locator("#text").click()
            assert not p.locator("#names").is_visible()
            q.fill("w27261906")
            q.press("Enter")
            p.locator('#buildings path[data-osm="w27261906"]').click()
            assert "Quezon Hall" in p.locator("#info").inner_text()
            p.locator("#fit").click()
            assert p.locator("svg").get_attribute("viewBox") == "0 0 3650 3150"
            assert not errors, errors
            p.close()
        b.close()
    print("Verified desktop and mobile map interaction.")


if __name__ == "__main__":
    verify_palette()
    verify_files()
    verify_browser()

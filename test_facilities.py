"""Round-trip checks for the December campus facility edition."""

import csv
import json
import math
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

import ezdxf
import shapely as sh
from playwright.sync_api import sync_playwright

from facilities import read_table
from counts import expected
from geography import project

N = expected()


def check_data():
    rows = list(csv.DictReader(Path("facilities.csv").read_text().splitlines()))
    source = {
        f["id"]: f["geometry"]
        for f in json.loads(Path("buildings.geojson").read_text())["features"]
        if f["properties"]["category"] == "up"
    }
    result = json.loads(Path("facilities.geojson").read_text())["features"]
    props = {f["id"]: f["properties"] for f in result}
    assert len(source) == len(rows) == len(result) == len(props) == N["up_facilities"]
    assert {r["osm_id"] for r in rows} == source.keys() == props.keys()
    # Studies stay in their tables when a building stops being a facility.
    assert {k for k, r in props.items() if r["revit_study"]} == {
        "w40671090",
        "w117164671",
        "w28756784",
    } & props.keys()
    measured = [r for r in read_table("surveys") if r["osm_id"] in props]
    lidar = {r["osm_id"] for r in measured if r["field"] == "lidar_model_height"}
    assert not any(r["bim_file_verified"] for r in props.values())
    assert sum(bool(r["lidar_model_m"]) for r in props.values()) == len(lidar) > 0
    heights = {
        r["osm_id"]
        for stem in ("research", "surveys", "plans", "surfaces")
        for r in read_table(stem)
        if r["osm_id"] in props and r.get("field") in ("oca_height", "directory_height")
    }
    assert {k for k, r in props.items() if r["oca_height_m"]} == heights
    # Known details of studied buildings, while each is still listed as a facility.
    for k, holds in {
        "w102676442": lambda r: r["oca_height_m"] == "39.62" and r["annex_floor_m2"] is None,
        "w97654153": lambda r: r["oca_storeys"] is None,
        "w20283525": lambda r: r["storey_conflict"] and "Check plan extent" in r["review"],
        "w126381539": lambda r: r["annex_floor_m2"] is None,
        "w1160431731": lambda r: r["oca_storeys"] is None,
        "w27261906": lambda r: r["study_storeys"] == "5",
        "r1749294": lambda r: r["oca_storeys"] is None,
    }.items():
        assert k not in props or holds(props[k]), k
    # The renovation record's pin is a placeholder inside Palma Hall.
    vinzons = [e for e in read_table("oca") if e["osm_id"] == "w97654153"]
    assert [(e["scope"], e["pin_gap_m"]) for e in vinzons] == [("candidate", "377.0")]
    for entry in read_table("oca"):
        if entry["scope"] != "building" and entry["osm_id"] in props:
            assert props[entry["osm_id"]]["oca_storeys"] is None
    for r in props.values():
        assert r["annex_scope"] == "building" or (
            not r["annex_floor_m2"] and not r["annex_storeys"]
        )
    svg = ET.parse("facilities.svg")
    paths = svg.findall(".//{*}a/{*}path")
    assert {x.get("id") for x in paths} == source.keys() and len(paths) == N["up_facilities"]
    left, top, wide, high = map(float, svg.getroot().get("viewBox").split())
    for x in paths:
        for point in x.get("d").replace("M", " ").replace("L", " ").replace("Z", " ").split():
            e, n = map(float, point.split(","))
            assert left < e < left + wide and top < n < top + high, x.get("id")
    assert all(
        x.get("d").count("M")
        == props[x.get("id")]["parts"] + props[x.get("id")]["holes"]
        for x in paths
    )
    doc = ezdxf.readfile("facilities.dxf")
    assert doc.units == 6 and not doc.audit().has_errors
    vectors = defaultdict(list)
    for poly in doc.modelspace():
        assert poly.closed and poly.dxftype() == "LWPOLYLINE"
        vectors[poly.dxf.layer].append(poly.get_points("xy"))
    edges = defaultdict(list)
    for edge in csv.DictReader(Path("facility-edges.csv").read_text().splitlines()):
        edges[edge["osm_id"]].append(edge)
    assert sum(map(len, edges.values())) == N["facility_edges"]
    for f in result:
        k = f["id"]
        r = props[k]
        assert source[k] == f["geometry"]
        g = sh.transform(
            sh.geometry.shape(f["geometry"]), project.transform, interleaved=False
        )
        assert abs(g.area - r["footprint_m2"]) < 0.051
        assert abs(g.length - r["outer_m"] - r["inner_m"]) < 0.101
        assert abs(
            g.minimum_rotated_rectangle.area - r["long_m"] * r["short_m"]
        ) < 0.051 * (r["long_m"] + r["short_m"] + 1)
        assert r["long_m"] >= r["short_m"] > 0
        assert abs(
            sum(float(x["length_m"]) for x in edges[k]) - g.length
        ) < 0.0051 * len(edges[k])
        for p in sh.get_parts(g):
            for i, ring in enumerate([p.exterior, *p.interiors]):
                points = vectors[k + ("_VOID" if i else "_OUTER")].pop(0)
                assert len(points) == len(ring.coords) - 1
                assert all(math.dist(a, b) < 1e-6 for a, b in zip(points, ring.coords))
    assert not any(vectors.values())
    print(
        "All facility geometries, boundary lengths, CAD layers and evidence joins passed."
    )


def check_browser():
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for width in [1380, 768, 320]:
            p = browser.new_page(viewport={"width": width, "height": 845})
            errors = []
            p.on("pageerror", lambda e, sink=errors: sink.append(str(e)))
            p.goto(Path("facilities.html").resolve().as_uri() + "#w97654153")
            p.evaluate("document.fonts.ready")
            if width == 1380:
                for link in p.locator("header a[download]").all():
                    with p.expect_download(timeout=5000) as ev:
                        link.click()
                    dl = ev.value
                    assert (
                        dl.path().read_bytes()
                        == Path(dl.suggested_filename).read_bytes()
                    )
            assert "Vinzons" in p.title()
            p.locator("#overlay").click()
            assert p.locator("#traces").evaluate("e=>e.style.display") == "none"
            p.locator("#overlay").click()
            p.locator("details:has(#edges) summary").click()
            p.locator("#edges button").first.click()
            assert "edge 1" in p.locator("#reading").inner_text()
            p.locator("#filter").select_option("1")
            assert p.locator("#list a").count() == p.evaluate(
                "data.filter(d=>d.revit_study).length"
            )
            p.locator("#q").fill("unfindable")
            assert "No matching" in p.locator("h1").inner_text()
            p.locator("#reset").click()
            assert p.locator("#list a").count() == N["up_facilities"]
            p.locator("#q").fill("Campanile")
            if p.evaluate("data.some(d=>d.name.includes('Carillon'))"):
                assert "Carillon" in p.title()
            p.locator("#reset").click()
            if width == 320:
                p.locator("#mobile").select_option("w20283525")
            else:
                p.locator("#iw20283525").click()
            p.wait_for_function("selected==='w20283525'")
            broken = p.evaluate("""()=>data.filter(d=>{
                show(d.osm_id);
                return document.documentElement.scrollWidth>innerWidth ||
                document.querySelectorAll('#plan .pick').length!==d.rings.reduce((n,r)=>n+r.points.length,0) ||
                document.querySelector('h1').textContent!==d.name ||
                document.querySelector('#plan').outerHTML.includes('NaN')
            }).map(d=>d.name)""")
            assert not broken, broken
            p.goto(Path("buildings.html").resolve().as_uri() + "#up")
            assert p.locator("#buildings path:not(.dim)").count() == N["up_facilities"]
            p.evaluate("location.hash='w20283525'")
            p.locator('#info a[href="facilities.html#w20283525"]').click()
            p.wait_for_selector("#plan")
            assert "Gonzalez Hall" in p.title()
            assert not errors, errors
            print("All sheets, controls and map links passed at", width)
            p.close()
        browser.close()


if __name__ == "__main__":
    check_data()
    check_browser()

"""Facility sheets and 2D metric CAD linework, separate from survey evidence."""

import base64
import csv
import itertools
import json
import math
from collections import Counter, defaultdict
from html import escape
from pathlib import Path

import ezdxf
import osmium
import shapely as sh
from ezdxf import zoom

from geography import project
from roof_crops import window

ANNEX = "https://ovcpd.upd.edu.ph/wp-content/uploads/2026/04/UPD-LUDIP-Report-%E2%80%93-23-May-2023.pdf#page="
MODEL_FIELDS = {
    "revit",
    "interior_model",
    "structural_model",
    "routing_model",
    "point_cloud",
    "roof_area",
}


# Used until someone compares the building with the 2023 inventory.
UNCHECKED_ANNEX = {
    "page": "",
    "inventory_name": "",
    "year": "",
    "storeys": "",
    "floor_area_m2": "",
    "scope": "uncertain",
    "note": "Not yet compared with Annex 4, pp. 126–129.",
}


def model_query(name):
    """The public search for building models, in the form bim-search.tsv records."""
    name = name.replace('"', "")
    return (
        f'"{name}" "Diliman" ("Revit" OR "BIM" OR "IFC" OR "point cloud"'
        ' OR "3D model" OR "as-built plans")'
    )


def read_table(stem):
    with open(f"source/{stem}.tsv", newline="") as f:
        yield from csv.DictReader(f, delimiter="\t")


def write_csv(name, rows):
    with open(name + ".csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)


def bearing(a, b):
    return math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) % 360


def geometry(k, geom, doc, edges):
    box = list(geom.minimum_rotated_rectangle.exterior.coords)
    a, b = max(itertools.pairwise(box), key=lambda ab: math.dist(*ab))
    angle = bearing(a, b) % 180
    origin = geom.centroid
    u = math.sin(math.radians(angle))
    v = math.cos(math.radians(angle))
    rings = []
    for part, poly in enumerate(sh.get_parts(geom), 1):
        for hole, ring in enumerate([poly.exterior, *poly.interiors]):
            coords = list(ring.coords)
            layer = k + ("_VOID" if hole else "_OUTER")
            if layer not in doc.layers:
                doc.layers.add(layer, color=3 if hole else 1)
            doc.modelspace().add_lwpolyline(
                coords[:-1], close=True, dxfattribs={"layer": layer}
            )
            points = []
            for n, (a, b) in enumerate(itertools.pairwise(coords), 1):
                x, y = a[0] - origin.x, a[1] - origin.y
                points.append([x * u + y * v, x * v - y * u])
                edges.append(
                    {
                        "osm_id": k,
                        "part": part,
                        "ring": hole,
                        "edge": n,
                        "e1": a[0],
                        "n1": a[1],
                        "e2": b[0],
                        "n2": b[1],
                        "length_m": round(math.dist(a, b), 2),
                        "azimuth_deg": round(bearing(a, b), 2) % 360,
                    }
                )
            rings.append({"part": part, "hole": hole, "points": points})
    xs, ys = zip(*(p for r in rings for p in r["points"]))
    left, top = min(xs), min(ys)
    for r in rings:
        r["points"] = [[round(x - left, 5), round(y - top, 5)] for x, y in r["points"]]
    dimensions = {
        "long_m": round(max(xs) - left, 3),
        "short_m": round(max(ys) - top, 3),
        "axis_deg": round(angle, 3) % 180,
        "footprint_m2": round(geom.area, 3),
        "outer_m": round(sum(p.exterior.length for p in sh.get_parts(geom)), 3),
        "inner_m": round(
            sum(r.length for p in sh.get_parts(geom) for r in p.interiors), 3
        ),
        "parts": len(sh.get_parts(geom)),
        "holes": sum(bool(r["hole"]) for r in rings),
    }
    return dimensions, rings


def aerial(geom, row, layers):
    if not row:
        return None
    layer = layers[int(row["layer"])]
    left, top, span = window(geom)
    paths = []
    for poly in sh.get_parts(geom):
        for ring in [poly.exterior, *poly.interiors]:
            paths.append(
                [
                    [
                        round((x - left) * 700 / span, 2),
                        round((top - y) * 700 / span, 2),
                    ]
                    for x, y in ring.coords
                ]
            )
    pts = [list(map(int, p.split(","))) for p in row["picks"].split()]
    spans = [round(math.dist(a, b) * span / 700, 1) for a, b in itertools.pairwise(pts)]
    return {
        "author": layer["p"],
        "date": layer["d"],
        "url": layer["tif"],
        "paths": paths,
        "picks": pts,
        "spans": spans,
        "note": row["note"],
        "span": span,
    }


def facility_svg(feats):
    """North-up SVG shares the main map's metre grid and reference origin."""
    shapes = [
        sh.transform(
            sh.geometry.shape(f["geometry"]), project.transform, interleaved=False
        )
        for f in feats
    ]
    # The usual sheet, widened only when a facility lies outside it.
    e0, n0, e1, n1 = sh.total_bounds(shapes)
    left = min(1560, math.floor(e0 - 289300 - 20))
    top = min(0, math.floor(1622100 - n1 - 20))
    wide = max(3440, math.ceil(e1 - 289300 + 20)) - left
    high = max(2230, math.ceil(1622100 - n0 + 20)) - top
    page = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{wide}" height="{high}" viewBox="{left} {top} {wide} {high}" fill-rule="evenodd">',
        "<title>UP Diliman · Mapped facility footprints</title>",
        "<desc>EPSG 32651. Grid origin 289300 E, 1622100 N. Unverified OSM footprints. Select a building for source details.</desc>",
        "<style>a:hover path,a:focus path{fill:#d2812a} text{font-family:system-ui,sans-serif;fill:#143e35}</style>",
        '<g id="footprints" fill="#892940" stroke="#632237" stroke-width=".5">',
    ]
    for f, g in zip(feats, shapes):
        k = f["id"]
        path = "".join(
            "M"
            + "L".join(
                f"{e - 289300:.3f},{1622100 - n:.3f}" for e, n in ring.coords[:-1]
            )
            + "Z"
            for part in sh.get_parts(g)
            for ring in [part.exterior, *part.interiors]
        )
        page.append(
            f'<a href="facilities.html#{k}"><title>{escape(f["properties"]["name"])}</title><path id="{k}" d="{path}"/></a>'
        )
    page.extend(
        [
            '</g><g id="key" transform="translate(1650 104)">',
            '<text font-size="54" font-weight="700">UP Diliman</text><text y="54" font-size="31">Facility footprints · mapped estimates</text>',
            '<path d="M0 94v12h250v-12" fill="none" stroke="#143e35" stroke-width="4"/><text x="268" y="114" font-size="28">250 m</text></g>',
            '<g transform="translate(3320 112)"><text text-anchor="middle" font-size="34">N</text><path d="M0 14L-19 85L0 68L19 85Z" fill="#143e35"/></g>',
            '<text x="1650" y="2170" font-size="23">© OpenStreetMap contributors · openstreetmap.org/copyright · ODbL 1.0 · WGS 84 / UTM 51N · Grid north</text></svg>',
        ]
    )
    Path("facilities.svg").write_text("\n".join(page))


def build():
    geo = json.loads(Path("buildings.geojson").read_text())
    geo["features"] = [
        f for f in geo["features"] if f["properties"]["category"] == "up"
    ]
    keys = {f["id"] for f in geo["features"]}
    tags = {
        o.type_str() + str(o.id): dict(o.tags)
        for o in osmium.FileProcessor("source/diliman.osm.pbf")
        if o.type_str() + str(o.id) in keys
    }

    def index(stem):
        data = [r for r in read_table(stem) if r["osm_id"] in keys]
        result = {r["osm_id"]: r for r in data}
        assert len(result) == len(data), stem
        return result

    annex, search, roofs = map(index, ["annex", "bim-search", "roofs"])
    assert keys == tags.keys()
    # A new facility needs only its affiliations.tsv row. Say what is still unchecked.
    # Its reviewed name is a better search than a generic map name such as "Tambayan".
    names = {
        f["id"]: f["properties"]["site"] or f["properties"]["name"]
        for f in geo["features"]
    }
    searched = set(search)
    for k in sorted(keys):
        annex.setdefault(k, UNCHECKED_ANNEX | {"osm_id": k})
        search.setdefault(k, {"query": model_query(names[k] or k), "hits": "0"})
    bad = [k for k, r in search.items() if not r["hits"].strip().isdigit()]
    assert not bad, f"bim-search.tsv needs a whole-number hits count: {bad}"
    layers = json.loads(Path("layers.json").read_text())
    refs = defaultdict(list)
    directories = defaultdict(list)
    for r in read_table("oca"):
        if r["osm_id"] in keys:
            directories[r["osm_id"]].append(r)
    for stem in ["research", "surveys", "plans", "surfaces"]:
        for r in read_table(stem):
            if r["osm_id"] in keys:
                refs[r["osm_id"]].append(dict(r, kind=stem))
    doc = ezdxf.new("R2010", units=ezdxf.units.M)
    doc.header["$PROJECTNAME"] = (
        "UP Diliman | WGS84 UTM 51N | OSM contributors ODbL 1.0 | mapped extents only"
    )
    edges, records, sheets = [], [], []
    for f in geo["features"]:
        k = f["id"]
        p = f["properties"]
        geom = sh.transform(
            sh.geometry.shape(f["geometry"]), project.transform, interleaved=False
        )
        dims, rings = geometry(k, geom, doc, edges)
        air = aerial(geom, roofs.get(k), layers)
        a = annex[k]
        entries = directories[k]
        oc = next((x for x in entries if x["scope"] == "building"), {})
        assert not oc or len(entries) == 1
        obs = refs[k]
        values = {r["field"]: r["value"] for r in obs if r["field"] != "lead"}
        levels = tags[k].get("building:levels")
        whole = a["scope"] == "building"
        phase = a["scope"] in ("phase", "main block")
        comparable = oc.get("status") == "Usable"
        portal_count = oc.get("storeys") if comparable else None
        study_count = next(
            (x.get("comparison_storeys") for x in obs if x.get("comparison_storeys")),
            None,
        )
        uncertain_lidar = k in ("r71327", "w29252618", "w149993740", "w97654153")
        plan = next((x for x in obs if x.get("plan_long_m")), {})
        floors = {
            float(x)
            for x in (
                a["storeys"] if whole else None,
                portal_count,
                levels,
                values.get("storeys"),
                study_count if not uncertain_lidar else None,
            )
            if x
        }
        conflict = len(floors) > 1 or bool(
            floors and min(floors) < float(values.get("minimum_storeys", 0))
        )
        risks = []
        if k == "w567907639":
            risks.append("Project and opening counts differ")
        if conflict:
            risks.append(
                "Check partial storeys"
                if max(floors) - min(floors) == 0.5
                else "Storey counts disagree"
            )
        if phase:
            risks.append("Limited inventory scope")
        if portal_count == "1":
            risks.append("Verify one-storey entry")
        if oc and not oc["pin_gap_m"]:
            risks.append("Directory name only")
        if a["year"].isdigit() and any(
            o["year"].isdigit() and abs(int(o["year"]) - int(a["year"])) >= 5
            for o in entries
        ):
            risks.append("Check construction dates")
        if (
            plan
            and max(
                abs(dims[x + "_m"] - float(plan["plan_" + x + "_m"]))
                for x in ["long", "short"]
            )
            >= 3
        ):
            risks.append("Check plan extent")
        if floors and any(
            o["scope"] == "wing" and o["storeys"] and float(o["storeys"]) not in floors
            for o in entries
        ):
            risks.append("Wing count differs")
        if k == "r1749294":
            risks.append("Check building identity")
        if any(x["scope"] == "candidate" for x in entries):
            risks.append("Check directory match")
        if any(x["scope"] == "wing" for x in entries):
            risks.append("Multiple directory records")
        if any(x["status"] != "Usable" for x in entries):
            risks.append("Check building status")
        if "times footprint" in a["note"] or k in ("w661333185", "w794603298"):
            risks.append("Check floor area scope")
        if k in ("w97654153", "r1749293"):
            risks.append("Roof offset")
        if uncertain_lidar:
            risks.append("Check LiDAR match")
        model = "revit" in values
        types = sorted(MODEL_FIELDS & values.keys())
        study = bool(types)
        evidence = " / ".join(
            {
                "roof_area": "Civil 3D surfaces",
                "routing_model": "SketchUp routing model",
                "revit": "Revit energy study",
                "point_cloud": "SLAM scan study",
                "structural_model": "SAP2000 structural model",
                "interior_model": "Partial interior model",
            }[x]
            for x in types
        )
        if not evidence:
            evidence = (
                "Campus LiDAR study"
                if "lidar_model_height" in values
                else "No specific model verified"
            )
        a["url"] = (
            ANNEX + a["page"] if a["page"] else "https://ovcpd.upd.edu.ph/plans-maps/"
        )
        row = dict(
            osm_id=k,
            name=p["name"],
            **{
                key: round(value, 1) if isinstance(value, float) else value
                for key, value in dims.items()
            },
            geometry_source="OSM mapped envelope, unverified",
            plan_estimate_long_m=plan.get("plan_long_m"),
            plan_estimate_short_m=plan.get("plan_short_m"),
            plan_scope=plan.get("note"),
            osm_levels=levels,
            osm_height_m=tags[k].get("height"),
            oca_storeys=portal_count or None,
            oca_status=oc.get("status"),
            oca_pin_gap_m=oc.get("pin_gap_m") or None,
            oca_year=oc.get("year"),
            study_storeys=study_count,
            height_source_independence="Unknown",
            model_evidence=evidence,
            annex_storeys=(a["storeys"] or None) if whole else None,
            annex_floor_m2=(a["floor_area_m2"] or None) if whole else None,
            oca_height_m=values.get("oca_height") or values.get("directory_height"),
            lidar_model_m=values.get("lidar_model_height"),
            study=study,
            revit_study=model,
            bim_file_verified=False,
            storey_conflict=conflict,
            review=" / ".join(risks),
            oca_name=oc.get("name"),
            oca_ref=oc.get("reference"),
            oca_url=oc.get("source"),
            annex_scope=a["scope"],
            annex_url=a["url"],
            osm_url=p["osm"],
            image_date=air["date"] if air else None,
            roof_spans_m=" / ".join(map(str, air["spans"])) if air else "",
            research_urls=" | ".join(dict.fromkeys(r["source"] for r in obs)),
            query=search[k]["query"],
        )
        records.append(row)
        f["properties"] = row
        sheets.append(
            dict(
                **(row | dims),
                annex=a,
                oca=entries,
                refs=obs,
                rings=rings,
                air=air,
                site=p["site"],
                basis=p["basis"],
                source=p["source"],
                searched=k in searched,
            )
        )
    facility_svg(geo["features"])
    zoom.extents(doc.modelspace())
    doc.saveas("facilities.dxf")
    write_csv("facilities", records)
    write_csv("facility-edges", edges)
    for name in ["facilities.geojson", "facilities.html"]:
        content = json.dumps(
            geo if name.endswith("json") else sheets,
            ensure_ascii=False,
            separators=(",", ":"),
        )
        if name.endswith("html"):
            # Chromium can open local CAD/GIS files as text despite a download attribute.
            downloads = {
                name: base64.b64encode(Path(name).read_bytes()).decode("ascii")
                for name in ("facilities.geojson", "facilities.dxf")
            }
            content = (
                Path("facilities.template.html")
                .read_text()
                .replace("ATLAS_LOCAL_DOWNLOADS", json.dumps(downloads))
                .replace("ATLAS_COUNT", str(len(records)))
                .replace("ATLAS_SHEET_DATA", content.replace("<", "\\u003c"))
            )
        Path(name).write_text(content)
    print(
        len(records),
        "footprints",
        len(edges),
        "edges",
        Counter(
            k
            for r in records
            for k, v in r.items()
            if v
            and k
            in (
                "oca_name",
                "oca_storeys",
                "study",
                "storey_conflict",
                "review",
                "lidar_model_m",
                "image_date",
                "revit_study",
                "annex_storeys",
                "annex_floor_m2",
            )
        ),
    )


if __name__ == "__main__":
    build()

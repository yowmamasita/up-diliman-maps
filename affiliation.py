"""Classify mapped use separately from position within the OSM university outline."""

import csv
import json
from collections import Counter
from pathlib import Path

import shapely as sh

from geography import inverse
from terrain import X, Y

# Full descriptions, map key and symbol colours are shared by all exports.
# High-visibility hues, checked for colour-blind separation; site/index.html repeats them.
classes = {
    "up": ("UP facility", "UP facility", "#9e2649"),
    "site": ("Likely UP or on a UP unit site", "Likely UP", "#00a651"),
    "housing": ("UP housing area", "UP housing area", "#4b1b9e"),
    "external": ("Other institution", "Other institution", "#1ea7ff"),
    "mixed": ("Commercial or shared use", "Shop / shared", "#ffd400"),
    "community": ("Community or residential context", "Community", "#f06400"),
    "unknown": ("Unresolved", "Unresolved", "#ff4fd8"),
}


def osm_url(key):
    return (
        "https://www.openstreetmap.org/"
        + {"r": "relation", "w": "way", "n": "node"}[key[0]]
        + "/"
        + key[1:]
    )


# Use the reviewed name where the original is outdated or a tenancy.
# Keep the raw OSM name in the register for reconciliation.
REVIEWED_NAMES = {
    "w1318092034",
    "w1160431730",
    "w128739161",
    "w798231769",
    "w28843790",
    "w97654154",
    "w98309747",
    "w796842174",
    "w117041563",
    "w117041569",
    "w126483902",
    "w794332117",
    "w98329821",
    "w678573685",
    "w97654146",
    "w97654131",
    "w97654144",
    "w499040277",
    "w46918499",
    "w1419952516",
    "w183246492",
    "w542682576",
    "w1303594736",
    "w117041548",
    "w126381534",
    "w1103969458",
    "w1160431731",
    "w183246490",
    "w531365576",
}

# Buildings that OSM draws twice. The key is dropped and the value kept.
DUPLICATES = {
    "w97654142": "r1749295",
    "w259008464": "w1241359167",
    "w259008468": "w1241360569",
    "w259008470": "w1241362193",
    "w290917923": "w1241360740",
    "w306779676": "w1241361263",
    "w306779696": "w1241360646",
    "w306786054": "w1241358993",
}

# Business tags that make a footprint shared use when they lie inside it.
# Freestanding kiosks and vacant shops do not describe the building.
# Boarding houses tagged as hostels stay residential.
BUSINESS_AMENITIES = {
    "bank",
    "bar",
    "cafe",
    "clinic",
    "dentist",
    "doctors",
    "fast_food",
    "food_court",
    "internet_cafe",
    "karaoke_box",
    "marketplace",
    "pharmacy",
    "pub",
    "restaurant",
    "veterinary",
}


def business(tags):
    # Prefixed history such as disused:amenity says nothing about current use.
    if tags.get("shop") in {"vacant", "closed", "kiosk"}:
        return False
    if "yes" in (tags.get("disused"), tags.get("abandoned")):
        return False
    return (
        tags.get("shop", "no") != "no"
        or tags.get("amenity") in BUSINESS_AMENITIES
        or tags.get("craft", "no") not in {"no", "vacant"}
        or tags.get("healthcare") == "birthing_centre"
        or tags.get("fixme:type", "").lower() == "carinderia"
        or (tags.get("amenity"), tags.get("description")) == ("recycling", "junkshop")
        or tags.get("leisure") == "fitness_centre"
        or tags.get("office") in {"company", "coworking", "insurance"}
    )


def read_groups():
    """Reviewed areas that OSM has no polygon for, listed building by building."""
    with Path("source/groups.tsv").open() as fp:
        groups = {r["group"]: r for r in csv.DictReader(fp, delimiter="\t")}
    with Path("source/group-members.tsv").open() as fp:
        rows = list(csv.DictReader(fp, delimiter="\t"))
    members = {r["osm_id"]: r["group"] for r in rows}
    assert len(members) == len(rows) and set(members.values()) == groups.keys()
    # A group describes an area, so it can never confirm a UP facility.
    assert {g["category"] for g in groups.values()} <= {"community", "housing"}
    return groups, members


def classify(fs):
    polys = {f.id: f for f in fs if f.geom.area > 0}
    outline = polys["r20670730"].geom
    sh.prepare(outline)
    with Path("source/affiliations.tsv").open() as fp:
        rules = list(csv.DictReader(fp, delimiter="\t"))
    byid = {r["osm_id"]: r for r in rules}
    assert len(byid) == len(rules) and byid.keys() <= polys.keys()
    groups, members = read_groups()
    assert members.keys() <= polys.keys()
    areas = []
    for key, f in polys.items():
        if f.tags.get("building") or not outline.intersects(f.geom):
            continue
        if key in byid:
            assert byid[key]["category"] != "up", key
            areas.append(f)
        elif f.tags.get("landuse") == "residential":
            byid[key] = {
                "category": "community",
                "site_name": f.name or "Mapped residential area",
                "source": "osm",
                "basis": "Residential land use only. No individual facility or operator identified.",
            }
            areas.append(f)
    tree = sh.STRtree([a.geom for a in areas])
    results = {}
    for f in polys.values():
        g = f.geom
        b = f.tags.get("building")
        if not b or b == "no" or not outline.intersects(g):
            continue
        share = 1 if outline.covers(g) else g.intersection(outline).area / g.area
        if f.id in DUPLICATES:
            kept = polys[DUPLICATES[f.id]].geom
            assert g.intersection(kept).area / max(g.area, kept.area) > 0.90, f.id
            continue
        key = f.id
        row = byid.get(key)
        method = "building"
        if row is None:
            method = "unmatched"
            candidates = []
            if share >= 0.90:
                for i in tree.query(g):
                    a = areas[i]
                    if a.geom.intersection(g).area / g.area >= 0.90:
                        candidates.append(a)
            uses = {byid[a.id]["category"] for a in candidates} - {"community"}
            if len(uses) > 1:
                method = "conflict"
                row = {
                    "category": "unknown",
                    "site_name": "Overlapping sites",
                    "source": "osm",
                    "basis": "Conflicting sites: "
                    + ", ".join(a.id for a in candidates),
                }
            elif candidates:
                a = min(
                    candidates,
                    key=lambda a: (
                        byid[a.id]["category"] == "community",
                        a.geom.area,
                        a.id,
                    ),
                )
                row = byid[a.id]
                method = "area"
                key = a.id
            # A building row or a mapped area wins over a group.
            if row is None and f.id in members:
                assert share >= 0.90, f.id
                method = "group"
                row = groups[members[f.id]]
            if row is None and b in {"house", "terrace", "detached"} and share >= 0.9:
                method = "form"
                row = {
                    "category": "community",
                    "site_name": "Mapped residential structure",
                    "source": "osm",
                    "basis": f"OSM building={b} indicates residential form. Current use, occupant and university affiliation remain unverified.",
                }
            if row is None:
                row = {
                    "category": "unknown",
                    "site_name": "",
                    "source": "osm",
                    "basis": "Crosses or touches the OSM university line. No direct facility match."
                    if share < 0.90
                    else "No specific building match or qualifying mapped site.",
                }
        cat = row["category"]

        source = row["source"] if row["source"] != "osm" else osm_url(key)
        name = f.name or (row["site_name"] if method == "building" else "")
        if f.id in REVIEWED_NAMES:
            name = row["site_name"]
        c = g.representative_point()
        lon, lat = inverse.transform(X + c.x, Y - c.y)
        results[f.id] = {
            "osm_id": f.id,
            "name": name,
            "osm_name": f.name,
            "category": cat,
            "classification": classes[cat][0],
            "match": method,
            "reference": members[f.id] if method == "group" else key,
            "linked_osm": osm_url(key),
            "site": row["site_name"],
            "basis": row["basis"],
            "source": source,
            "osm": osm_url(f.id),
            "at_edge": share < 0.90,
            "inside_pct": round(share * 100, 2),
            "area_m2": round(g.area, 2),
            "longitude": round(lon, 7),
            "latitude": round(lat, 7),
        }
    print(Counter(r["category"] for r in results.values()))
    return results


def export(records, places, content, names):
    from shapely import to_geojson, transform
    from shapely.affinity import affine_transform

    from drawing import svg
    from lettering import show_labels
    from terrain import H, W

    def geo(f):
        utm = affine_transform(f.geom, [1, 0, 0, -1, X, Y])
        return json.loads(
            to_geojson(transform(utm, inverse.transform, interleaved=False))
        )

    with open("buildings.csv", "w") as fp:
        writer = csv.DictWriter(fp, fieldnames=next(iter(records.values())).keys())
        writer.writeheader()
        writer.writerows(records.values())
    collection = {
        "type": "FeatureCollection",
        "attribution": "© OpenStreetMap contributors, ODbL 1.0. https://www.openstreetmap.org/copyright",
        "features": [
            {"type": "Feature", "id": k, "properties": r, "geometry": geo(places[k])}
            for k, r in records.items()
        ],
    }
    Path("buildings.geojson").write_text(
        json.dumps(collection, ensure_ascii=False, separators=(",", ":"))
    )
    # Store source notes once, even when hundreds of footprints share a site.
    notes = {}
    rows = []
    for k, r in records.items():
        ref = (
            r["reference"]
            if r["match"] != "unmatched"
            else ("edge" if r["at_edge"] else "none")
        )
        notes[ref] = [
            r["site"],
            r["basis"],
            r["source"] if r["match"] != "unmatched" else "",
        ]
        rows.append(
            [
                k,
                r["name"],
                r["category"],
                r["match"],
                ref,
                r["inside_pct"],
                r["area_m2"],
            ]
        )
    data = json.dumps(
        [classes, notes, rows], ensure_ascii=False, separators=(",", ":")
    ).replace("<", "\\u003c")
    html = (
        Path("explorer.template.html")
        .read_text()
        .replace("/*RECORDS*/", data)
        .replace("<!--PLAN-->", svg(W, H, [content, show_labels(names)]))
    )
    Path("buildings.html").write_text(html)
    # The imagery viewer reads buildings.geojson and layers.json from beside it.
    Path("map-viewer.html").write_text(Path("site/index.html").read_text())

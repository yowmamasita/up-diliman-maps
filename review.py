"""Audit changes against the first classification. Geography helps prioritize review only."""

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

import osmium
import shapely as sh

from affiliation import classes, osm_url
from facilities import read_table, write_csv
from geography import project, read


def barangays():
    # Relations intersecting the reviewed footprints in the matching Geofabrik snapshot.
    ids = {1368817, 1368818, 149047, 1553814, 401155, 401157}
    factory = osmium.geom.WKBFactory()
    for f in (
        osmium.FileProcessor("source/barangays.osm.pbf")
        .with_locations()
        .with_areas()
        .with_filter(osmium.filter.EntityFilter(osmium.osm.AREA))
    ):
        if f.from_way() or f.orig_id() not in ids:
            continue
        shape = sh.from_wkb(factory.create_multipolygon(f))
        yield (
            "r" + str(f.orig_id()),
            f.tags["name"],
            sh.transform(shape, project.transform, interleaved=False),
        )
        ids.remove(f.orig_id())
    assert not ids


def build():
    old = {r["osm_id"]: r for r in read_table("review-baseline")}
    rows = {
        r["osm_id"]: r
        for r in csv.DictReader(Path("buildings.csv").read_text().splitlines())
    }
    # Provisional or reopened buildings outside the first review need a record too.
    for k, r in rows.items():
        if r["category"] in ("unknown", "site") and k not in old:
            old[k] = {"osm_id": k, "category": "", "name": ""}
    polys = {f.id: f for f in read() if f.id in old and f.geom.area}
    assert old.keys() == polys.keys()
    # Only current facilities have a sheet in the atlas.
    directory = {
        r["source"]: r["osm_id"]
        for r in read_table("oca")
        if rows[r["osm_id"]]["category"] == "up"
    }
    # Second-pass findings that were not applied stay visible as leads.
    leads = {
        r["osm_id"]: r
        for r in read_table("queue-review")
        if r["applied"] == "no"
    }
    pins = defaultdict(list)
    for pin in read_table("review-pins"):
        k = pin["osm_id"]
        point = sh.Point(
            project.transform(float(pin["longitude"]), float(pin["latitude"]))
        )
        assert polys[k].geom.covers(point), k
        pins[k].append(pin)
    locations = defaultdict(list)
    keys = list(polys)
    shapes = [polys[k].geom for k in keys]
    tree = sh.STRtree(shapes)
    for ref, area, g in barangays():
        for i in tree.query(g, predicate="intersects"):
            if g.intersection(shapes[i]).area >= 0.9 * shapes[i].area:
                locations[keys[i]].append((ref, area))
    report = []
    for k, before in old.items():
        now = rows[k]
        f = polys[k]
        admin, place = locations[k][0] if len(locations[k]) == 1 else ("", "")
        x, y = f.geom.centroid.coords[0]
        cell = f"{int(x // 250) * 250} E · {int(y // 250) * 250} N"
        current = now["category"]
        lead = leads.get(k) if current == "unknown" else None
        if lead and lead["basis"] in now["basis"]:
            lead = None
        if current == "unknown":
            state = (
                "Conflict or lead"
                if now["match"] == "building"
                else "Boundary check"
                if now["at_edge"] == "True"
                else "Conflict or lead"
                if lead and (lead["finding"] != "unknown" or lead["source"])
                else "Unidentified"
            )
        elif current == "up":
            state = "New UP match" if before["category"] != "up" else "Corrected record"
        elif current == "site":
            state = "Provisional"
        else:
            state = "Context identified"
        if current == "unknown" and k in {"w97654154", "w82899354"}:
            state = "Status unresolved"
        flags = []
        if len(pins[k]) > 1:
            flags.append("Multiple directory pins")
        for pin in pins[k]:
            if pin["status"] == "Demolished":
                flags.append("Directory marks this structure demolished")
            if pin["status"] == "Under Construction":
                flags.append("Directory lists construction")
            mapped = directory.get(pin["source"])
            if mapped and mapped != k:
                flags.append(
                    pin["record"] + " is linked to " + mapped + " in the atlas"
                )
        report.append(
            {
                "osm_id": k,
                "previous": before["category"],
                "category": current,
                "state": state,
                "name": now["name"],
                "previous_name": before["name"],
                "osm_name": now["osm_name"],
                "site": now["site"],
                "building_tag": f.tags.get("building", ""),
                "area_m2": float(now["area_m2"]),
                "inside_pct": float(now["inside_pct"]),
                "barangay": place,
                "barangay_link": osm_url(admin) if admin else "",
                "grid": cell,
                "match": now["match"],
                "basis": now["basis"]
                + (
                    f" Research lead, not applied ({lead['finding']}, {lead['confidence'] or 'unrated'} confidence): {lead['basis']}"
                    if lead
                    else ""
                ),
                # A researched lead's evidence replaces the generic OSM link.
                "source": lead["source"]
                if lead and lead["source"] and now["source"] == now["osm"]
                else now["source"],
                "osm": now["osm"],
                "pin_flags": " · ".join(flags),
                "oca_records": " | ".join(p["record"] for p in pins[k]),
                "oca_links": " | ".join(p["source"] for p in pins[k]),
                "latitude": now["latitude"],
                "longitude": now["longitude"],
            }
        )
    report.sort(key=lambda r: -r["area_m2"])
    write_csv("building-review", report)
    write_csv("unresolved", [r for r in report if r["category"] == "unknown"])
    print(Counter(r["state"] for r in report))
    print(
        Counter(r["grid"] for r in report if r["category"] == "unknown").most_common(5)
    )
    data = json.dumps(
        [list(report[0]), [list(r.values()) for r in report], classes],
        ensure_ascii=False,
        separators=(",", ":"),
    ).replace("<", "\\u003c")
    Path("review.html").write_text(
        Path("review.template.html").read_text().replace("REVIEW_DATA", data)
    )


if __name__ == "__main__":
    build()

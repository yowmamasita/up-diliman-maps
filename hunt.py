"""Build hunt.html, the field-visit game, from source/hunt.tsv and the built register."""

import csv
import json
import re
from pathlib import Path

FIELDS = "code osm_id start title question hint found_by found_on".split()
RESIDENTIAL = {"community", "housing"}


def caches():
    with Path("source/hunt.tsv").open(newline="") as fp:
        rows = list(csv.DictReader(fp, delimiter="\t"))
    assert rows and list(rows[0]) == FIELDS, "source/hunt.tsv: unexpected columns"
    for key in ("code", "osm_id"):
        assert len({r[key] for r in rows}) == len(rows), f"hunt.tsv repeats a {key}"
    for r in rows:
        assert re.fullmatch(r"UPD-\d{2,}", r["code"]), r["code"]
        assert r["title"] and r["question"], r["code"]
        assert r["start"] in {"", "y"}, r["code"]
    return rows


def is_solved(category, found_on):
    """Evidence solves a cache. A likely-UP building stays open until it is confirmed or a find is credited."""
    return category != "unknown" and (category != "site" or bool(found_on))


def build():
    data = json.loads(Path("buildings.geojson").read_text())
    buildings = {f["id"]: f for f in data["features"]}
    out = []
    for r in caches():
        f = buildings.get(r["osm_id"])
        if f is None:
            # An OSM refresh can drop an outline. The hunt goes on without it.
            print("Hunt: no footprint for", r["code"], r["osm_id"])
            continue
        p = f["properties"]
        if p["category"] in RESIDENTIAL:
            # Never send visitors to a place that turned out to be homes.
            print("Hunt: residential, left out", r["code"], r["osm_id"])
            continue
        solved = is_solved(p["category"], r["found_on"])
        out.append(
            {
                "code": r["code"],
                "id": r["osm_id"],
                "start": r["start"] == "y",
                "title": r["title"],
                "question": r["question"],
                "hint": r["hint"],
                "by": r["found_by"],
                "on": r["found_on"],
                "area": round(p["area_m2"]),
                "lat": p["latitude"],
                "lon": p["longitude"],
                "solved": solved,
                "answer": (p["name"] or p["classification"]) if solved else "",
                "shape": f["geometry"],
            }
        )
    text = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
    Path("hunt.html").write_text(
        Path("hunt.template.html")
        .read_text()
        .replace("/*CACHES*/", text.replace("<", "\\u003c"))
    )


if __name__ == "__main__":
    build()

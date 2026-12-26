"""Run from the project directory. Regenerates all rendered files."""

from pathlib import Path

import shapely as sh

from affiliation import classify, export
from drawing import rect, svg
from facilities import build as facility_sheets
from geography import read
from hunt import build as building_hunt
from lettering import cartouche, labels, show_labels
from publish import geographic_png, pdf, png, windows
from review import build as building_review
from terrain import H, W, X, Y, draw, local
from typeface import line


def build():
    fs = list(local(read()))
    records = classify(fs)
    content, roads = draw(fs, records)
    places = {f.id: f for f in fs if f.geom.geom_type == "Point" or f.geom.area}
    coverage = sh.union_all(
        [sh.box(x, y, x + w, y + w * 0.62) for _, x, y, w in windows]
    )
    assert coverage.covers(places["r20670730"].geom), "Incomplete detail sheets"
    names = labels(places, roads)
    export(records, places, content, names)
    facility_sheets()
    building_review()
    building_hunt()
    credit = "© OpenStreetMap contributors   ·   openstreetmap.org/copyright"
    base = svg(
        W,
        H,
        [
            content,
            rect(0, H - 41, 780, 41, "#fbfaf3"),
            line(credit, 13, H - 13, 24, 600, "#153d39", "start"),
        ],
    )
    master = svg(W, H, [content, show_labels(names), cartouche()])
    Path("UP-Diliman-base.svg").write_text(base)
    Path("UP-Diliman.svg").write_text(master)
    png(master, "preview.png", 1825)
    overview = svg(W, H, [content, show_labels(names, minimum=20), cartouche()])
    pdf(overview, content, names, "UP-Diliman.pdf")
    geographic_png(master, "UP-Diliman", X, Y, W)
    geographic_png(base, "UP-Diliman-base", X, Y, W)


if __name__ == "__main__":
    build()

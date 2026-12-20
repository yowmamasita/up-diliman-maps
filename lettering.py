"""Place geographic labels at their feature, road labels along real tangents."""

from datetime import datetime
from math import atan2, degrees
from pathlib import Path

import shapely as sh
from shapely.affinity import rotate

from drawing import group, rect
from terrain import H, W, gold, grass, ink, paper, walk, water, wine, wood
from typeface import line, width

# Desired location on the road, type size, and optional short form
street_labels = [
    ("University Avenue", 1820, 1052, 23),
    ("Commonwealth Avenue", 1650, 696, 24),
    ("Katipunan Avenue", 3311, 1160, 21),
    ("Carlos P. Garcia Avenue", 1683, 1510, 18),
    ("Carlos P. Garcia Avenue", 2740, 1903, 17),
    ("Magsaysay Avenue", 2570, 754, 15),
    ("Osmeña Avenue", 2730, 920, 14),
    ("M. Roxas Avenue", 2620, 1168, 14),
    ("Emilio Jacinto Street", 2020, 915, 15, "E. Jacinto St"),
    ("A. Roces Sr. Avenue", 2696, 565, 14, "A. Roces Sr. Ave"),
    ("Arboretum Road", 650, 313, 16),
    ("Quirino Avenue", 2840, 1330, 13),
    ("Velasquez Street", 2719, 1730, 12, "Velasquez St"),
    ("Ylanan Street", 2292, 555, 13, "Ylanan St"),
    ("E. de los Reyes Street", 2230, 1550, 13, "E. de los Reyes St"),
    ("E. de los Santos Street", 2438, 1518, 12, "E. de los Santos St"),
    ("F. Agoncillo Street", 3020, 685, 12, "F. Agoncillo St"),
    ("Juan Luna Street", 2825, 191, 14, "Juan Luna St"),
    ("C. V. Francisco Street", 2338, 2050, 14, "C. V. Francisco St"),
    ("Botocan Road", 2400, 2774, 16),
    ("Gomburza Street", 3047, 244, 12, "Gomburza St"),
    ("Naga Street", 479, 540, 14, "Naga St"),
    ("M. Viola Street", 2612, 397, 12, "M. Viola St"),
    ("Aguinaldo Street", 2720, 2100, 13, "Aguinaldo St"),
    ("Balagtas Street", 2525, 424, 13, "Balagtas St"),
    ("Dagohoy Street", 3287, 638, 12, "Dagohoy St"),
    ("Kabalitang Street", 1923, 2350, 14, "Kabalitang St"),
    ("A. Maria Regidor Street", 3249, 1662, 12, "A. Regidor St"),
]


def labels(places, roads):
    output = []
    ob = places["n2672529858"].geom
    boxes = [ob.buffer(7)]

    def place(s, x, y, size, weight, color, angle=0, tracking=0, road=False):
        rows = s.split("/")
        w = max(width(txt, size, weight, tracking) for txt in rows)
        h = size * (len(rows) - 0.04)
        box = rotate(
            sh.box(x - w / 2 - 2, y - h / 2 - 1.6, x + w / 2 + 2, y + h / 2 + 1.6),
            angle,
        )
        if any(b.intersects(box) for b in boxes):
            return False
        boxes.append(box)
        body = "".join(
            line(
                txt,
                0,
                size * (0.31 + i - (len(rows) - 1) / 2),
                size,
                weight,
                color,
                tracking=tracking,
                halo=size * (0.28 if road else 0.22),
            )
            for i, txt in enumerate(rows)
        )
        output.append(
            (
                box.bounds,
                size,
                f'<g transform="translate({x:.2f} {y:.2f}) rotate({angle:.2f})">{body}</g>',
            )
        )
        return True

    def street(st, x, y, size, short=None):
        if not roads.get(st):
            raise ValueError(f"No road geometry for {st}")
        target = sh.Point(x, y)
        geom = min(
            sh.get_parts(sh.line_merge(sh.union_all(roads[st]))), key=target.distance
        )
        d = geom.project(target)
        a, b = [geom.interpolate(max(0, d + dx)) for dx in [-32, 32]]
        angle = (degrees(atan2(b.y - a.y, b.x - a.x)) + 90) % 180 - 90
        q = geom.interpolate(d)
        if not place(
            (short or st).upper(),
            q.x,
            q.y,
            size,
            700,
            "#654830",
            angle,
            size * 0.075,
            True,
        ):
            raise ValueError(f"Street collision: {st}")

    for args in street_labels[:8]:
        street(*args)
    for row in Path("labels.txt").read_text().splitlines():
        if not row or row[0] == "#":
            continue
        key, s, opts = row.split("|")
        size, dx, dy = ([float(v) for v in opts.split(",")] + [0, 0])[:3]
        center = places[key].geom.centroid
        x, y = center.x + dx, center.y + dy
        big = size >= 20
        color = (
            wine
            if key
            in {
                "w27261906",
                "r19435339",
                "w1332806907",
                "w20283525",
                "w102676442",
                "w29252614",
                "n2672529858",
                "w69033169",
            }
            else ink
        )
        if key == "w29251440":
            color = "#125f78"
        for delta in [0, -0.55, 0.55, -1, 1]:
            if place(
                s,
                x,
                y + size * delta,
                size,
                750 if big else 680,
                color,
                tracking=size * 0.066 if big else 0,
            ):
                break
        else:
            raise ValueError(f"Name collision: {s}")
    for args in street_labels[8:]:
        street(*args)
    print(len(output), "labels")
    output.append(
        (
            ob.buffer(7).bounds,
            0,
            f'<circle cx="{ob.x}" cy="{ob.y}" r="5.5" fill="{wine}" stroke="{paper}" stroke-width="2.1"/>',
        )
    )
    return output


def show_labels(output, window=(0, 0, W, H), minimum=0):
    x, y, r, b = window
    return group(
        "names",
        (
            s
            for (l, t, right, bottom), size, s in output
            if size >= minimum and x <= l and y <= t and r >= right and b >= bottom
        ),
    )


def cartouche():
    from affiliation import classes

    # Southwest of the campus, over muted context.
    x, y = 120, 1750
    a = [
        rect(x, y, 1390, 1230, paper),
        rect(x, y, 1390, 10, wine),
        rect(x, y, 182, 10, gold),
    ]

    def text(s, dx, dy, size, weight=600, c=ink, track=0, align="start"):
        a.append(line(s, x + dx, y + dy, size, weight, c, align, track))

    text("UNIVERSITY OF THE PHILIPPINES", 75, 130, 38, 680, ink, 5.1)
    text("UP Diliman", 62, 361, 240, 790, wine, -7)
    text("Building use    /    Quezon City, Philippines", 76, 458, 53, 530)
    a.append(rect(x + 76, y + 530, 1238, 2, "#bfc9bb"))
    items = [(v[1], v[2]) for v in classes.values()] + [
        ("Woodland", wood),
        ("Green space", grass),
        ("Water", water),
        ("Footpaths", walk),
        ("OSM outline", wine),
    ]
    for i, (name, fill) in enumerate(items):
        dx = 76 + (i % 3) * 426
        dy = 620 + (i // 3) * 77
        if i < 10:
            a.append(
                f'<rect x="{x + dx}" y="{y + dy - 33}" width="78" height="35" fill="{fill}" stroke="#aaad98" stroke-width="1.8"/>'
            )
        else:
            dash = "9 7" if i == 10 else "19 10"
            a.append(
                f'<path d="M{x + dx} {y + dy - 14}h78" stroke="{fill}" stroke-width="6" stroke-dasharray="{dash}"/>'
            )
        text(name, dx + 95, dy, 34, 560)
    a.append(rect(x + 76, y + 900, 1238, 2, "#bfc9bb"))
    for i in range(5):
        a.append(
            rect(x + 76 + 100 * i, y + 1000, 100, 17, ink if i % 2 == 0 else "#abc3b0")
        )
    for offset in [0, 100, 300, 500]:
        text(
            str(offset) + (" m" if offset == 500 else ""),
            76 + offset,
            980,
            32,
            600,
            ink,
            0,
            "middle",
        )
    text("N", 1218, 967, 40, 720, ink, 0, "middle")
    a.append(f'<path d="M{x + 1218} {y + 979}l-37 84 37-21 37 21Z" fill="{ink}"/>')
    a.append(f'<path d="M{x + 1218} {y + 995}v42l25 15Z" fill="{paper}"/>')
    text("WGS 84   /   UTM 51N", 716, 1018, 32, 650, ink, 1)
    date = datetime.fromisoformat(
        Path("source/snapshot.txt").read_text().splitlines()[0]
    )
    text(date.strftime("Mapped use and site context   ·   %d %B %Y"), 76, 1114, 31, 550)
    text(
        "© OpenStreetMap contributors   ·   openstreetmap.org/copyright",
        76,
        1164,
        31,
        550,
    )
    return group("map-key", a)

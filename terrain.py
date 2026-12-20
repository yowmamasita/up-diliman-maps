"""Draw the campus, retaining the actual projected geometry in each layer."""

from collections import Counter, defaultdict

import shapely as sh
from shapely.affinity import affine_transform

from drawing import element, group, rect
from geography import Feature

X, Y, W, H = 289300, 1622100, 3650, 3150
bounds = sh.box(X, Y - H, X + W, Y)
sh.prepare(bounds)
paper = "#fbfaf3"
ink = "#153d39"
wine = "#852e3d"
gold = "#d6a440"
grass = "#c5dea6"
wood = "#94bf99"
water = "#78c7d4"
walk = "#927654"
outline = "#644138"
major = "#ffe0a0"
streets = {
    "motorway": 13,
    "trunk": 12,
    "primary": 11,
    "secondary": 9,
    "tertiary": 8,
    "unclassified": 6,
    "residential": 5,
    "living_street": 4,
    "service": 3.7,
    "road": 5,
    "track": 3,
    "pedestrian": 3.2,
    "cycleway": 2.2,
    "footway": 1.6,
    "steps": 1.6,
    "path": 1.4,
}


def land(t):
    use = t.get("landuse")
    nature = t.get("natural")
    play = t.get("leisure")
    if (
        nature == "water"
        or play == "swimming_pool"
        or t.get("amenity") == "fountain"
        or t.get("waterway") == "riverbank"
    ):
        return "water", water, "#5596a2", 0.85
    if play in ("pitch", "track", "playground"):
        return "sports", "#98c796", "#fffefa", 1.3
    if nature == "wood" or use == "forest":
        return "woods", wood, "none", 0
    if (
        nature in ("scrub", "shrubbery", "grassland")
        or use
        in (
            "grass",
            "meadow",
            "recreation_ground",
            "village_green",
            "farmland",
            "orchard",
            "greenfield",
        )
        or play in ("park", "garden", "nature_reserve")
    ):
        return "green", grass, "none", 0
    if (
        t.get("amenity") == "parking"
        or t.get("area:highway")
        or t.get("highway") == "pedestrian"
    ):
        return "paved", "#e0dbca", "none", 0
    if t.get("shop") == "mall":
        return "districts", "#eddbd6", "#be9977", 1
    if use == "residential":
        return "residential", "#f1e8d9", "none", 0
    if use in ("commercial", "retail", "industrial"):
        return "districts", "#eddbd6", "none", 0


def local(fs):
    for f in fs:
        g = f.geom
        if not bounds.intersects(g):
            continue
        if g.geom_type == "LineString" and not (
            set(f.tags) & {"highway", "waterway", "natural"}
        ):
            continue
        if not bounds.covers(g):
            g = g.intersection(bounds)
        if g.is_empty:
            continue
        yield Feature(f.id, f.tags, affine_transform(g, [1, 0, 0, -1, -X, Y]))


def draw(fs, records):
    from affiliation import classes

    layers = defaultdict(list)
    campus = next(f.geom for f in fs if f.id == "r20670730")
    assert campus.is_valid and sh.box(0, 0, W, H).contains_properly(campus)
    sh.prepare(campus)
    stats = Counter()
    roads = defaultdict(list)
    paved = {f.id for f in fs if f.geom.area and f.tags.get("area") == "yes"}
    for f in fs:
        g, t = f.geom, f.tags
        on = campus.intersects(g)
        ctx = "" if on else "context-"
        attrs = f'data-osm="{f.id}"'
        if g.geom_type == "Point":
            if on and t.get("natural") == "tree":
                layers["trees"].append(
                    f'<circle cx="{g.x:.2f}" cy="{g.y:.2f}" r="2.8" fill="#629e76" stroke="#508764" stroke-width=".55"/>'
                )
            if on and t.get("traffic_calming") == "hump":
                layers["humps"].append(
                    f'<circle data-osm="{f.id}" cx="{g.x:.2f}" cy="{g.y:.2f}" r="1.6" fill="#996435"/>'
                )
            continue
        if g.geom_type in ["LineString", "MultiLineString"]:
            h = t.get("highway", "")
            typ = h.removesuffix("_link")
            if t.get("waterway") in ("river", "stream", "ditch", "drain", "canal"):
                wid = {"river": 5, "stream": 2.8, "canal": 2.4}.get(t["waterway"], 1)
                layers[ctx + "creeks"].append(element(g, "none", "#77baca", wid, attrs))
            if typ not in streets or f.id in paved:
                continue
            if on and f.name:
                roads[f.name].append(g)
            if typ in ("footway", "steps", "path", "cycleway", "pedestrian"):
                if not on:
                    continue
                dash = (
                    'stroke-dasharray="1 1.6"'
                    if typ == "steps"
                    else 'stroke-dasharray="3 2.4"'
                )
                layers["paths"].append(
                    element(g, "none", walk, 1.3, attrs + " " + dash)
                )
                stats["paths"] += 1
                continue
            wid = streets[typ] if typ == h else 5
            try:
                wid = max(1.5, min(float(t["width"].rstrip(" m")), 22))
            except (ValueError, KeyError):
                pass
            trunk = streets[typ] >= 9 or f.name == "University Avenue"
            street = "arteries" if trunk else "local"
            low = typ in ("service", "track")
            layers[ctx + street + "-edges"].append(
                element(
                    g,
                    "none",
                    "#c4b397" if low else "#b3a68d",
                    wid + (1.15 if low else 1.8),
                )
            )
            layers[ctx + street].append(
                element(g, "none", major if trunk and on else "#ffffff", wid, attrs)
            )
            if on:
                stats["roads"] += 1
        elif g.area > 0:
            b = t.get("building")
            if b and b != "no":
                if f.id == "w97654142":
                    continue  # Outer outline of UPIS elementary already represented by r1749295.
                color, edge = "#d3cfc5", "none"
                if on:
                    stats["buildings"] += 1
                    category = records[f.id]["category"]
                    color = classes[category][2]
                    edge = "#757572" if category == "unknown" else "#5b5255"
                    attrs += f' data-use="{category}"'
                layers[ctx + "buildings"].append(element(g, color, edge, 0.75, attrs))
            elif on and (style := land(t)):
                kind, color, edge, wid = style
                if not campus.covers(g):
                    g = campus.intersection(g)
                layers[kind].append(element(g, color, edge, wid, attrs))
    order = [
        "context-creeks",
        "context-local-edges",
        "context-local",
        "context-arteries-edges",
        "context-arteries",
        "context-buildings",
    ]
    order2 = [
        "districts",
        "residential",
        "green",
        "woods",
        "sports",
        "paved",
        "water",
        "creeks",
        "local-edges",
        "local",
        "arteries-edges",
        "arteries",
        "paths",
        "humps",
        "trees",
        "buildings",
    ]
    content = [
        rect(0, 0, W, H, paper),
        '<g opacity=".47">',
        *(group(k, layers[k]) for k in order),
        "</g>",
        element(campus, "#e1ead4"),
        *(group(k, layers[k]) for k in order2),
        element(campus, "none", wine, 3.8, 'stroke-dasharray="14 8" id="campus"'),
    ]
    assert stats["buildings"] == len(records)
    print(stats)
    return "".join(content), roads

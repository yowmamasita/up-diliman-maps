"""SVG primitives in metre units, with the origin at top left."""


def coords(seq):
    return "M" + " ".join(f"{x:.2f},{y:.2f}" for x, y in seq)


def path(g):
    if g.is_empty:
        return ""
    if g.geom_type == "Polygon":
        return "".join(coords(ring.coords) + "Z" for ring in [g.exterior, *g.interiors])
    if g.geom_type == "LineString":
        return coords(g.coords)
    if hasattr(g, "geoms"):
        return "".join(path(child) for child in g.geoms)
    return ""


def element(g, fill, stroke="none", width=0, attrs=""):
    return f'<path fill="{fill}" stroke="{stroke}" stroke-width="{width}" {attrs} d="{path(g)}"/>'


def rect(x, y, w, h, fill):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}"/>'


def group(name, children):
    return f'<g id="{name}">\n' + "\n".join(children) + "\n</g>"


def svg(w, h, children):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill-rule="evenodd" stroke-linejoin="round" stroke-linecap="round">
<title>UP Diliman · Quezon City, Philippines</title>
<desc>Grid north. WGS 84 / UTM 51N. Map data © OpenStreetMap contributors, ODbL 1.0, https://www.openstreetmap.org/copyright</desc>
{"".join(children)}</svg>'''

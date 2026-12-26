"""Generate the evidence page and a self-contained, reproducible download."""

import csv
from html import escape
from pathlib import Path
from statistics import median
from zipfile import ZIP_DEFLATED, ZipFile

from audit import measure, verify
from geography import read
from lettering import street_labels


def link(url, text):
    return f'<a href="{escape(url)}">{escape(text)}</a>'


points, found = measure()
for stem in ["UP-Diliman", "UP-Diliman-base"]:
    verify(stem, found)
rows = []
for a in points:
    e = found[a["osm"]][1]
    ref = link(a["source"], a["date"] + " GeoTIFF")
    rows.append(
        f"<tr><td>{escape(a['point'])}</td><td>{ref}</td><td>{e:.2f} m</td></tr>"
    )
entries = [
    l.split("|")
    for l in Path("labels.txt").read_text().splitlines()
    if l and not l.startswith("#")
]
keys = {r[0] for r in entries}
places = {
    f.id: f
    for f in read()
    if f.id in keys and (f.geom.geom_type == "Point" or f.geom.area)
}
names = []
for key, title, opts in entries:
    url = (
        "https://www.openstreetmap.org/"
        + {"n": "node", "w": "way", "r": "relation"}[key[0]]
        + "/"
        + key[1:]
    )
    names.append(
        (title.replace("/", " "), link(url, places[key].name or "Mapped farmland"))
    )
for st, _, _, _, *short in street_labels:
    names.append((short[0] if short else st, escape(st)))
index = "".join(
    f"<tr><td>{escape(name)}</td><td>{source}</td></tr>"
    for name, source in sorted(set(names))
)
page = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>UP Diliman · Independent campus map</title>
<style>
*{box-sizing:border-box}body{max-width:1020px;margin:auto;padding:3vw max(16px,3vw) 80px;color:#153d39;background:#fbfaf3;font:17px/1.5 system-ui,sans-serif}
h1,h2{line-height:1.08;letter-spacing:-.03em}h1{font-size:clamp(38px,6vw,72px);color:#852e3d;margin:12px 0}
h2{font-size:30px;margin:42px 0 15px}p{max-width:76ch}a{color:#852e3d;text-underline-offset:.18em}img{width:100%;margin-top:22px;border:1px solid #d6dacd}
nav{display:flex;flex-wrap:wrap;gap:12px 24px;font-weight:650}summary{cursor:pointer;font-weight:650;margin-top:1.5em}
table{width:100%;border-collapse:collapse;font-size:clamp(12px,2.4vw,16px)}td,th{padding:.52em .4em;text-align:left;border-bottom:1px solid #c8d3c4}
td:nth-child(3),th:nth-child(3){white-space:nowrap;text-align:right}th{background:#e1ead4}
</style><main><h1>UP Diliman</h1>
<p>Quezon City, Philippines · Independent campus map · 18 December 2026</p>
<nav><a href="facilities.html"><strong>Facility dimensions &amp; BIM research</strong></a> · <a href="buildings.html"><strong>Explore building use</strong></a><a href="UP-Diliman.svg">Vector map</a><a href="UP-Diliman.png">14,600 × 12,600 PNG</a><a href="UP-Diliman.pdf">A4 atlas</a><a href="UP-Diliman-base.svg">Base SVG</a><a href="UP-Diliman-base.png">Base PNG</a></nav>
<a href="buildings.html"><img src="preview.png" alt="UP Diliman campus and adjoining streets with the Arboretum to the northwest, Academic Oval to the east and UP Urban Farm to the south"></a>
<h2>UP facility dimensions</h2>
<p><a href="facilities.html">Open the SHEET_COUNT building sheets</a> or <a href="facilities.svg">select a footprint in the facilities-only SVG</a>. Each sheet compares mapped dimensions with the available plans, aerial imagery, height studies and building records. Use the <a href="facilities.dxf">CAD drawing</a> for approximate 2D footprints in metres. Building Information Modelling (BIM) studies are linked where found. No as-built model file has been verified.</p>
<h2>Which buildings are part of UP?</h2>
<p><a href="review.html">Review the evidence by footprint</a> or <a href="buildings.html#unknown">show unresolved buildings on the map</a>. The review separates confirmed UP facilities from student spaces, employee housing, external institutions and residential context. Building type and administrative boundaries alone cannot establish university affiliation.</p>
<p><a href="buildings.html">Select any campus footprint</a> to inspect its sources. Maroon marks facilities matched to UP records. Coral shows likely UP uses or buildings on a UP unit site. Purple marks staff housing areas. Blue marks other institutions, ochre marks commercial or shared uses, gray shows community or residential context, and white marks unresolved footprints.</p>
<p>The classification describes use. Tenants and other institutions can occupy university land. The campus architect’s <a href="https://ovcpd.upd.edu.ph/plans-maps/">2023 planning key and building inventory</a> identify facilities. <a href="https://upd.edu.ph/new-housing-rules-for-2018/">Housing records</a> identify staff estates. For indirect matches, a footprint must overlap a mapped site and the university outline by at least 90% each. A mapped house, detached or terrace form supplies residential context only when no stronger evidence exists and the footprint is at least 90% inside the outline. The OSM way and relation for UPIS elementary count once.</p>
<nav><a href="buildings.csv">Building register</a><a href="buildings.geojson">Geographic data</a><a href="source/affiliations.tsv">Evidence list</a></nav>
<h2>Map files</h2>
<p>The SVGs have separate layers for buildings, green space, streets and paths. The base versions leave off place names and the legend. Keep the PNGs together with their .pgw, .prj and .png.aux.xml files for GIS use. Each pixel spans 25 cm in WGS 84 / UTM zone 51N. The arrow shows grid north.</p>
<h2>How close are the mapped features?</h2>
<p>At ten locations across four drone mosaics, the median horizontal difference was <strong>MEDIAN m</strong>. Nine were under 2.5 m. The northwest corner at Vinzons Hall differed by 6.33 m. The cause remains uncertain, so the drawing retains the mapped footprint. These comparisons cover selected sites. They cannot establish accuracy across the whole campus.</p>
<table><thead><tr><th>Feature</th><th>Drone image</th><th>Difference</th></tr></thead><tbody>ROWS</tbody></table>
<p>We picked visible points on 1,400-pixel-wide previews, transformed them into metres using each GeoTIFF, then compared them with mapped nodes, specific corners or polygon centres. Imagery dates, roof overhangs, digitizing and drone alignment can all affect agreement. <a href="checkpoints.csv">Download the observations</a>.</p>
<p>Imagery for reference measurements came from UP Geography and UPRI via <a href="https://map.openaerialmap.org/#/121.0648,14.6537,16">OpenAerialMap</a> under <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>. The table links to the original images.</p>
<h2>Drawing and sources</h2>
<p>The drawing uses raw geographic features from <a href="https://download.geofabrik.de/asia/philippines/">Geofabrik’s Philippines extract</a>. Map data © <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a> under <a href="https://opendatacommons.org/licenses/odbl/1-0/">ODbL 1.0</a>. The <a href="source/diliman.osm.pbf">local extract</a> includes context beyond the frame. The typeface is <a href="source/OFL.txt">Source Sans 3</a>.</p>
<p>Cartography, symbols and label placement were built independently. No artwork was traced from the university plans or commercial imagery. The <a href="https://www.openstreetmap.org/relation/20670730">OSM university outline</a> covers about 498 ha, including communities and Camp Karingal. The <a href="https://ovcpd.upd.edu.ph/plans-maps/">university plan</a> reports about 493 ha. Use the dashed line for orientation only. It does not establish ownership, access or legal boundaries.</p>
<p>Road widths are symbolic unless tagged. Trees and paths reflect mapped coverage. DiliMall is shown as a retail site because the extract lacks a current building footprint. Labels indicate general locations and may be shifted for clarity.</p>
<p>Some names are shortened. The <a href="https://theatercomplex.upd.edu.ph/university-theater/">University Theater</a> is in Villamor Hall and the <a href="https://mainlib.upd.edu.ph/main-library/">Main Library</a> is in Gonzalez Hall. <a href="https://iskomunidad.upd.edu.ph/index.php/Shopping_Center">DiliMall</a> is the name used for the UP Shopping Center site. The UP Urban Farm label is based on the UPRI mosaic of that name and the mapped farmland.</p>
<details><summary>Place and street names</summary><table><thead><tr><th>Map label</th><th>Source feature</th></tr></thead><tbody>NAMES</tbody></table></details></main></html>"""
Path("map.html").write_text(
    page.replace("ROWS", "".join(rows))
    .replace("NAMES", index)
    .replace("SHEET_COUNT", str(len(list(csv.DictReader(Path("facilities.csv").open())))))
    .replace("MEDIAN", f"{median(e for _, e in found.values()):.2f}")
)
files = [
    *Path("source/roofs").glob("*.jpg"),
    *(f for f in Path("vendor").rglob("*") if f.is_file()),
    *map(
        Path,
        [
            "hunt.py",
            "receiver/worker.js",
            "receiver/wrangler.toml",
            "receiver/test.py",
            "hunt.template.html",
            "hunt.html",
            "test_hunt.py",
            "review.py",
            "review.template.html",
            "review.html",
            "building-review.csv",
            "unresolved.csv",
            "test_review.py",
            "review-preview.png",
            "source/barangays.osm.pbf",
            "facilities.py",
            "test_facilities.py",
            "facilities.template.html",
            "facilities.html",
            "facilities.csv",
            "facility-edges.csv",
            "facilities.dxf",
            "facilities.svg",
            "facility-preview.png",
            "facilities.geojson",
            "roof_crops.py",
            "layers.json",
        ],
    ),
    *(
        Path("source") / (stem + ".tsv")
        for stem in (
            "oca",
            "annex",
            "roofs",
            "surfaces",
            "surveys",
            "plans",
            "research",
            "bim-search",
            "review-baseline",
            "review-pins",
            "queue-review",
            "settlements",
            "groups",
            "group-members",
            "hunt",
        )
    ),
    *Path().glob("UP-Diliman*"),
    *map(
        Path,
        [
            "affiliation.py",
            "explorer.template.html",
            "buildings.html",
            "buildings.csv",
            "buildings.geojson",
            "source/affiliations.tsv",
            "source/settlements.md",
            "test_affiliation.py",
            "audit.py",
            "build.py",
            "drawing.py",
            "extract.py",
            "geography.py",
            "lettering.py",
            "package.py",
            "publish.py",
            "terrain.py",
            "typeface.py",
            "source/OFL.txt",
            "source/SourceSans3.ttf",
            "source/diliman.osm.pbf",
            "source/snapshot.txt",
        ],
    ),
    *map(
        Path,
        [
            "requirements.txt",
            "counts.py",
            "contribute.py",
            "test_contribute.py",
            ".github/ISSUE_TEMPLATE/identify-building.yml",
            "counts.json",
            "test_site.py",
            "site/index.html",
            "docs/map-preview.jpg",
            "docs/row-builder.png",
            "README.md",
            "CONTRIBUTING.md",
            "LICENSE",
            "labels.txt",
            "map.html",
            "preview.png",
            "checkpoints.csv",
            "BUILD.md",
        ],
    ),
]
with ZipFile("Diliman-map-kit.zip", "w", compression=ZIP_DEFLATED) as z:
    for f in sorted(files):
        z.write(f)
    # The viewer loads its data from beside it, so a copy also sits at the kit root.
    z.write("site/index.html", "map-viewer.html")

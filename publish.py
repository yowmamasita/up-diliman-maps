"""Export full-resolution images and a vector A4 atlas, without network access."""

from pathlib import Path

import resvg_py
from playwright.sync_api import sync_playwright
from pyproj import CRS

from drawing import rect, svg
from lettering import show_labels
from typeface import line


def png(svg, path, width):
    Path(path).write_bytes(resvg_py.svg_to_bytes(svg_string=svg, width=width))


def geographic_png(master, stem, x, y, width):
    # World files describe pixel centres. SVG coordinates are pixel edges.
    png(master, stem + ".png", 4 * width)
    Path(stem + ".pgw").write_text(f"0.25\n0\n0\n-0.25\n{x + 0.125}\n{y - 0.125}\n")
    Path(stem + ".png.aux.xml").write_text(
        "<PAMDataset><SRS>"
        + CRS.from_epsg(32651).to_wkt(version="WKT1_GDAL")
        + "</SRS></PAMDataset>"
    )
    Path(stem + ".prj").write_text(CRS.from_epsg(32651).to_wkt(version="WKT1_ESRI"))


# Each window is (west, north, width) in map units.
windows = [
    ("Academic Oval", 2030, 585, 1400),
    ("Science and engineering", 1960, 1120, 1600),
    ("North campus", 1970, 55, 1610),
    ("Arboretum and Technohub", 30, 120, 2100),
    ("University Avenue and the western approach", 610, 550, 2160),
    ("South campus", 1660, 1830, 1990),
]


def detail(content, names, title, x, y, w, i):
    h = w * 0.62
    z = 1450 / w
    content += show_labels(names, (x, y, x + w, y + h))
    inner = f'<svg x="0" y="58" width="1450" height="899" viewBox="{x} {y} {w} {h}" overflow="hidden">{content}</svg>'
    return svg(
        1450,
        1010,
        [
            rect(0, 0, 1450, 1010, "#fbfaf3"),
            line("UP Diliman", 12, 38, 34, 740, "#852e3d", "start"),
            line(title, 205, 38, 28, 600, "#153d39", "start"),
            line(f"{i:02}   /   07", 1437, 38, 24, 700, "#153d39", "end"),
            inner,
            line(
                "© OpenStreetMap contributors   ·   openstreetmap.org/copyright",
                12,
                990,
                18,
                570,
                "#153d39",
                "start",
            ),
            line("Grid north ↑", 900, 990, 18, 620, "#153d39", "start"),
            line("100 m", 1410 - 100 * z, 990, 18, 620, "#153d39", "end"),
            rect(1425 - 100 * z, 978, 100 * z, 8, "#153d39"),
        ],
    )


def pdf(master, content, names, dest):
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        page.set_content("""<!doctype html><title>UP Diliman · Campus map</title>
          <style>@page {size: A4 landscape; margin:0}
          body {margin:0; background:#fbfaf3}
          section {width:287mm;height:200mm;padding:4.9mm;break-after:page}
          section:last-child {break-after:auto}
          section>svg {width:100%;height:100%;display:block}
          </style>""")
        for sheet in [master] + [
            detail(content, names, *window, i) for i, window in enumerate(windows, 2)
        ]:
            page.evaluate(
                """s=>{const el=document.createElement('section');
                el.innerHTML=s;document.body.appendChild(el)}""",
                sheet,
            )
        page.pdf(path=dest, prefer_css_page_size=True, print_background=True)
        browser.close()

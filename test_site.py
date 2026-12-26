"""Checks the imagery viewer (site/index.html, published as map-viewer.html) against the built register."""

import csv
import functools
import http.server
import re
import shutil
import tempfile
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

from counts import expected

N = expected()
with open("unresolved.csv", newline="") as f:
    OPEN = next(csv.DictReader(f))["osm_id"]


def serve(root):
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

    handler = functools.partial(Quiet, directory=root)
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def check_libraries():
    """Pages carry their own scripts and styles, so an outage elsewhere can't break them."""
    pages = [p for p in Path().glob("*.html") if not p.name.endswith(".template.html")]
    for page in [*pages, Path("site/index.html")]:
        text = page.read_text()
        tags = re.findall(r"<script\b[^>]*\bsrc=[^>]*>", text)
        tags += [t for t in re.findall(r"<link\b[^>]*>", text) if "stylesheet" in t]
        for tag in tags:
            link = re.search(r"""(?:src|href)=["']?([^"' >]+)""", tag)[1]
            assert not re.match(r"(https?:)?//", link), f"{page} loads {link}"
            assert Path(link).is_file(), f"{page} needs {link}"


def check_site():
    with tempfile.TemporaryDirectory() as root:
        for name in ["buildings.geojson", "layers.json"]:
            shutil.copy(name, root)
        shutil.copy("site/index.html", Path(root) / "index.html")
        shutil.copytree("vendor", Path(root) / "vendor")
        server = serve(root)
        url = f"http://127.0.0.1:{server.server_port}/"
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            for width, height in [(1400, 900), (360, 760)]:
                p = browser.new_page(viewport={"width": width, "height": height})
                errors = []
                p.on("pageerror", lambda e, sink=errors: sink.append(str(e)))
                p.goto(url + "#w258071367")
                p.wait_for_selector("#info h2")
                assert p.locator("#info h2").inner_text() == "Solidor Hall"
                # On phones the panel collapses so the selected building is in view.
                box = p.locator("#info h2").bounding_box()
                assert box and box["y"] + box["height"] <= height, box
                # The selected footprint sits in the visible map, not under the panel.
                p.wait_for_timeout(400)
                spot = p.evaluate("""() => {
                    const c = map.latLngToContainerPoint(byId.get(selected).getBounds().getCenter());
                    const panel = document.getElementById('panel').getBoundingClientRect();
                    return { x: c.x, y: c.y, panelTop: panel.top, panelRight: panel.right };
                }""")
                if width < 640:
                    assert 0 < spot["y"] < spot["panelTop"], spot
                else:
                    assert spot["x"] > spot["panelRight"], spot
                assert "UP facility" in p.locator("#info").inner_text()
                assert p.locator('#info a[href="facilities.html#w258071367"]').count() == 1
                legend = p.locator("#legend label")
                assert legend.count() == 7
                assert f"{N['unresolved']:,}" in legend.nth(6).inner_text()
                assert f"{N['up_facilities']:,}" in legend.nth(0).inner_text()
                # Search stays usable while the phone panel is collapsed.
                if p.locator("#toggle").is_visible():
                    assert p.locator("#toggle").inner_text() == "Show"
                    assert not p.locator("#legend").is_visible()
                p.locator("#q").fill("Quezon Hall")
                p.locator("#hits button").first.click()
                assert "Quezon Hall" in p.locator("#info h2").inner_text()
                assert p.evaluate("location.hash") == "#w27261906"
                p.locator("#q").fill("zzzz-unfindable")
                assert "No matching" in p.locator("#hits").inner_text()
                # Unresolved buildings invite a report with the ID prefilled.
                p.evaluate(f"location.hash = '{OPEN}'")
                p.wait_for_function(f"location.hash === '#{OPEN}'")
                p.locator("#info .help a").wait_for()
                assert "osm_id=" + OPEN in p.locator("#info .help a").get_attribute("href")
                if p.locator("#toggle").is_visible():
                    p.locator("#toggle").click()
                legend.nth(6).locator("input").uncheck()
                assert not p.evaluate("map.hasLayer(groups.unknown)")
                # Selecting a hidden category's building shows that category again.
                p.evaluate(f"location.hash = '{OPEN}x'; location.hash = '{OPEN}'")
                p.wait_for_function("map.hasLayer(groups.unknown)")
                assert legend.nth(6).locator("input").is_checked()
                # A malformed link is ignored rather than throwing.
                p.evaluate("location.hash = '%E0%A4%A'")
                # Turning on drone imagery adds one short credit and the full list in the panel.
                p.evaluate("void map.addLayer(drones)")
                p.wait_for_function("!document.getElementById('drone').hidden")
                assert p.locator("#droneList li").count() >= 30
                assert len(p.locator(".leaflet-control-attribution").inner_text()) < 200
                # Map credits stay visible above the panel.
                credit = p.locator(".leaflet-control-attribution").bounding_box()
                panel = p.locator("#panel").bounding_box()
                assert "OpenStreetMap" in p.locator(".leaflet-control-attribution").inner_text()
                overlap = not (
                    credit["x"] + credit["width"] <= panel["x"]
                    or panel["x"] + panel["width"] <= credit["x"]
                    or credit["y"] + credit["height"] <= panel["y"]
                    or panel["y"] + panel["height"] <= credit["y"]
                )
                assert not overlap, (credit, panel)
                assert p.evaluate("document.documentElement.scrollWidth") == width
                assert not errors, errors
                p.close()
                print("Map viewer passed at", width)
            # On the smallest phones the expanded panel scrolls instead of clipping.
            p = browser.new_page(viewport={"width": 320, "height": 568})
            p.goto(url)
            p.wait_for_selector("#legend label")
            p.evaluate("void map.addLayer(drones)")
            p.wait_for_function("!document.getElementById('drone').hidden")
            panel = p.locator("#panel").bounding_box()
            p.mouse.move(panel["x"] + 40, panel["y"] + 40)
            p.mouse.wheel(0, 2000)
            p.wait_for_function("document.getElementById('panel').scrollTop > 0")
            box = p.locator("#drone summary").bounding_box()
            assert panel["y"] <= box["y"] and box["y"] + box["height"] <= 568, box
            # Tapping a large footprint keeps the tapped spot, not its centre, in view.
            p.locator("#toggle").click()
            # Let the opening fit animation finish first.
            p.wait_for_timeout(800)
            tapped = p.evaluate("""() => {
                const layer = byId.get('w98329821');
                const spot = layer.getLatLngs().flat(3)[0];
                const top = document.getElementById('panel').getBoundingClientRect().top;
                map.setView(spot, 21, { animate: false });
                map.panBy([0, -(top - map.getSize().y / 2) - 40], { animate: false });
                window.tapSpot = spot;
                const before = map.latLngToContainerPoint(spot).y;
                layer.fire('click', { latlng: spot });
                return before > top || JSON.stringify({ before, top });
            }""")
            assert tapped is True, tapped
            p.wait_for_timeout(600)
            assert p.evaluate("""() => {
                const top = document.getElementById('panel').getBoundingClientRect().top;
                const after = map.latLngToContainerPoint(window.tapSpot);
                const controls = document.querySelector('.leaflet-top.leaflet-right').getBoundingClientRect().bottom;
                return after.y > controls && after.y < top;
            }""")
            p.close()
            # On a short landscape phone, a tap at the right edge ends up clear of the buttons too.
            p = browser.new_page(viewport={"width": 568, "height": 280})
            p.goto(url)
            p.wait_for_selector("#legend label")
            p.wait_for_timeout(800)
            p.evaluate("""() => {
                const layer = byId.get('w98329821');
                const spot = layer.getLatLngs().flat(3)[0];
                map.setView(spot, 21, { animate: false });
                const top = document.getElementById('panel').getBoundingClientRect().top;
                const size = map.getSize();
                map.panBy([-(size.x / 2 - 20), -(top - size.y / 2) - 20], { animate: false });
                window.tapSpot = spot;
                layer.fire('click', { latlng: spot });
            }""")
            p.wait_for_timeout(600)
            assert p.evaluate("""() => {
                const c = map.latLngToContainerPoint(window.tapSpot);
                const top = document.getElementById('panel').getBoundingClientRect().top;
                const b = document.querySelector('.leaflet-top.leaflet-right').getBoundingClientRect();
                const underButtons = c.x > b.left && c.y < b.bottom;
                return c.y > 0 && c.y < top && c.x > 0 && !underButtons;
            }""")
            p.close()
            # A failed or malformed data request says so instead of loading forever.
            for status, body in [(404, ""), (200, "{}")]:
                p = browser.new_page()
                def reply(route, status=status, body=body):
                    route.fulfill(status=status, body=body)

                p.route("**/buildings.geojson", lambda route, _req: reply(route))
                p.goto(url)
                p.wait_for_selector("text=Couldn't load the buildings")
                p.close()
            # Resizing to a phone moves the credits out from under the panel.
            p = browser.new_page(viewport={"width": 1400, "height": 900})
            p.goto(url)
            p.wait_for_selector("#legend label")
            p.set_viewport_size({"width": 360, "height": 760})
            # Rotating to portrait refits the overview above the panel, and back again.
            p.wait_for_timeout(400)
            assert p.evaluate("""() => {
                const c = map.latLngToContainerPoint(geo.getBounds().getCenter());
                return c.y > 0 && c.y < document.getElementById('panel').getBoundingClientRect().top;
            }""")
            p.wait_for_function(
                "document.querySelector('.leaflet-control-attribution').getBoundingClientRect().bottom"
                " < document.getElementById('panel').getBoundingClientRect().top"
            )
            p.set_viewport_size({"width": 1400, "height": 900})
            p.wait_for_timeout(400)
            assert p.evaluate("map.getZoom()") < 17
            p.set_viewport_size({"width": 360, "height": 760})
            # Credits for drone imagery disappear with the layer, also after a resize.
            p.evaluate("void map.addLayer(drones)")
            p.wait_for_function("!document.getElementById('drone').hidden")
            p.set_viewport_size({"width": 1400, "height": 900})
            p.evaluate("void map.removeLayer(drones)")
            assert "OpenAerialMap" not in p.locator(".leaflet-control-attribution").inner_text()
            assert p.locator("#drone").is_hidden()
            p.close()
            print("Map viewer reports a failed load")
            browser.close()
        server.shutdown()


if __name__ == "__main__":
    check_libraries()
    check_site()

"""Checks the field-visit game (hunt.html) in a browser, with the network cut off from map tiles."""

import csv
import json
import re
import shutil
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

from hunt import RESIDENTIAL, caches, is_solved
from test_site import serve

PAGE = Path("hunt.html").read_text()
DATA = json.loads(re.search(r"^const CACHES = (.*);$", PAGE, re.M)[1])
# The browser checks use an all-open copy, so solving real caches never breaks them.
FRESH = [c | {"solved": False, "answer": ""} for c in DATA]
OPEN = FRESH[1]


def page_with(data):
    text = json.dumps(data).replace("<", "\\u003c")
    return re.sub(
        r"^const CACHES = .*;$", lambda _: f"const CACHES = {text};", PAGE, flags=re.M
    )


def check_data():
    buildings = json.loads(Path("buildings.geojson").read_text())["features"]
    category = {f["id"]: f["properties"]["category"] for f in buildings}
    listed = [r["code"] for r in caches() if category.get(r["osm_id"], "housing") not in RESIDENTIAL]
    assert [c["code"] for c in DATA] == listed
    # The mapped campus line takes in parts of neighbouring barangays, which aren't campus.
    with open("building-review.csv", newline="") as fp:
        barangay = {r["osm_id"]: r["barangay"] for r in csv.DictReader(fp)}
    for r in caches():
        assert barangay.get(r["osm_id"], "U.P. Campus") == "U.P. Campus", r["code"]
    # Likely-UP buildings are worth a visit, so only a confirmation or a credited find closes them.
    assert not is_solved("unknown", "") and not is_solved("site", "")
    assert is_solved("site", "2026-12-27") and is_solved("up", "") and is_solved("mixed", "")
    for c in DATA:
        assert c["solved"] == is_solved(category[c["id"]], c["on"]), c["code"]
        assert not c["solved"] or c["answer"], c["code"]


def check_page():
    with tempfile.TemporaryDirectory() as root, sync_playwright() as pw:
        Path(root, "hunt.html").write_text(page_with(FRESH))
        shutil.copytree("vendor", Path(root, "vendor"))
        # A solved copy proves that merged evidence closes a cache and credits the finder.
        done = [dict(c) for c in DATA]
        done[0] |= {"solved": True, "answer": "<b>Test Hall</b>", "by": "sunny", "on": "2026-12-27"}
        Path(root, "solved.html").write_text(page_with(done))
        server = serve(root)
        url = f"http://127.0.0.1:{server.server_port}/hunt.html"
        browser = pw.chromium.launch()

        def visit(width=360, height=740, **options):
            context = browser.new_context(viewport={"width": width, "height": height}, **options)
            context.route("https://tile.openstreetmap.org/**", lambda r: r.abort())
            context.sends = []

            def receiver(route):
                context.sends.append(1)
                reply = context.replies.pop(0) if context.replies else (200, {"saved": True, "alerted": True})
                if reply is None:
                    route.abort()
                else:
                    cors = {"Access-Control-Allow-Origin": "*"}
                    route.fulfill(status=reply[0], json=reply[1], headers=cors)

            context.replies = []
            context.route("https://upd-hunt.bensarmiento.workers.dev/**", receiver)
            # Keep the last form, because Playwright can't read uploaded files.
            context.add_init_script("""const real = window.fetch; window.fetch = (u, o) => {
                if (o?.body instanceof FormData) window.lastForm = o.body; return real(u, o); };""")
            p = context.new_page()
            p.errors = []
            p.on("pageerror", lambda e: p.errors.append(str(e)))
            return p

        sizes = [(280, 653), (320, 568), (360, 740), (412, 915), (480, 320), (568, 320), (740, 360),
                 (844, 390), (600, 960), (768, 1024), (1024, 768), (1400, 900)]  # fmt: skip
        for width, height in sizes:
            p = visit(width, height)
            p.goto(url)
            assert p.locator("#list button").count() == len(DATA)
            assert p.locator(".pin").count() == len(DATA)
            assert p.evaluate("document.documentElement.scrollWidth") == width
            p.locator("#list button").first.click()
            first = DATA[0]
            assert p.locator("#title").inner_text() == first["title"]
            assert p.evaluate("location.hash") == "#" + first["code"]
            assert f"{first['lat']},{first['lon']}" in p.locator("#go").get_attribute("href")
            assert not p.locator("#hint").is_visible()
            p.locator("#hintbox summary").click()
            assert p.locator("#hint").inner_text() == first["hint"]
            for box in (p.locator("#map").bounding_box(), p.locator("#panel").bounding_box()):
                assert box["width"] >= 150 and box["height"] >= 150, (width, box)
            spot = p.locator(".pin.on").bounding_box()
            area = p.locator("#map").bounding_box()
            assert area["x"] <= spot["x"] <= area["x"] + area["width"], (width, spot)
            assert area["y"] <= spot["y"] <= area["y"] + area["height"], (width, spot)
            assert p.evaluate("document.getElementById('panel').scrollWidth <= document.getElementById('panel').clientWidth")
            # The whole form fits sideways, can be scrolled to, and is big enough to tap.
            p.locator("[data-kind=found]").click()
            p.locator("#photo").set_input_files(["facility-preview.png"] * 2)
            p.wait_for_function("document.querySelectorAll('#photos img').length === 2")
            panel = p.locator("#panel").bounding_box()
            controls = p.locator("#form button:visible, #form input:visible, #choices button")
            assert controls.count() >= 12, (width, controls.count())
            for control in controls.all():
                control.scroll_into_view_if_needed()
                box = control.bounding_box()
                assert box["height"] >= 44 and box["width"] >= 44, (width, box)
                assert box["x"] >= panel["x"] and box["x"] + box["width"] <= panel["x"] + panel["width"], (width, box)
                assert box["y"] >= -1 and box["y"] + box["height"] <= height + 1, (width, box)
            assert p.evaluate("document.documentElement.scrollWidth") == width
            assert p.evaluate("document.getElementById('panel').scrollWidth <= document.getElementById('panel').clientWidth")
            assert p.locator("#panel").bounding_box()["height"] >= height * .5, width
            p.go_back()
            p.wait_for_function("!document.getElementById('home').hidden")
            assert not p.errors, p.errors
            p.context.close()
            print("Hunt page passed at", width)

        # An open keyboard leaves a portrait phone wider than tall. The form keeps the full width.
        p = visit(360, 740)
        p.goto(url + "#" + OPEN["code"])
        p.locator("[data-kind=found]").click()
        p.set_viewport_size({"width": 360, "height": 300})
        assert p.locator("#panel").bounding_box()["width"] == 360
        p.locator("#what").click()
        assert p.locator("#what").bounding_box()["y"] < 256
        p.context.close()

        # Photos from the camera add up, survive a closed page, and all arrive with the log.
        p = visit(has_touch=True, is_mobile=True)
        shown = "n => document.querySelectorAll('#photos img').length === n && !document.getElementById('photohelp').textContent.startsWith('Adding')"
        p.goto(url + "#" + OPEN["code"])
        p.locator("[data-kind=found]").tap()
        assert p.locator("#camera").get_attribute("capture") == "environment"
        for n in (1, 2):
            with p.expect_file_chooser() as chooser:
                p.locator("#shoot").tap()
            assert not chooser.value.is_multiple()
            chooser.value.set_files("facility-preview.png")
            p.wait_for_function(shown, arg=n)
        assert p.locator("#shoot").inner_text() == "Take another photo"
        p.locator("#what").fill("Half-typed name")
        p.reload()
        p.wait_for_function(shown, arg=2)
        assert p.locator("#what").input_value() == "Half-typed name"
        # Private browsing on iPhones stores bytes but not image files.
        assert p.evaluate("code => store('readonly', (s) => s.get('draft-' + code)).then((k) => k.every((b) => b instanceof ArrayBuffer))", OPEN["code"])
        # Another building doesn't show them, and the list says this one isn't finished.
        p.locator("#back").tap()
        assert "Started, not sent" in p.locator("#list button").nth(1).inner_text()
        p.locator("#list button").first.tap()
        p.locator("[data-kind=found]").tap()
        p.wait_for_timeout(200)
        assert p.locator("#photos img").count() == 0
        p.locator("#back").tap()
        assert "Started" not in p.locator("#list button").first.inner_text()
        p.locator("#list button").nth(1).tap()
        p.wait_for_function(shown, arg=2)
        # Several at once from the gallery stop at six, and an unreadable one loses none of the others.
        with p.expect_file_chooser() as chooser:
            p.locator("#pick").tap()
        assert chooser.value.is_multiple()
        bad = {"name": "x.jpg", "mimeType": "image/jpeg", "buffer": b"not a photo"}
        good = {"name": "y.png", "mimeType": "image/png", "buffer": Path("facility-preview.png").read_bytes()}
        chooser.value.set_files([good, bad, good, good, good, good])
        p.wait_for_function(shown, arg=6)
        problem = p.locator("#problem").inner_text()
        assert "One photo can't be read" in problem and "1 was left out" in problem, problem
        assert p.locator("#shoot").is_disabled() and p.locator("#pick").is_disabled()
        p.locator("[aria-label='Remove photo 1']").tap()
        p.wait_for_function(shown, arg=5)
        p.reload()
        p.wait_for_function(shown, arg=5)
        p.locator("[aria-label='Remove photo 5']").tap()
        p.wait_for_function(shown, arg=4)
        p.locator("#send").tap()
        p.wait_for_function("document.getElementById('sent').textContent.startsWith('Sent.')")
        assert p.evaluate("lastForm.getAll('photo').map((f) => f.name + f.type).join()") == ",".join(
            f"photo-{i}.jpgimage/jpeg" for i in range(1, 5)
        )
        assert "4 photos" in p.locator("#message").input_value()
        assert p.evaluate("localStorage.getItem('upd-hunt-draft')") == "{}"
        # Nothing is left behind on the phone once it's sent.
        left = p.evaluate("""() => new Promise((done) => { const r = indexedDB.open('upd-hunt', 1);
            r.onsuccess = () => { const q = r.result.transaction('photos').objectStore('photos').getAllKeys();
            q.onsuccess = () => done(q.result); }; })""")
        assert left == [], left
        # Sent while a photo is still being added, the log waits for it.
        p.locator("[data-kind=found]").tap()
        p.locator("#what").fill("Annex")
        p.evaluate("""() => { const real = HTMLCanvasElement.prototype.toBlob;
            HTMLCanvasElement.prototype.toBlob = function (...a) { setTimeout(() => real.apply(this, a), 400); }; }""")
        p.locator("#photo").set_input_files("facility-preview.png")
        p.locator("#send").tap()
        p.wait_for_function("lastForm.getAll('photo').length === 1 && document.getElementById('sent').textContent.startsWith('Sent.')")
        assert not p.errors, p.errors
        p.context.close()

        # An unreadable photo stops a send that was already under way, so nothing goes missing unseen.
        p = visit()
        p.goto(url + "#" + OPEN["code"])
        p.locator("[data-kind=gone]").click()
        p.evaluate("""() => { const real = shrink; window.slow = true;
            shrink = async (f) => { while (window.slow) await new Promise((r) => setTimeout(r, 20)); return real(f); }; }""")
        p.locator("#photo").set_input_files([good, bad])
        p.locator("#send").click()
        assert p.evaluate("document.getElementById('shots').disabled && document.getElementById('send').disabled")
        p.evaluate("window.slow = false")
        p.wait_for_function("document.getElementById('problem').textContent.includes('be read')")
        p.wait_for_function("!document.getElementById('send').disabled")
        assert not p.context.sends and p.locator("#form").is_visible()
        p.wait_for_function(shown, arg=1)
        # The same when they leave for another building before the photo turns out to be unreadable.
        p.evaluate("window.slow = true")
        p.locator("#photo").set_input_files([bad])
        p.locator("#send").click()
        assert p.evaluate("document.getElementById('logging').inert")
        p.locator("#back").click()
        p.locator("#list button").first.click()
        p.evaluate("window.slow = false")
        p.wait_for_function("!document.getElementById('send').disabled")
        assert p.locator("#problem").inner_text() == ""
        assert not p.context.sends
        p.locator("#back").click()
        p.locator("#list button").nth(1).click()
        p.wait_for_function("document.getElementById('problem').textContent.includes('be read')")
        p.wait_for_function(shown, arg=1)
        # A second tab's photos show up here and go out with the log.
        q = p.context.new_page()
        q.goto(url + "#" + OPEN["code"])
        q.wait_for_function(shown, arg=1)
        q.locator("#photo").set_input_files([good])
        q.wait_for_function(shown, arg=2)
        p.wait_for_function(shown, arg=2)
        # Saved photos that can't be read back block the send instead of vanishing.
        p.reload()
        p.wait_for_function(shown, arg=2)
        p.evaluate("window.realStore = store; store = () => Promise.reject(new Error('slow')); 0")
        p.locator("#send").click()
        p.wait_for_function("document.getElementById('problem').textContent.includes('open your saved photos')")
        assert not p.context.sends
        p.evaluate("store = realStore; 0")
        p.locator("#send").click()
        p.wait_for_function("document.getElementById('sent').textContent.startsWith('Sent.')")
        assert p.evaluate("lastForm.getAll('photo').length") == 2
        # Without room to save them, the page says so and still sends them.
        p.evaluate("store = () => Promise.reject(new Error('full')); 0")
        p.locator("[data-kind=gone]").click()
        p.locator("#photo").set_input_files([good])
        p.wait_for_function("document.getElementById('photohelp').textContent.includes('keep this page open')")
        p.locator("#send").click()
        p.wait_for_function("lastForm.getAll('photo').length === 1 && document.getElementById('sent').textContent.startsWith('Sent.')")
        assert not p.errors, p.errors
        p.context.close()

        # Saved photos the phone has thrown away are reported once, and the log can still go.
        p = visit()
        p.goto(url + "#" + OPEN["code"])
        p.locator("[data-kind=gone]").click()
        p.locator("#photo").set_input_files([good])
        p.wait_for_function(shown, arg=1)
        p.evaluate("code => store('readwrite', (s) => s.delete('draft-' + code))", OPEN["code"])
        p.reload()
        p.wait_for_function("document.getElementById('problem').textContent.includes('lost your saved photos')")
        p.locator("#send").click()
        p.wait_for_function("document.getElementById('sent').textContent.startsWith('Sent.')")
        assert not p.errors, p.errors
        p.context.close()

        # A draft for a building that has since been solved is cleared.
        p = visit()
        p.goto(url + "#" + DATA[0]["code"])
        p.locator("[data-kind=gone]").click()
        p.locator("#photo").set_input_files([good])
        p.wait_for_function(shown, arg=1)
        p.goto(url.replace("hunt.html", "solved.html"))
        assert p.evaluate("localStorage.getItem('upd-hunt-draft')") == "{}"
        p.wait_for_function("store('readonly', (s) => s.getAllKeys()).then((k) => k.length === 0)")
        p.context.close()

        # A photo that stays heavy is squeezed under the limit for one log.
        p = visit()
        p.goto(url)
        size = p.evaluate("""async () => { const c = document.createElement('canvas'); c.width = 4000; c.height = 3000;
            const g = c.getContext('2d'), d = g.createImageData(4000, 3000), w = new Uint32Array(d.data.buffer);
            for (let i = 0; i < w.length; i++) w[i] = Math.random() * 2 ** 32 | 0xff000000;
            g.putImageData(d, 0, 0); const b = await new Promise((ok) => c.toBlob(ok, 'image/jpeg', .9));
            return (await shrink(b)).size; }""")
        assert 0 < size <= 1_500_000, size
        p.context.close()

        # A log saved by the older page, with one photo, still sends.
        p = visit()
        p.goto(url)
        p.evaluate("""async (code) => { const id = crypto.randomUUID();
            await store('readwrite', (s) => s.put(new Blob(['x'], { type: 'image/jpeg' }), id));
            localStorage.setItem('upd-hunt', JSON.stringify({[code]:
                {id, kind: 'gone', what: '', seen: '2026-12-26', note: '', nick: '', photo: true}})); }""", OPEN["code"])
        p.goto(url + "#" + OPEN["code"])
        p.reload()
        p.wait_for_function("document.getElementById('sent').textContent.startsWith('Sent.')")
        assert p.evaluate("lastForm.getAll('photo').length") == 1
        p.context.close()

        # Log a find, reload, and remove it.
        p = visit(permissions=["clipboard-read", "clipboard-write"])
        p.goto(url + "#" + OPEN["code"].lower())
        assert p.locator("#title").inner_text() == OPEN["title"]
        p.locator("[data-kind=found]").click()
        p.locator("#what").fill("   ")
        p.locator("#send").click()
        assert not p.locator("#done").is_visible(), "a blank find was accepted"
        p.locator("#what").fill("Annex <img src=x onerror=boom()> & more")
        p.locator("#nick").fill("sunny")
        p.locator("#send").click()
        message = p.locator("#message").input_value()
        for part in (OPEN["code"], OPEN["id"], "Found it", "Annex <img", "Credit: sunny"):
            assert part in message, part
        assert OPEN["id"] in p.locator("#github").get_attribute("href")
        # Sent without copying anything, and the other ways to send step aside.
        p.wait_for_function("document.getElementById('sent').textContent.startsWith('Sent.')")
        assert not p.locator("#other").is_visible() and not p.locator("#again").is_visible()
        assert p.evaluate("lastForm.get('osm') + lastForm.get('what')") == OPEN["id"] + "Annex <img src=x onerror=boom()> & more"
        # A lost signal keeps the log and its photo through a reload, then sends once.
        p.context.replies[:] = [None, None]
        p.locator("[data-kind=found]").click()
        p.locator("#photo").set_input_files({"name": "x.jpg", "mimeType": "image/jpeg", "buffer": b"not a photo"})
        p.wait_for_function("document.getElementById('problem').textContent.includes('be read')")
        p.locator("#photo").set_input_files("facility-preview.png")
        p.wait_for_function("document.querySelectorAll('#photos img').length === 1")
        p.locator("#send").click()
        p.wait_for_function("document.getElementById('sent').textContent.startsWith('Not sent yet')")
        first = p.evaluate("lastForm.get('id')")
        p.reload()
        p.wait_for_function("document.getElementById('sent').textContent.startsWith('Not sent yet')")
        assert p.evaluate("lastForm.get('id')") == first
        p.locator("#other summary").click()
        message = p.locator("#message").input_value()
        p.locator("#copy").click()
        p.wait_for_function("document.getElementById('copied').textContent.startsWith('Copied')")
        assert p.evaluate("navigator.clipboard.readText()").splitlines() == message.splitlines()
        p.locator("#again").click()
        p.wait_for_function("document.getElementById('sent').textContent.startsWith('Sent.')")
        photo = p.evaluate("""async () => { const f = lastForm.get('photo'), b = await createImageBitmap(f);
            return { type: f.type, size: f.size, side: Math.max(b.width, b.height), id: lastForm.get('id') }; }""")
        assert photo["type"] == "image/jpeg" and photo["id"] == first, photo
        assert 0 < photo["size"] < 3_000_000 and photo["side"] <= 1800, photo
        count = len(p.context.sends)
        p.reload()
        p.wait_for_timeout(300)
        assert len(p.context.sends) == count, "a sent log was sent again"
        # A refusal and a missed alert are both said plainly.
        refusals = [(429, {"error": "Too many"})]
        for replies, button, words in [
            (refusals, "#send", "Not sent: Too many"),
            ([(200, {"saved": True, "alerted": False})], "#again", "Saved, but"),
        ]:
            p.context.replies[:] = replies
            if button == "#send":
                p.locator("[data-kind=found]").click()
            p.locator(button).click()
            p.wait_for_function("w => document.getElementById('sent').textContent.startsWith(w)", arg=words)
            assert p.locator("#other").is_visible()
            # An unsent log can't be replaced by a new one.
            assert p.locator("#logging").is_visible() == words.startswith("Saved")
        p.locator("#back").click()
        assert "1 logged by you" in p.locator("#score").inner_text()
        p.locator("#todo").click()
        assert p.locator("#list button").count() == len(DATA) - 1
        p.locator("#todo").click()
        p.goto(url + "#" + OPEN["id"])
        p.reload()
        p.locator("#undo").click()
        assert not p.locator("#done").is_visible()
        # The other three answers don't demand a name.
        for kind in ("nosign", "gone", "blocked"):
            p.locator(f"[data-kind={kind}]").click()
            assert p.locator("#what").is_visible() == (kind == "nosign")
            p.locator("#send").click()
            assert p.locator("#done").is_visible(), kind
        assert not p.errors, p.errors
        p.context.close()

        # Near me sorts by distance, and a refusal says what to do.
        last = DATA[-1]
        p = visit(geolocation={"latitude": last["lat"], "longitude": last["lon"]}, permissions=["geolocation"])
        p.goto(url)
        p.locator("#near").click()
        p.wait_for_function("document.querySelector('#list i')")
        assert last["title"] in p.locator("#list button").first.inner_text()
        assert p.locator("#list i").first.inner_text() == "0 m"
        p.locator("#near").click()
        assert p.locator("#list i").count() == 0
        assert not p.errors, p.errors
        p.context.close()
        p = visit(permissions=[])
        p.goto(url)
        p.evaluate("navigator.geolocation.watchPosition = (ok, no) => { setTimeout(() => no({ code: 1 })); return 1; }")
        p.locator("#near").click()
        p.wait_for_function("document.getElementById('where').textContent.includes('Location is off')")
        assert p.locator("#near").get_attribute("aria-pressed") == "false"
        p.context.close()

        # Opened as a local file, it asks for no tiles and points to the website.
        p = visit()
        tiles = []
        p.on("request", lambda r: tiles.append(r.url) if "tile.openstreetmap" in r.url else None)
        p.goto(Path(root, "hunt.html").resolve().as_uri())
        assert p.locator("#offline").is_visible()
        p.locator("#list button").first.click()
        assert not p.locator("#logging").is_visible()
        p.locator("#back").click()
        assert p.locator(".pin").count() == len(DATA)
        p.wait_for_timeout(300)
        assert not tiles and not p.errors, (tiles[:1], p.errors)
        p.goto(url)
        assert not p.locator("#offline").is_visible()
        p.wait_for_timeout(300)
        assert tiles
        p.context.close()

        # A solved cache names its answer as text and takes no more logs.
        p = visit()
        p.goto(url.replace("hunt.html", "solved.html") + "#" + DATA[0]["code"])
        assert "<b>Test Hall</b>" in p.locator("#state").inner_text()
        assert "First found by sunny on 2026-12-27" in p.locator("#state").inner_text()
        for part in ("#logging", "#go", "#question", "#hintbox", "#undo"):
            assert not p.locator(part).is_visible(), part
        # A log made before it was solved stays readable and removable.
        p.evaluate("""code => localStorage.setItem('upd-hunt', JSON.stringify(
            {[code]: {kind: 'found', what: 'Early find', seen: '2026-12-26'}}))""", DATA[0]["code"])
        p.reload()
        assert "Early find" in p.locator("#message").input_value()
        p.locator("#undo").click()
        assert not p.locator("#done").is_visible()
        p.context.close()

        # Two tabs keep each other's logs, and Back never reopens a closed stop.
        p = visit()
        p.goto(url)
        q = p.context.new_page()
        q.goto(url)
        for tab, c in ((p, FRESH[0]), (q, FRESH[1])):
            tab.locator("#list button").nth(FRESH.index(c)).click()
            tab.locator("[data-kind=gone]").click()
            tab.locator("#send").click()
        q.locator("#back").click()
        q.wait_for_function("!document.getElementById('home').hidden")
        assert "2 logged by you" in q.locator("#score").inner_text()
        assert q.evaluate("location.hash") == ""
        q.go_forward()
        assert q.locator("#title").inner_text() == FRESH[1]["title"]
        q.locator("#back").click()
        q.wait_for_function("!document.getElementById('home').hidden")
        # Arriving by a shared link, the list button still works.
        q.goto(url + "#" + OPEN["code"])
        q.reload()
        q.evaluate("history.replaceState(null, '', location.href)")
        q.locator("#back").click()
        q.wait_for_function("!document.getElementById('home').hidden")
        p.context.close()

        # Without the map library or storage, the list and logging still work.
        p = visit()
        p.route("**/vendor/leaflet/**", lambda r: r.abort())
        p.add_init_script("Object.defineProperty(window, 'localStorage', { get() { throw new Error('blocked'); } })")
        p.goto(url + "#%E0%A4%A")
        assert "couldn't load" in p.locator("#map").inner_text()
        p.goto(url + "#" + OPEN["code"])
        p.locator("[data-kind=gone]").click()
        p.locator("#send").click()
        p.wait_for_function("document.getElementById('sent').textContent.startsWith('Sent.')")
        assert "No building there" in p.locator("#message").input_value()
        # With no storage and no signal it says to keep the page open, and can still send.
        p.locator("#undo").click()
        p.context.replies[:] = [None]
        p.locator("[data-kind=gone]").click()
        p.locator("#send").click()
        p.wait_for_function("document.getElementById('sent').textContent.includes('keep this page open')")
        p.wait_for_timeout(200)
        p.locator("#again").click()
        p.wait_for_function("document.getElementById('sent').textContent.startsWith('Sent.')")
        assert not p.errors, p.errors
        p.context.close()

        # A photo the browser lost is reported, never sent as a log without one.
        p = visit()
        p.goto(url)
        p.evaluate("""code => localStorage.setItem('upd-hunt', JSON.stringify({[code]:
            {id: crypto.randomUUID(), kind: 'gone', what: '', seen: '2026-12-26', note: '', nick: '', photo: true}}))""", OPEN["code"])
        p.goto(url + "#" + OPEN["code"])
        p.reload()
        p.wait_for_function("document.getElementById('sent').textContent.includes('lost the photos')")
        assert not p.context.sends and not p.errors
        p.context.close()
        browser.close()
        server.shutdown()
        print("Hunt logging, distance and fallbacks passed")


if __name__ == "__main__":
    check_data()
    check_page()

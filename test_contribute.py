"""Checks the contribution path: table errors, the row helper, moved totals and page links."""

import contextlib
import csv
import io
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from playwright.sync_api import sync_playwright

import contribute
import counts
from affiliation import classes
from facilities import model_query, read_table

HEAD = "\t".join(contribute.COLUMNS) + "\n"
GOOD = "w1\tsite\tShed\thttps://upd.edu.ph/\tInside the fence.\n"


def check_messages():
    assert set(contribute.CATEGORIES) == classes.keys()
    assert contribute.check_table(HEAD + GOOD)[0] == []
    for row, message in {
        "w1 site Shed https://upd.edu.ph/ Inside.\n": "Separate them with tabs",
        GOOD + GOOD: "already has a row on line 2",
        GOOD.replace("w1", "n1"): "must look like",
        GOOD.replace("site", "UP"): "category is 'UP'",
        GOOD.replace("https", "http"): "one https:// link",
        GOOD.replace("https://upd.edu.ph/", "https://a.ph/ https://b.ph/"): "one https:// link",
        GOOD.replace("site", "up").replace("https://upd.edu.ph/", "osm"): "university record",
        GOOD.replace("Inside the fence.", ""): "basis is empty",
        GOOD.replace("Shed", " Shed"): "remove spaces",
    }.items():
        found = contribute.check_table(HEAD + row)[0]
        assert len(found) == 1 and message in found[0] and "line" in found[0], (row, found)
    assert contribute.check_table(HEAD + GOOD + "\n\n")[0] == []
    assert "header must be" in contribute.check_table("id\tname\n")[0][0]
    # Facility detail rows need a building in the main table.
    rows = contribute.check_table(Path(contribute.TABLE).read_text())[1]
    without = [(n, r) for n, r in rows if r["osm_id"] != "w27261906"]
    found = contribute.check_facilities(without)
    assert found and all("w27261906" in p and "has no row" in p for p in found)
    # Reclassifying a facility takes one row; its detail rows may stay behind.
    changed = [(n, r | {"category": "site"} if r["osm_id"] == "w27261906" else r) for n, r in rows]
    assert contribute.check_facilities(changed) == []
    places, duplicates = contribute.snapshot()
    for key, message in {
        "w1": "no building or area",
        next(iter(duplicates)): "draws this building twice",
        "r20670730": "an area, not a building",
    }.items():
        found = contribute.check_places([(2, {"osm_id": key, "category": "up"})], places, duplicates)
        assert len(found) == 1 and message in found[0], found
    assert contribute.check() == ([], True)
    print("Table problems are named by line and explained.")


def check_helper():
    text = HEAD + GOOD
    row = ["w2", "site", 'The "Annex"', "https://upd.edu.ph/", "Sign seen."]
    added, old = contribute.with_row(text, row)
    assert old is None and added.startswith(text)
    assert [r["osm_id"] for _, r in contribute.check_table(added)[1]] == ["w1", "w2"]
    assert contribute.check_table(added)[1][1][1]["site_name"] == 'The "Annex"'
    # Editing an existing row leaves the others untouched, and a missing newline is repaired.
    edited, old = contribute.with_row(text.rstrip("\n"), ["w1", *row[1:]])
    assert old and edited.count("\n") == 2 and "Shed" not in edited
    # A refused row writes nothing.
    before = Path(contribute.TABLE).read_bytes()
    for args in (
        ["add", "w1", "site", "Shed", "https://upd.edu.ph/", "Basis."],
        ["add", "w258071367", "up", "", "https://upd.edu.ph/", "Basis."],
        ["add", "w258071367"],
    ):
        run = subprocess.run([sys.executable, "contribute.py", *args], capture_output=True, text=True)
        assert run.returncode and run.stderr and "Traceback" not in run.stderr, run
    assert Path(contribute.TABLE).read_bytes() == before
    # Generated searches have the same form as the recorded ones.
    recorded = [r["query"] for r in read_table("bim-search")]
    assert model_query("Quezon Hall") in recorded
    assert model_query('The "Annex"').split('"')[1] == "The Annex"
    print("The helper adds, edits and refuses rows safely.")


def check_totals():
    now = counts.measure()
    old = json.loads(json.dumps(now))
    old["categories"]["unknown"] += 1
    old["categories"]["up"] -= 1
    old["states"].pop("Boundary check")
    here = os.getcwd()
    with tempfile.TemporaryDirectory() as root:
        os.chdir(root)
        os.environ["GITHUB_STEP_SUMMARY"], kept = "summary.md", os.environ.get("GITHUB_STEP_SUMMARY")
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                counts.ci(old, now)
                assert json.loads(Path("counts.json").read_text()) == now
                assert "| categories: unknown |" in Path("summary.md").read_text()
                assert "| states: Boundary check | 0 |" in Path("summary.md").read_text()
                assert "categories: up" in Path("summary.md").read_text()
                assert "Large change" not in Path("summary.md").read_text()
                big = json.loads(json.dumps(now))
                big["categories"]["unknown"] += counts.LARGE + 1
                counts.ci(big, now)
                assert "Large change" in Path("summary.md").read_text()
                # With the live totals, only this change is listed.
                Path("summary.md").unlink()
                counts.ci(old, now, now)
                assert "No totals moved" in Path("summary.md").read_text()
                Path("bad.json").write_text("<html>")
                assert counts.live("bad.json") is None and counts.live("missing") is None
                assert counts.live("counts.json") == now
                Path("counts.json").unlink()
                try:
                    counts.ci(now | {"footprints": 1}, now)
                except SystemExit as stop:
                    assert "footprints" in str(stop)
                else:
                    raise AssertionError("A changed footprint total was accepted")
                assert not Path("counts.json").exists()
        finally:
            os.chdir(here)
            os.environ.pop("GITHUB_STEP_SUMMARY")
            if kept:
                os.environ["GITHUB_STEP_SUMMARY"] = kept
    print("Moved totals are reported, and changed footprints still fail.")


def prefilled(link, key):
    url = urlparse(link.get_attribute("href"))
    assert url.path.endswith("/up-diliman-maps/issues/new")
    query = parse_qs(url.query)
    assert query["osm_id"] == [key] and query["title"] == ["Building: " + key], query
    assert query["template"] == ["identify-building.yml"]


def check_pages():
    form = Path(".github/ISSUE_TEMPLATE/identify-building.yml").read_text()
    assert "id: osm_id" in form
    buildings = {r["osm_id"]: r for r in csv.DictReader(Path("buildings.csv").open())}
    unknown = next(k for k, r in buildings.items() if r["match"] == "unmatched")
    own = next(r for r in read_table("affiliations") if r["osm_id"] == "w27261906")
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for width in [1400, 768, 320]:
            context = browser.new_context(viewport={"width": width, "height": 800})
            p = context.new_page()
            errors = []
            p.on("pageerror", lambda e, sink=errors: sink.append(str(e)))

            def fits():
                assert p.evaluate("document.documentElement.scrollWidth") <= width, p.url

            p.goto(Path("buildings.html").resolve().as_uri())
            assert p.locator("#help").is_hidden()
            p.goto(Path("buildings.html").resolve().as_uri() + "#" + unknown)
            p.locator("#help").wait_for()
            assert "Know what" in p.locator("#ask").inner_text()
            prefilled(p.locator("#report"), unknown)
            p.locator("#help summary").click()
            fits()
            # An incomplete form makes no row, and the category is a deliberate choice.
            assert p.locator("#rowCategory").input_value() == ""
            p.locator("#editor button").click()
            assert p.locator("#made").is_hidden()
            p.locator("#rowCategory").select_option("site")
            p.locator("#rowName").fill('  The "Annex"\t shed ')
            p.locator("#rowSource").fill("https://upd.edu.ph/")
            p.locator("#rowBasis").fill("The sign names it.")
            p.locator("#editor button").click()
            assert "end of the table" in p.locator("#where").inner_text()
            p.locator("#copy").click()
            # Without clipboard access the row is selected for copying by hand.
            p.wait_for_function("document.querySelector('#copy').textContent!=='Copy row'")
            row = p.locator("#row").input_value()
            assert next(csv.reader([row], delimiter="\t")) == [
                unknown, "site", 'The "Annex" shed', "https://upd.edu.ph/", "The sign names it.",
            ]
            fits()
            # Changing an answer hides the outdated row.
            p.locator("#rowBasis").fill("Another reason.")
            assert p.locator("#made").is_hidden()
            # The map alone cannot make a building a UP facility.
            p.locator("#rowCategory").select_option("up")
            p.locator("#rowSource").fill("osm")
            p.locator("#editor button").click()
            assert p.locator("#made").is_hidden()
            # A building with its own row starts from that row.
            p.evaluate("location.hash='w27261906'")
            p.wait_for_function("document.querySelector('#rowCategory').value==='up'")
            p.locator("#help summary").click()
            p.locator("#editor button").click()
            assert "replace the line" in p.locator("#where").inner_text()
            made = next(csv.reader([p.locator("#row").input_value()], delimiter="\t"))
            assert made == [own[c] for c in contribute.COLUMNS]
            for page in ["review.html", "facilities.html"]:
                key = "w258071367"
                p.goto(Path(page).resolve().as_uri() + "#" + key)
                link = p.locator('a[href*="issues/new"]')
                link.wait_for()
                prefilled(link, key)
                fits()
            assert not errors, errors
            context.close()
            print("Contribution links and the row form passed at", width)
        browser.close()


if __name__ == "__main__":
    check_messages()
    check_helper()
    check_totals()
    check_pages()

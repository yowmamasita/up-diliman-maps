"""Regression tests for the original cohort, corrections and investigation tools."""

import csv
from collections import Counter
from pathlib import Path

from playwright.sync_api import sync_playwright

from counts import expected
from facilities import read_table

N = expected()


def read_csv(stem):
    with open(stem + ".csv", newline="") as f:
        rows = list(csv.DictReader(f))
    keyed = {r["osm_id"]: r for r in rows}
    assert len(keyed) == len(rows)
    return keyed


def check_data():
    review = read_csv("building-review")
    buildings = read_csv("buildings")
    remaining = read_csv("unresolved")
    assert {
        k for k, r in buildings.items() if r["category"] == "unknown"
    } == remaining.keys()
    assert len(remaining) == N["unresolved"]
    with open("source/review-baseline.tsv", newline="") as f:
        baseline = {r["osm_id"]: r for r in csv.DictReader(f, delimiter="\t")}
    # Every reviewed record keeps the category it had in the fixed baseline.
    assert baseline.keys() <= review.keys()
    # Anything added to the first review was provisional or reopened by newer evidence.
    reopened = {k: review.pop(k) for k in review.keys() - baseline.keys()}
    assert all(
        r["category"] in ("unknown", "site") and not r["previous"]
        for r in reopened.values()
    )
    # The explorer links each of these buildings to its review record.
    linked = {k for k, r in buildings.items() if r["category"] in ("unknown", "site")}
    assert linked <= review.keys() | reopened.keys()
    assert all(r["previous"] == baseline[k]["category"] for k, r in review.items())
    assert len(review) + len(reopened) == N["review_rows"]
    # The two exports agree on each unresolved record.
    assert all((review | reopened)[k] == r for k, r in remaining.items())
    assert all(r["previous_name"] == baseline[k]["name"] for k, r in review.items())
    assert all(r["category"] == buildings[k]["category"] for k, r in review.items())
    assert Counter(
        r["category"] for r in review.values() if r["previous"] == "unknown"
    ) == N["previous_unknown"]
    assert (
        sum(r["previous"] == "site" and r["category"] == "up" for r in review.values())
        == N["site_to_up"]
    )
    assert all(r["source"].startswith("https://") for r in review.values())
    assert all(
        r["category"] == "community"
        and r["building_tag"] in ("house", "terrace", "detached")
        and float(r["inside_pct"]) >= 90
        for r in review.values()
        if r["match"] == "form"
    )
    assert all(
        not r["barangay"]
        or r["barangay_link"].startswith("https://www.openstreetmap.org/relation/")
        for r in review.values()
    )
    table = {r["osm_id"]: r for r in read_table("affiliations")}
    for k, c in {
        "w97654154": "unknown",
        "w258071367": "up",
        "w1318092034": "unknown",
        "w794240137": "up",
        "w794301967": "up",
        "w794233012": "up",
        "w796842174": "housing",
        "w819635712": "housing",
        "w533535099": "external",
        "w526073423": "external",
        "w28843790": "site",
        "w258068877": "community",
        "w1380598360": "up",
        "w531365576": "site",
        "w794301954": "site",
        "w258067545": "site",
        "w83145381": "mixed",
        "w533535102": "external",
        "w82899354": "unknown",
        "w533534927": "mixed",
        "w126749350": "site",
        "w253852247": "site",
        "w536905255": "external",
        "w526073417": "external",
        "w532155410": "unknown",
    }.items():
        # The evidence table decides for a building that has its own row.
        if k in table:
            c = table[k]["category"]
        assert review[k]["category"] == c, (
            f"{k} is {review[k]['category']}, but should be {c}. "
            "The build no longer follows the evidence for it."
        )
    assert "demolished" in review["w97654154"]["pin_flags"]
    assert "Multiple" in review["w798231769"]["pin_flags"]
    if buildings["w118719657"]["category"] == "up":
        assert "w118719657" in review["w126749354"]["pin_flags"]
    assert sum(r["state"] == "Status unresolved" for r in remaining.values()) == N["states"].get("Status unresolved", 0)
    assert sum(r["state"] == "Conflict or lead" for r in remaining.values()) == N["states"].get("Conflict or lead", 0)
    assert sum(r["state"] == "Boundary check" for r in remaining.values()) == N["states"].get("Boundary check", 0)
    # An unapplied lead shows its evidence until someone resolves the building.
    lead = remaining.get("w531615708")
    if lead and lead["match"] == "unmatched":
        assert "Research lead" in lead["basis"]
        assert lead["source"].startswith("https://ovcpd")
    with open("source/oca.tsv") as f:
        links = [r["source"] for r in csv.DictReader(f, delimiter="\t")]
    assert len(links) == len(set(links))
    sheets = read_csv("facilities")
    # These hold while each building is still listed as a facility.
    if s := sheets.get("w798231769"):
        assert s["name"] == table["w798231769"]["site_name"]
        assert s["storey_conflict"] == "True"
    if s := sheets.get("w128739161"):
        assert s["name"] == table["w128739161"]["site_name"]
    assert buildings["w128739161"]["osm_name"] == "Espiritu Hall"
    if s := sheets.get("w794233012"):
        assert s["oca_ref"]
    if s := sheets.get("r5919077"):
        assert not s["oca_ref"]
    assert all(
        s["query"].startswith('"') and '"Diliman"' in s["query"]
        for s in sheets.values()
    )
    print("Verified prior cohort, evidence links, corrections and unresolved exports.")


def check_browser():
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for width in [1400, 768, 320]:
            p = browser.new_page(viewport={"width": width, "height": 845})
            errors = []
            p.on("pageerror", lambda e, sink=errors: sink.append(str(e)))
            p.goto(Path("review.html").resolve().as_uri())
            p.evaluate("document.fonts.ready")
            assert p.evaluate("document.documentElement.scrollWidth") == width
            assert p.locator("#rows tr").count() == 20
            p.locator("#scope").select_option("prior")
            assert p.locator("#rows tr").count() == min(20, N["previous_unknown"]["up"])
            p.locator("#totals button").nth(3).click()
            assert p.locator("#count").inner_text() == f"{N['unresolved']:,} footprints"
            p.locator("#next").click()
            assert p.locator("#page").inner_text().startswith("2 /")
            p.locator("#prev").click()
            p.locator("#grid").select_option(index=1)
            assert p.locator("#count").inner_text() == f"{N['largest_grid_cell']:,} footprints"
            p.locator("#reset").click()
            p.locator("#scope").select_option("lead")
            assert p.locator("#rows tr").count() == 20
            assert p.locator("#count").inner_text() == f"{N['lead_scope']:,} footprints"
            p.locator("#order").select_option(index=1)
            p.locator("#q").fill("zzzz-unfindable")
            assert "No matching" in p.locator("#record").inner_text()
            p.locator("#reset").click()
            p.locator("#totals button").nth(0).click()
            p.locator("#area").select_option("U.P. Campus")
            p.locator("#q").fill("Solidor")
            assert "demolished" in p.locator("#record").inner_text()
            assert p.evaluate("document.documentElement.scrollWidth") == width
            p.locator('#record a[href="buildings.html#w258071367"]').click()
            # Solidor is now a UP facility, so the explorer links to its sheet.
            p.locator('#info a[href="facilities.html#w258071367"]').wait_for()
            p.goto(Path("review.html").resolve().as_uri() + "#w258071367")
            p.wait_for_selector("#record")
            assert p.locator("#record h2").inner_text() == "Solidor Hall"
            # Provisional records keep the explorer's link back to the review.
            p.goto(Path("buildings.html").resolve().as_uri() + "#w794301954")
            p.locator('#info a[href="review.html#w794301954"]').click()
            p.wait_for_selector("#record")
            assert "Crafts and Interior Design" in p.locator("#record").inner_text()
            p.locator("#totals button").nth(4).click()
            p.locator("#q").fill("Espiritu")
            p.locator('#rows a[href="#w798231769"]').click()
            p.locator('#record a[href="facilities.html#w798231769"]').click()
            p.wait_for_selector("#plan")
            assert "Espiritu Hall" in p.title()
            p.goto(Path("buildings.html").resolve().as_uri() + "#unknown")
            assert p.locator("#buildings path:not(.dim)").count() == N["unresolved"]
            assert not errors, errors
            p.close()
            print("Review filters, map links and evidence passed at", width)
        browser.close()


if __name__ == "__main__":
    check_data()
    check_browser()

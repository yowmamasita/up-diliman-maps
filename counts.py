"""Record or check the snapshot counts that the regression tests compare against.

Run after build.py. New evidence moves most of these numbers, so CI runs
`python counts.py --ci`: it lists what moved in the job summary and lets the tests use
the new totals. Given the published counts.json as well, the list compares with the live
site, so it shows only this change. Contributors never have to edit counts.json. Totals that evidence cannot
move still fail. `python counts.py --write` refreshes counts.json.
"""

import csv
import json
import os
import sys
from collections import Counter
from pathlib import Path


# Evidence only relabels buildings. A move here means the map changed.
FIXED = ("footprints",)
# One building moves a total by one. An area row can move hundreds at once.
LARGE = 25


def rows(name):
    with open(name, newline="") as f:
        return list(csv.DictReader(f))


def measure():
    buildings = rows("buildings.csv")
    review = rows("building-review.csv")
    unresolved = rows("unresolved.csv")
    states = Counter(r["state"] for r in unresolved)
    grid = Counter(r["grid"] or "Unassigned" for r in unresolved)
    categories = Counter(r["category"] for r in buildings)
    return {
        "footprints": len(buildings),
        "categories": dict(sorted(categories.items())),
        "review_rows": len(review),
        "unresolved": len(unresolved),
        "previous_unknown": dict(
            sorted(Counter(r["category"] for r in review if r["previous"] == "unknown").items())
        ),
        "site_to_up": sum(
            r["previous"] == "site" and r["category"] == "up" for r in review
        ),
        "states": dict(sorted(states.items())),
        # The review page's "Conflicts or leads" scope also lists status questions.
        "lead_scope": states["Conflict or lead"] + states["Status unresolved"],
        "largest_grid_cell": max(grid.values()),
        "up_facilities": len(rows("facilities.csv")),
        "facility_edges": len(rows("facility-edges.csv")),
    }


def expected():
    return json.loads(Path("counts.json").read_text())


def flat(totals):
    for k, v in totals.items():
        if isinstance(v, dict):
            yield from ((f"{k}: {name}", n) for name, n in v.items())
        else:
            yield k, v


def moves(old, now):
    old, now = dict(flat(old)), dict(flat(now))
    return [
        (k, old.get(k, 0), now.get(k, 0))
        for k in dict.fromkeys([*old, *now])
        if old.get(k, 0) != now.get(k, 0)
    ]


def ci(old, now, published=None):
    """Report moved totals and accept them, unless the footprints themselves changed."""
    moved = moves(published or old, now)
    lines = ["### Building totals", ""]
    if moved:
        lines += ["| Total | Before | Now |", "|---|---|---|"]
        lines += [f"| {k} | {a:,} | {b:,} |" for k, a, b in moved]
        lines += ["", "This is a report, not an error. You don't need to update counts.json."]
    else:
        lines.append("No totals moved.")
    if any(abs(b - a) > LARGE for k, a, b in moved if k.startswith("categories")):
        note = "Large change: an area row may be relabelling many buildings. Review it closely."
        lines += ["", f"**{note}**"]
        print(f"::warning::{note}")
    report = "\n".join(lines) + "\n"
    print(report)
    if summary := os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(summary, "a") as f:
            f.write(report)
    if fixed := [k for k, _, _ in moves(old, now) if k in FIXED]:
        sys.exit(f"{', '.join(fixed)} moved. Evidence rows cannot do that, so check the map snapshot.")
    Path("counts.json").write_text(json.dumps(now, indent=2) + "\n")


def live(path):
    """The published totals, or None when they could not be downloaded."""
    try:
        totals = json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return None
    return totals if isinstance(totals, dict) and "categories" in totals else None


if __name__ == "__main__":
    now = measure()
    if "--ci" in sys.argv:
        ci(expected(), now, live(sys.argv[-1]))
    elif "--write" in sys.argv:
        Path("counts.json").write_text(json.dumps(now, indent=2) + "\n")
        print("Wrote counts.json")
    else:
        moved = moves(expected(), now)
        for k, a, b in moved:
            print(f"{k}: {a} -> {b}")
        if moved:
            sys.exit("Counts moved. If that is intended, run: python counts.py --write")
        print("Counts match counts.json")

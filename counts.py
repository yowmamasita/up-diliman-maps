"""Record or check the snapshot counts that the regression tests compare against.

Run after build.py. Any change to the evidence tables can move these numbers, so
`python counts.py --write` updates counts.json and the diff shows reviewers what moved.
"""

import csv
import json
import sys
from collections import Counter
from pathlib import Path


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


if __name__ == "__main__":
    now = measure()
    if "--write" in sys.argv:
        Path("counts.json").write_text(json.dumps(now, indent=2) + "\n")
        print("Wrote counts.json")
    else:
        old = expected()
        moved = {k: (old.get(k), v) for k, v in now.items() if old.get(k) != v}
        for k, (a, b) in moved.items():
            print(f"{k}: {a} -> {b}")
        if moved:
            sys.exit("Counts moved. If that is intended, run: python counts.py --write")
        print("Counts match counts.json")

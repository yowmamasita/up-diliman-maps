"""Add a building to the evidence table, or check the tables before a pull request.

    python contribute.py add w258071367 up "Solidor Hall" https://... "What the link shows."
    python contribute.py check

The basic checks need only Python. With requirements.txt installed, building IDs
are also checked against the map snapshot.
"""

import csv
import io
import re
import sys
from pathlib import Path

TABLE = "source/affiliations.tsv"
COLUMNS = ["osm_id", "category", "site_name", "source", "basis"]
CATEGORIES = ["up", "site", "housing", "external", "mixed", "community", "unknown"]
# These tables describe UP facilities, so each ID in them needs an "up" row.
FACILITY_TABLES = "annex bim-search roofs oca research surveys plans surfaces".split()
ONE_ROW_EACH = {"annex", "bim-search", "roofs"}


def parse(text, path, problems):
    """Return (line number, row) pairs, reporting rows with the wrong columns."""
    reader = csv.reader(io.StringIO(text, newline=""), delimiter="\t")
    header = next(reader, [])
    rows = []
    start = reader.line_num + 1
    for cells in reader:
        line, start = start, reader.line_num + 1
        if len(cells) != len(header):
            problems.append(
                f"{path} line {line}: found {len(cells)} columns, expected {len(header)} "
                f"({', '.join(header)}). Separate them with tabs, not spaces, and remove blank lines."
            )
        else:
            rows.append((line, dict(zip(header, cells))))
    return header, rows


def check_table(text):
    """Problems in the main table that can be found without the map snapshot."""
    problems = []
    header, rows = parse(text, TABLE, problems)
    if header != COLUMNS:
        return [f"{TABLE} line 1: the header must be {', '.join(COLUMNS)}."], []
    seen = {}
    for line, r in rows:
        key = r["osm_id"]
        where = f"{TABLE} line {line} ({key or 'no ID'})"
        if any(v != v.strip() for v in r.values()):
            problems.append(f"{where}: remove spaces at the start or end of a column.")
        if not re.fullmatch(r"[wr]\d+", key.strip()):
            problems.append(f"{where}: osm_id must look like w258071367 or r1749295.")
        if key in seen:
            problems.append(
                f"{where}: this ID already has a row on line {seen[key]}. Edit that row instead."
            )
        seen.setdefault(key, line)
        if r["category"] not in CATEGORIES:
            problems.append(
                f"{where}: category is '{r['category']}'. Use one of {', '.join(CATEGORIES)}."
            )
        if not re.fullmatch(r"osm|https://[^\s/]+\.\S+", r["source"].strip()):
            problems.append(
                f"{where}: source must be one https:// link, or osm when OpenStreetMap itself is the evidence."
            )
        elif r["category"] == "up" and (
            r["source"] == "osm" or "openstreetmap" in r["source"]
        ):
            problems.append(
                f"{where}: up needs a university record, not OpenStreetMap. Use site if there is none."
            )
        if not r["basis"].strip():
            problems.append(f"{where}: basis is empty. Say what the evidence shows.")
    return problems, rows


def check_facilities(rows, root=Path("source")):
    """Problems in the optional tables that add detail to UP facilities."""
    problems = []
    facilities = {r["osm_id"] for _, r in rows if r["category"] == "up"}
    for stem in FACILITY_TABLES:
        path = root / f"{stem}.tsv"
        _, extra = parse(path.read_text(), path, problems)
        seen = set()
        for line, r in extra:
            key = r["osm_id"]
            where = f"{path} line {line} ({key})"
            if key not in facilities:
                problems.append(
                    f"{where}: this building is not marked up in {TABLE}. "
                    "Remove this row, or mark the building up."
                )
            if stem in ONE_ROW_EACH and key in seen:
                problems.append(f"{where}: this ID appears twice in the table.")
            seen.add(key)
            if stem == "bim-search" and not r["hits"].strip().isdigit():
                problems.append(f"{where}: hits must be a whole number.")
    return problems


def snapshot():
    """Mapped shapes by ID, or None when the map libraries are not installed."""
    try:
        from affiliation import DUPLICATES
        from geography import read
    except ImportError:
        return None
    return {f.id: f for f in read() if f.geom.area > 0}, DUPLICATES


def check_places(rows, places, duplicates):
    """Problems that need the map: unknown IDs, duplicates and areas."""
    problems = []
    outline = places["r20670730"].geom
    for line, r in rows:
        key = r["osm_id"]
        where = f"{TABLE} line {line} ({key})"
        if key in duplicates:
            problems.append(
                f"{where}: OpenStreetMap draws this building twice. Use {duplicates[key]}."
            )
        elif key not in places:
            problems.append(
                f"{where}: no building or area has this ID in the map snapshot. Copy the ID from the explorer."
            )
        elif not outline.intersects(places[key].geom):
            problems.append(f"{where}: this is outside the mapped campus outline.")
        else:
            building = places[key].tags.get("building", "no")
            if r["category"] == "up" and building == "no":
                problems.append(
                    f"{where}: this is an area, not a building. Mark each building up separately."
                )
    return problems


def check(text=None):
    """Check every table. Returns the problems and whether IDs were checked."""
    problems, rows = check_table(Path(TABLE).read_text() if text is None else text)
    problems += check_facilities(rows)
    found = snapshot()
    if found:
        problems += check_places(rows, *found)
    return problems, bool(found)


def with_row(text, values):
    """Replace the row with this ID, or append one. Other lines stay as they are."""
    out = io.StringIO()
    csv.writer(out, delimiter="\t", lineterminator="\n").writerow(values)
    lines = text.splitlines(keepends=True)
    if not lines[-1].endswith("\n"):
        lines[-1] += "\n"
    for i, line in enumerate(lines):
        if line.split("\t")[0] == values[0]:
            old, lines[i] = line, out.getvalue()
            return "".join(lines), old
    return "".join(lines) + out.getvalue(), None


def main(args):
    if args == ["check"]:
        text = old = None
    elif len(args) == 6 and args[0] == "add":
        # Pasted text can carry line breaks and tabs, which would split the row.
        values = [" ".join(a.split()) for a in args[1:]]
        if not values[2]:
            sys.exit("Give the building a name, or a short description such as Storage shed.")
        text, old = with_row(Path(TABLE).read_text(), values)
    else:
        sys.exit(__doc__.strip())
    problems, checked_ids = check(text)
    if problems:
        print("\n".join(problems))
        sys.exit(
            f"\n{len(problems)} to fix." + (" Nothing was written." if text else "")
        )
    if text:
        Path(TABLE).write_text(text)
        if old:
            print("Replaced: " + old.rstrip("\n"))
        print(f"Saved {values[0]} in {TABLE}. Commit that file and open a pull request.")
    else:
        print("The evidence tables are ready.")
    if not checked_ids:
        print("Building IDs were not checked against the map. The pull request will do that.")


if __name__ == "__main__":
    main(sys.argv[1:])

# Contributing

Thanks for helping. Most contributions are **evidence about a building**: what it is and a link that shows it.

## Option A: no code

[Open an "I know this building" issue](../../issues/new?template=identify-building.yml). Give the building ID from the [explorer](https://yowmamasita.github.io/up-diliman-maps/buildings.html), what it is, and a link or a photo of its sign. A maintainer will turn it into a row.

## Option B: a pull request

1. **Find the building's ID**, e.g. `w258071367`. It appears in the [explorer](https://yowmamasita.github.io/up-diliman-maps/buildings.html) and the [review](https://yowmamasita.github.io/up-diliman-maps/review.html).
2. **Add or edit one row in [`source/affiliations.tsv`](source/affiliations.tsv).** It is tab-separated:

   | Column | Example |
   |---|---|
   | `osm_id` | `w258071367` |
   | `category` | `up`, `site`, `housing`, `external`, `mixed`, `community` or `unknown` |
   | `site_name` | `Solidor Hall` |
   | `source` | One `https://` link to the best evidence |
   | `basis` | One or two plain sentences: what the evidence shows and what it doesn't |

3. **For a new `up` row only**, also add a row to `source/annex.tsv` (the 2023 inventory match, or `uncertain`) and to `source/bim-search.tsv` (the search you ran and its result count). The facility atlas tests check for both.
4. **Rebuild and test:**

   ```sh
   .venv/bin/python build.py
   .venv/bin/python counts.py            # lists the totals your change moved
   .venv/bin/python counts.py --write    # if those moves are what you meant
   .venv/bin/python audit.py
   .venv/bin/python test_affiliation.py && .venv/bin/python test_facilities.py && .venv/bin/python test_review.py && .venv/bin/python test_site.py
   ```

   Commit `counts.json` with your change, so reviewers can see which totals moved. Don't commit the generated HTML, CSV or image files; CI builds them.
5. **Open the pull request.** Say what the building is and why you're sure.

## Evidence rules

These rules keep the map trustworthy. A pull request that breaks them will be asked to change.

- **`up`** needs a record that names or locates *this* footprint: a directory entry, the 2023 inventory, a plan label or a UP unit page.
- **`site`** is for association without such a record, e.g. a shed inside a fenced UP compound. Say what links it.
- **Proximity, barangay, the campus boundary line, residential building form and historic land use never establish UP affiliation.** A single map pin outside the footprint is a lead, not a match.
- **`unknown` is a valid answer.** Use it when the evidence is missing or conflicts.
- **Don't trace.** Look at imagery to identify a building, but never copy outlines from Google, Esri, Bing or UP's plan drawings. Geometry comes only from OpenStreetMap.
- **Never infer building heights from floor counts.**
- **Respect people.** Don't record household names, occupants or private details. Settlements are described only as areas, from published sources.
- **Keep warnings.** If a record is disputed, say so in `basis`. Don't silently overwrite it.

## Fixing the map geometry

Building outlines come from OpenStreetMap. Fix outlines and names [in OSM](https://www.openstreetmap.org/) itself, using your own survey or OSM-approved imagery, never Google. Then open an issue asking for a snapshot refresh, and a maintainer will update `source/diliman.osm.pbf`. A refresh changes IDs and outlines, so every matched record gets checked again.

## Code changes

Keep build scripts offline and reproducible. Add a regression test for each bug you fix. Run audit.py and all four test files before opening a pull request. Every push to `main` rebuilds the site and publishes it to GitHub Pages.

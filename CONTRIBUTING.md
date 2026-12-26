# Contributing

Thanks for helping. Most contributions are **evidence about a building**: what it is and a link that shows it.

Pick the route that suits you. All three start from a building in the [explorer](https://yowmamasita.github.io/up-diliman-maps/buildings.html#unknown), and all three need a free GitHub account.

## Option A: tell us (2 minutes, no code)

1. Click the building in the explorer.
2. Choose **Tell us in a short form**. The building's ID is already filled in.
3. Say what it is and add a link or a photo of its sign. A maintainer will turn it into a row.

The imagery viewer, review page and facility sheets have the same link.

## Option B: edit the table in your browser (no install)

1. Click the building in the explorer and open **Or edit the data yourself**.
2. Fill in the four boxes, choose **Make the row**, then **Copy row**.
3. Choose **Open the table on GitHub**. GitHub offers to make your own copy (a fork) the first time.
4. Paste the row at the end of the table, or replace the building's existing row if the page says so.
5. Choose **Commit changes** and open the pull request. Say why you're sure.

That one row is the whole contribution. You don't need to run anything, and you don't need to edit any other file. The automatic check tells you the line and the problem if something is wrong, and lists the totals your change moved.

![The explorer with a building selected and its new table row ready to copy](docs/row-builder.png)

## Option C: work on your own machine

Use this for several buildings at once. The helper needs only Python 3 and handles the tabs for you:

```sh
python3 contribute.py add w123456789 up "Building name" https://example.edu.ph/record "What the link shows, and what it doesn't."
python3 contribute.py check
```

Use your building's ID in place of `w123456789`. `add` replaces the row if the building already has one. Commit `source/affiliations.tsv` and open a pull request. To see your change on the map first, follow [Build it yourself](README.md#build-it-yourself). Don't commit the generated HTML, CSV or image files; the automatic build makes them.

## The columns

[`source/affiliations.tsv`](source/affiliations.tsv) is tab-separated, with one row per building:

| Column | What goes in it |
|---|---|
| `osm_id` | The building's ID, e.g. `w258071367` |
| `category` | `up`, `site`, `housing`, `external`, `mixed`, `community` or `unknown` |
| `site_name` | Its name, or a short description such as `Storage shed` |
| `source` | One `https://` link to the best evidence. `osm` means OpenStreetMap itself is the evidence, and can't support `up` |
| `basis` | One or two plain sentences: what the evidence shows and what it doesn't |

**Optional extras for `up` buildings.** You can also match the building to the 2023 inventory in `source/annex.tsv`, or record a search for building models in `source/bim-search.tsv` with the number of results you got. Without them the facility sheet says they haven't been checked yet.

## Evidence rules

These rules keep the map trustworthy. A pull request that breaks them will be asked to change.

- **`up`** needs a record that names or locates *this* footprint: a directory entry, the 2023 inventory, a plan label or a UP unit page. A sign on the building itself that names a UP unit or facility also counts. Say in `basis` what it reads, where you saw it and when. A banner, a gate sign or a sign on a neighbouring building is only a lead.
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

Keep build scripts offline and reproducible. Add a regression test for each bug you fix. Run `audit.py` and all six test files before opening a pull request. Every push to `main` rebuilds the site and publishes it to GitHub Pages.

## For maintainers

- **Building hunt:** logs and photos from the page arrive in a private Discord channel. Check each one, then add its evidence row. A building in `source/hunt.tsv` is marked solved once its evidence row gives it a category other than `unknown` or `site`. A `site` building closes only when `found_on` is filled in. It leaves the hunt if the category is `community` or `housing`. To credit the finder, fill in `found_by` (a nickname they agreed to) and `found_on`. Keep each `code` for good, because people share links to it. Never add a building that looks like a private home. Keep to the campus itself: no Philcoa, Krus na Ligas or Bureau of Animal Industry compound, even though the mapped line includes parts of them. Never reuse a removed `code`.
- The pull request's **Building totals** summary shows what moved. Check that it matches the claim. It is the only check on totals: CI accepts whatever the evidence produces, and warns when more than 25 buildings change category at once.
- To apply an issue, run `contribute.py add` with the reporter's evidence and put `Closes #123` in the pull request.
- `counts.json` can lag behind merged evidence without breaking anything. Refresh it now and then with `build.py`, then `counts.py --write`. A changed `footprints` total always fails, because evidence can't move it.
- A name in OpenStreetMap is shown before `site_name`. To show the reviewed name instead, add the ID to `REVIEWED_NAMES` in `affiliation.py`.
- Tests follow the evidence table, so they don't object to a new category or name. A few browser tests open landmark buildings such as Quezon Hall, Gonzalez Hall, Vinzons Hall and Solidor Hall. Reclassifying or rewording one of those may need a test update in the same pull request.

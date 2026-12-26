# UP Diliman campus map

An open map of every building on the University of the Philippines Diliman campus that records which ones are UP facilities and what evidence says so.

![Campus map with buildings coloured by use](docs/map-preview.jpg)

This is a community project. It is not affiliated with or endorsed by the University of the Philippines.

**[Open the building explorer](https://yowmamasita.github.io/up-diliman-maps/)**. It opens on the confirmed UP facilities. You can zoom in, search, and click any building to see its evidence. From there you can also open:
- the [building hunt](https://yowmamasita.github.io/up-diliman-maps/hunt.html), a phone page for visiting mystery buildings and logging what you find;
- the [imagery viewer](https://yowmamasita.github.io/up-diliman-maps/map-viewer.html), an OpenStreetMap base with drone imagery;
- the [evidence review](https://yowmamasita.github.io/up-diliman-maps/review.html);
- the [facility atlas](https://yowmamasita.github.io/up-diliman-maps/facilities.html);
- the [print map and downloads](https://yowmamasita.github.io/up-diliman-maps/map.html) (PDF, SVG, GeoJSON, CSV, DXF).

## Help wanted: what's left to do

There are 11,637 mapped footprints. 211 are confirmed UP facilities and **888 are still unresolved**. You can help even if you don't write code.

| # | Task | Size | Who can help |
|---|---|---|---|
| 1 | **Close the leads.** Each of these records has a clue but not enough evidence yet. Open [review.html](https://yowmamasita.github.io/up-diliman-maps/review.html), choose "Unresolved", then the "Conflicts or leads" filter. That filter also lists the 2 status questions from task 4. | 117 | Anyone with a browser |
| 2 | **Check the edge buildings.** These footprints sit across the campus boundary. Is each one UP, a neighbour, or neither? | 111 | Anyone |
| 3 | **Name the big unknown buildings.** 23 unresolved footprints are 300 m² or larger, e.g. the block between Romulo Hall and the School of Economics, the block north of DOST-ASTI, and the large roofs between Pael and the BAI compound. Most have no online listing at all; a few have only weak leads. | 23 | **People on campus** (a photo of a building sign is enough) |
| 4 | **Settle two status questions.** Is the former CASAA site gone? Is the Citimall block in use? | 2 | People on campus |
| 5 | **Check the held-back settlement buildings.** About 3,700 settlement footprints now count as community. Others were held back because they sit beside a school, office, research compound or housing area, or because the plan and the UP CIDS study differ. The `hold` column in [settlements.tsv](source/settlements.tsv) gives the reason for each. The largest groups are Pook Arboretum (132), RIPADA (100) and Pook Amorsolo (83). | 494 | Researchers |
| 6 | **Match the directory records.** 123 of the 315 entries in the [campus architect's directory](https://oca-upd-portal.netlify.app/buildings/upd) aren't linked from any row in `oca.tsv`, `review-pins.tsv` or `affiliations.tsv` yet. Some are demolished or planned; others have no pin, e.g. Music Annex, Engineering Library and the CVM buildings. | 123 | Anyone |
| 7 | **Recheck two doubtful records.** The east block of Atencio-Libunao Hall `w117041548` (is it Libunao Hall Bldg 2?) and the Community Affairs Building location. | 2 | Anyone |
| 8 | **Measure buildings on site.** Gonzalez and Vinzons need dated, dimensioned exterior drawings to check the footprints. No as-built BIM file has been found for any building. | 2+ | Architects, surveyors |
| 9 | **Fix OpenStreetMap upstream.** Add names you know first-hand to [OSM](https://www.openstreetmap.org/relation/20670730), then refresh the snapshot. | ongoing | OSM mappers |

## How to contribute

1. **Click a building** in the [explorer](https://yowmamasita.github.io/up-diliman-maps/buildings.html#unknown). Pink ones are unresolved.
2. **Choose "Tell us in a short form".** The building's ID is filled in for you. Say what it is and add a link or a photo of its sign.

That's all it takes. If you'd rather edit the data, the same panel makes the table row for you to paste into GitHub, with nothing to install. One row is a complete pull request. [CONTRIBUTING.md](CONTRIBUTING.md) has the steps.

Good evidence includes a UP web page, the [campus architect directory](https://oca-upd-portal.netlify.app/buildings/upd), the [2023 land-use plan](https://ovcpd.upd.edu.ph/plans-maps/), or a photo you took.

### The evidence rules

- **`up`** needs a record that names *this* building, such as a directory entry, inventory line, plan label or unit page, or a sign on the building itself.
- **`site`** (likely UP) covers an annex or shed inside a UP compound when no record names it.
- Being near a UP building, inside the campus line, in a barangay, or shaped like a house **never** makes a building UP.
- Don't trace from Google, Esri or other imagery or maps. Look, then cite. Never copy Google Maps data into OpenStreetMap.
- If the evidence is unclear, leave the building `unknown`. A wrong answer is worse than none.

## Build it yourself

The build needs Python 3.12 and [uv](https://docs.astral.sh/uv/).

```sh
uv venv --python 3.12
uv pip install -r requirements.txt
.venv/bin/python -m playwright install chromium
.venv/bin/python build.py          # about 30 seconds; writes the map, explorer, review and atlas
.venv/bin/python counts.py --ci    # lists the totals your change moved; no need to commit counts.json
.venv/bin/python audit.py
.venv/bin/python test_contribute.py && .venv/bin/python test_affiliation.py && .venv/bin/python test_facilities.py && .venv/bin/python test_review.py && .venv/bin/python test_site.py && .venv/bin/python test_hunt.py
```

Open `buildings.html` or `review.html` in a browser. [BUILD.md](BUILD.md) has the method, coordinates, sources and caveats.

## What's in here

| Path | What it is |
|---|---|
| `source/affiliations.tsv` | **The main evidence table**: one row per building or area rule (about 540), with category, name, source and reasoning. Buildings without a row inherit an area rule or a reviewed group, count as community when OSM tags them house, terrace or detached and at least 90% lies inside the campus line, or stay unresolved |
| `source/queue-review.tsv` | Research notes on unresolved buildings, including leads not yet applied |
| `source/oca.tsv`, `annex.tsv` | Matches to the campus architect directory and the 2023 building inventory |
| `source/groups.tsv`, `group-members.tsv` | Reviewed areas that OSM has no outline for, and the buildings in each. A row in `affiliations.tsv` wins over a group |
| `source/hunt.tsv` | The building hunt: which buildings to visit, the question and hint for each, and who found it |
| `source/settlements.*` | The settlement study, with the reason each remaining building is held back |
| `source/diliman.osm.pbf` | The OpenStreetMap snapshot everything is built from |
| `vendor/leaflet/` | An unchanged copy of the Leaflet map library, used by the viewer and the hunt |
| `site/index.html` | The imagery viewer, published on GitHub Pages as `map-viewer.html` |
| `*.py`, `*.template.html` | Build scripts and page templates |
| `contribute.py` | Adds a row to the evidence table, or checks the tables |
| `counts.json` | Last recorded totals. CI reports what moved |

## Licence

- **Code:** [MIT](LICENSE).
- **Map data and evidence tables:** based on © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Keep that attribution when you reuse them.
- **Map library:** [Leaflet](https://leafletjs.com/) 1.9.4 in `vendor/leaflet/`, [BSD 2-Clause](vendor/leaflet/LICENSE).
- **Font:** Source Sans 3 under the [SIL Open Font License](source/OFL.txt).
- **Roof crops** in `source/roofs/`: UP Department of Geography and UPRI via [OpenAerialMap](https://map.openaerialmap.org/), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- Google Maps, Overture and [Wikimapia](https://wikimapia.org/) (CC BY-SA) were used only to identify buildings. Research notes cite individual listings (a name, a place ID, a distance) as evidence. No geometry or bulk data from them is included.

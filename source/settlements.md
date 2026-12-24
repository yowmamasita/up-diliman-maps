# Unresolved settlement clusters on the UP Diliman outline

> **Applied on 24 December 2026.** The maintainer decided that reviewed settlement buildings count as community, and that the 2023 plan labels are enough to class Employees Village A and B and Pook Aguinaldo as housing. The result is in `source/groups.tsv` and `source/group-members.tsv`. The study below is unchanged and describes the state before that decision. The `hold` column in `source/settlements.tsv` explains each building that stays unresolved. The clusters were rebuilt with the same 6 m buffer; their numbers differ by one or two from those below.
>
> Pook Amorsolo followed after more research the same day. BUILD.md explains the split between the UP housing estate and the self-built units.

Scope: the 4,785 footprints that buildings.csv classed `unknown` before the 2026-12-20 second pass. source/settlements.tsv lists the records still unresolved on 2026-12-20; some may have been classified since. Counts below refer to the original grouping. I grouped them by a 6 m buffer union, which gives 24 clusters of 15 or more footprints. Footprints in smaller groups were attached to a named cluster when one lay within 50 m. The per-footprint grouping is in
`source/settlements.tsv`, with columns osm_id, community and subarea. It is an analyst grouping, not a mapped boundary. The working scripts were not kept.

| Community (analyst grouping) | Footprints | at_edge | Covering area polygon in snapshot |
|---|---:|---:|---|
| RIPADA (Pook Ricarte, Palaris, Dagohoy) | 1,257 | 12 | none; 28 sit in forest w1463400506/507 |
| Southern sector: Libis / Malinis / Botocan / Marilag | 1,159 | 23 | none; 105 in forest w1431889806 |
| Pechayan / Old Capitol Site incl. Hydraulics Compound | 878 | 0 | none; 63 in forest w1435814288 |
| Pook Arboretum (incl. STP and hydraulics edges) | 252 | 0 | 93 in w82998554 (UP Arboretum, landuse=forest), 46 in w1435814288 |
| Village A (looban) | 198 | 0 | none; 60 in forest w14358138xx |
| Pook Amorsolo, formal strip east of KNL | 148 | 0 | none; 59 in forest r19727782 |
| Pook Amorsolo south (C.V. Francisco), incl. Amorsolo SBUs | 120 | 0 | none; 56 in forest w1431889811 |
| San Vicente | 83 | 0 | none |
| Village B | 70 | 0 | none; 41 in forest w1435813850/851/846 |
| Krus na Ligas, west edge (Kabalitang St) | 58 | 13 | none |
| BLISS Garden | 44 | 0 | none |
| Purok Aguinaldo (SBUs) | 36 | 0 | none; 21 in forest w1431889813/814 |
| Daang Tubo edge | 20 | 14 | 7 in w255884376 (Daan Tubo Community), all at_edge |
| BAI / NDA side of Pael (large sheds; not a settlement) | 17 | 0 | none |
| Pael edge near BAI/NDA | 16 | 5 | none |
| Central campus (UP Tennis Club area; not a settlement) | 17 | 0 | w629328542 (a sidewalk way, not a site) |
| Scattered (no cluster within 50 m) | 412 | 44 | mostly none |

The southern sector splits roughly as follows: 395 footprints within 30 m of Botocan Road, 479 nearer the Pook Libis node and 285 nearer the Pook Malinis node. This is a proximity split, not a boundary.

Mapped-area check. `affiliation.py` only applies an area rule through a non-building polygon that exists in the snapshot and covers at least 90% of the footprint, with the footprint at least 90% inside the outline. I queried live Overpass on 2026-12-20 for residential and place polygons. It shows the same set as the snapshot: no landuse/residential or place polygon exists for RIPADA, Pechayan, the Arboretum settlements, Libis, Malinis, Botocan, Marilag, Village A/B, the Amorsolo strips, San Vicente, BLISS Garden or Aguinaldo. Where OSM has any area there, it is landuse=forest drawn over the settlement. A forest polygon must not carry a community rule. Every cluster below therefore needs one of two things before an area rule can apply:
- (a) a new OSM residential polygon in a later snapshot, or
- (b) a per-id rule built from source/settlements.tsv.

The 111 at_edge footprints would stay unresolved under either option.

Coordinate note: fs.pkl holds two copies of most features, offset by 2 to 14 m. Like geoms.pkl, I used the larger-area copy, which matches the buildings.csv latitude and longitude. Counts near cluster edges can shift by a few footprints.

## Primary sources used throughout

- **[LUDIP] UP Diliman LUDIP 2020–2038 report (23 May 2023)**, Figure 22, "Hazard Risk Assessment (Security, ISFs)", printed page 56: https://ovcpd.upd.edu.ph/wp-content/uploads/2026/04/UPD-LUDIP-Report-%E2%80%93-23-May-2023.pdf#page=64
  - A satellite map outlines the ISF clusters in yellow and labels them: Brgy. Culiat (Pael Compound), Pook Arboretum, RIPADA (Ripada, Palaris & Dagohoy), Brgy. Old Capitol Site (OCS), San Vicente (SBUs), Brgy. San Vicente, Pook CP Garcia, "Village C", Village B, Village A, Area 17, Pook Amorsolo, Pook Amorsolo (SBUs), Pook Malinis, Pook Libis, Brgy. Botocan, Purok Aguinaldo, Purok Aguinaldo (SBUs) and Pook Daan Tubo.
  - The counts are "9,787" ISFs: 6,327 in Brgy UP Campus, 394 in Brgy Botocan, 1,474 in Brgy Culiat (Pael Compound), 1,516 in Brgy Old Capitol Site and 76 in Brgy San Vicente.
  - The figure is credited "Source: Arcelo, et. al., SURP Plan 210.1 B", a planning class. CIDS calls its boundaries "inaccurate". It is a schematic, not a survey.
  - The page 57 text, printed page 57 (PDF page 65), proposes the "Temporary relocation site in Pook Marilag … with QC LGU" under a 25-year usufruct.
- **[QUAD] LUDIP Zoning Quadrants (May 2023)**, the same file as the project's zoning.pdf: https://ovcpd.upd.edu.ph/wp-content/uploads/2026/04/LUDIP-Zoning-Quadrants-%E2%80%93-May-2023.pdf
  - Page 2, Quadrant 1, labels the Pael and Old Capitol/hydraulics lobes "Temporary Areas with Informal Settler Families". It also marks "Indicative Location for PGH Diliman (for verification w/ UP System)". Key items include 1 Arboretum, 2 Sewage Treatment Plant, 3 National Hydraulic Center, 4 CMO (for verification), 11 University Wet Market, 12 Development Bank of the Philippines and 13 University Vicar (Petron).
  - Page 3, Quadrant 2: 88 Area 1, 89 Pook Palaris, 91 Pook Dagohoy and 96 Pook Ricarte. All sit in residential/mixed-use yellow, and no buildings are drawn for 89, 91 or 96.
  - Page 4, Quadrant 3: 107 San Vicente BLISS, 117 Hardin ng Doña Aurora, 124 Employees Village A and 125 Employees Village B.
  - Page 5, Quadrant 4: 194/195 Sikatuna Bliss Phase 1/2, 196 Barangay Krus Na Ligas, 197 Pook Amorsolo (row houses drawn along H.R. Ocampo and A. Malantic), 199 Pook Aguinaldo (Bungalow Housing), 201 Hardin ng Bougainvillea and 202 Hardin ng Rosas. Libis, Malinis, Botocan, Area 17 and Daang Tubo are not drawn; their land is zoned science and technology park or resource generation.
  - These sheets show proposed zoning, not settlement extents. The only explicit settlement label is the Quadrant 1 "Temporary Areas with ISFs".
- **[CIDS] Dovey & Recio (2024)**, *Informal Settlement on UP Diliman Campus*, UP CIDS Monograph 2024-01: https://cids.up.edu.ph/wp-content/uploads/2024/02/Informal-Settlement-on-UP-Diliman-Campus.pdf
  - PDF page = printed page + 13. Table 1 is on PDF pages 32–33 and lists sectors, settlements, 2015 populations and LUDIP zoning.
  - Its stated position: "In formal legal terms, all the campus settlements are illegal because they are on university land", with varying de facto tenure (PDF page 25).
- **[HOUSING] UPDate, "New housing rules for 2018"**: https://upd.edu.ph/new-housing-rules-for-2018/
  - "Of the 1,142 units under the Housing Office's jurisdiction, more than half are made up of low-cost housing in Pook Amorsolo and Amado Hernandez."
  - The project already cites this page for Area 1/2/3 and the Hardin estates.
  - The page refuses connections from outside PH; I fetched it via malolos.
- **[BRGY] Barangay U.P. Campus site, "Political Jurisdiction and Subdivisions"**: https://brgy-upcampus.weebly.com/political-jurisdiction-and-subdivisions.html
  - North sector: Pook Arboretum, Pook Francisco Dagohoy, Pook Artemio Ricarte, Pook Palaris, Pook Sumakwel (Area 1 and 3), Pook Sumakwel (Area 2).
  - South sector: Pook Gen. Emilio Aguinaldo (incl. Hardin ng Rosas and Bougainvillea), Pook Fernando Amorsolo, Pook Daang Tubo, Pook Carlos P. Garcia, Pook Amado V. Hernandez – Timog (U.P. Employees Village A incl. Hardin ng Doña Aurora), Pook Amado V. Hernandez – Hilaga (U.P. Employees Village B and Village C), Pook Libis / Libis (Annex), Pook Sikatuna Bliss, Area 17.
  - This is an unofficial-looking Weebly site and is undated. Use it for names only. Barangay jurisdiction does not establish use or tenure.
- **[P1395] Proclamation No. 1395 (25 Sep 2007)**: https://lawphil.net/executive/proc/proc2007/proc_1395_2007.html
  - It reserves 84,383 m² of UP land "known as Pook Ricarte, Pook Palaris, and Pook Dagohoy (RIPADA Areas)". Bounds: N University Valley Subdivision, S Katipunan Avenue, E Tandang Sora Avenue, W Dagohoy Street, with a metes-and-bounds technical description of Lot 42-C-8-B.
  - Uses: 37,820 m² for the C-5 Extension access highway, and 46,563 m² "as housing facilities for deserving and bonafide occupants, to include those active and retired UP employees presently residing in the said communities". MMDA is to implement.
- **[QCG] UP and QCG usufruct agreement, 19 June 2024**: https://up.edu.ph/up-and-qcg-agree-to-build-shelters-for-isfs-in-up-diliman/
  - It creates two temporary relocation sites. The "Pook Arboretum TRS" is about 12,236 m² and serves families affected by the UP-PGH Diliman project. The "Pook Marilag TRS" is about 36,175 m² and serves the May 2022 fire victims and Marilag families.
  - QCG builds and manages; UP provides the land.
- **[KNL] UP, "UP and Barangay Krus na Ligas: intersections of history"** (2019): https://up.edu.ph/up-and-barangay-krus-na-ligas-intersections-of-history/
  - RA 11454 authorizes the sale of 22.467 ha in Krus na Ligas to Quezon City.
  - "in 1977, UP destroyed some of the farmlands to construct the Pook Amorsolo housing project."
  - A UP faculty and employee housing project was built in 1991 on part of the former Daang Tubo community.

---

## 1. RIPADA: Pook Ricarte, Pook Palaris, Pook Dagohoy (NE; includes the OSM nodes "Fatima 2" and "Heartbreak Hill")

- **Footprints:** 1,257 (cluster C261 plus satellites), 12 at_edge. By centroid, 1,250 are in OSM barangay U.P. Campus and 7 in Matandang Balara; under the 90% overlap rule 1,246 are in U.P. Campus and 11 are unassigned. Streets crossing the cluster: Dagohoy, Ricarte, Pook Palaris, Fatima, Kristong Hari, Saint Francis, Santo Niño, E. Aguinaldo, Tandang Sora Ave.
- **What it is:** an informal settler community.
  - LUDIP Figure 22 lists "RIPADA (Ripada, Palaris & Dagohoy)" as an ISF cluster.
  - CIDS (PDF pages 97–103) describes Ripada as a collective name. Dagohoy is a small-lot grid that "appears to have been a site-and-services scheme"; Palaris "is essentially an extension of a curvilinear street network with low-density staff houses but becomes high-density and informal" toward Tandang Sora; and a 750 m informal commercial strip lines Tandang Sora. Population is about 5,700 (2015).
  - P1395 reserved the area for the C-5 access road and for housing of "bonafide occupants, … active and retired UP employees".
  - The planning key items are 89, 91 and 96, all in residential/mixed-use.
- **UP establishment?** No source names a UP facility here.
  - Some occupants are UP employees or retirees (P1395), and the Palaris northwest edge may contain UP staff houses continuous with Area 1 (CIDS). These are not identified individually.
  - RIPADA's status under P1395 (reserved for disposition through MMDA) differs from Housing Office housing. Whether P1395 was implemented is not established.
- **Mapped polygon:** none. P1395's technical description defines an 84,383 m² parcel. It could in principle be plotted from bearings, but the BLLM No. 4 tie and the datum would need checking. I did not plot it.
- **Recommended treatment:** community, via a per-id or new-polygon rule citing LUDIP Figure 22, with P1395 and CIDS as support. Basis, roughly: "UP's LUDIP lists RIPADA as an informal-settler cluster and a 2007 proclamation reserves the area for occupant housing. Individual occupants and current tenure are unverified." Hold back footprints northwest of Palaris Ugnayan Hall that adjoin Area 1 (w1379022554); the staff-housing edge is not defined there.
- **Not established:** the boundary with Area 1 housing. "Fatima 2" and "Heartbreak Hill" are OSM node names only (n13132056057, n5499199732); I found no UP or city source for them. I also found no source on whether P1395 parcels were titled to occupants.
- **Spot checks** (aerial checks):
  - **w306780831, w306780842, w794219643:** the OSM node "JIL Balara" (n4948301724, place_of_worship, Ricarte St) is within 3 m of all three. In aerial check it is a small building on the Tandang Sora frontage, and imagery cannot tell which outline is the church. The second pass classed w306780831 as external because the point lies inside it; the other two remain unresolved.
  - **w802333919:** the fast-food node "Kaindarya" lies 1.9 m outside it, so it is only a mixed-use lead.
  - **w306780675:** the largest footprint (219 m²) appears in an aerial check as a house-like building beside mixed and external classified neighbours. Area 1 housing lies 40 m to the southwest.
  - **w800961946:** in the core aerial check, dense residential.
  - Palaris Ugnayan Hall (w258073490, external), UP Bethany Baptist Church (w796297212, external) and the Pook Dagohoy Covered Court (w258068877, community) are already classified. No other civic POI is mapped in the cluster.

## 2. Pechayan / Old Capitol Site, including New Pechayan ("Hydraulics Compound") (NW, E 289970–290374, N 1620935–1621336)

- **Footprints:** 878 (C0), none at_edge. All 878 are in OSM barangay U.P. Campus, but LUDIP counts this cluster under Brgy. Old Capitol Site, so the barangay sources conflict.
- **What it is:** an informal settler community.
  - CIDS (PDF pages 42–44): "Pechayan (Old Capitol Site)" has old Pechayan near Commonwealth Ave. New Pechayan, also called "Hydraulics Compound", has expanded since 2011 across the compound to the sewage treatment plant in the NE, Pael in the NW and Culiat Creek in the SW. Population was about 6,000 old and 1,700 new (UNDP 2022).
  - LUDIP Figure 22 labels "Brgy. Old Capitol Site (OCS)". QUAD page 2 marks "Temporary Areas with Informal Settler Families" here.
- **UP establishment?** The cluster includes or abuts UP or other institutional sites, which must be kept out of any blanket rule:
  - STP and National Hydraulic Center: key items 2 and 3.
  - PCA buildings w539332896 and w82699844 (office=government).
  - UP Wet & Dry Market w83145380 (mixed).
  - DBP, Petron.
- **Mapped polygon:** none. 63 footprints sit in forest polygon w1435814288.
- **Recommended treatment:** community via a per-id rule citing CIDS and LUDIP Figure 22, excluding the Commonwealth Avenue frontage (the market/DBP/PCA strip) and everything within the STP/NHC compounds.
- **Spot checks:**
  - **w83145381** (1,001 m²; aerial check): a flat-roofed building on Commonwealth Ave next to the Petron station and UP Wet & Dry Market. OSM node n967510701 "DBP" (amenity=bank) lies 1.4 m outside it, and QUAD page 2 key item 12 lists "Development Bank of the Philippines". The second pass classed it as shared use, following the campus architect's lease record.
  - **w529409700, w529409701, w794741496:** the eatery node "Ate Bern Almusal" (n5665340821) is within 3 m; these are mixed-use leads on the market edge.
  - **w529409693, w529409691, w529409694, w529409695, w529409698, w529409935, w529409937:** within 15 m of the PCA Regions I–III and CAR Building or the PCA Building. Check whether they are inside the PCA compound before any community rule.
  - **w537593769** (core): an aerial check shows dense informal roofs.

## 3. Pook Arboretum, including the strips along Pael's north edge and Central Ave and the STP/hydraulics edge (NW)

- **Footprints:** 252 (C7, C9, C11, C21, C27, C32, C40), none at_edge. 93 are inside the UP Arboretum forest polygon w82998554 and 46 in w1435814288.
- **What it is:** an informal settler community.
  - LUDIP Figure 22 labels "Pook Arboretum". BRGY lists Pook Arboretum.
  - CIDS (PDF pages 35–38) describes four clusters: the main one along the southern edge, "effectively the northern edge of the Pael subdivision"; a Central Avenue strip; a northeast cluster "mixed with semiformal university staff housing", the planned UP-PGH site; and a southeast makeshift encampment. Population is 550 ISFs per UNDP 2021, and Rappler reports 650 families to be relocated for UP-PGH (https://www.rappler.com/moveph/up-board-regents-lifts-arboretum-protected-status-pgh-project/).
  - QCG: a 12,236 m² Pook Arboretum TRS was agreed in 2024. Its location and footprints are not identified in the snapshot.
- **UP establishment?** Mixed:
  - The UP Sewage Treatment Plant compound (w526073423 is already classified external, as "UP Sewage Treatment Plant") holds unresolved structures inside its fence: w526073417, w526073421, w532155404, w796875929, w526073419 and w796875930. Aerial imagery shows w526073421 as a roofed structure within the walled plant. These are likely plant structures, not settlement. The second pass classed w526073419, w526073421 and w532155404 as external; the others remain unresolved.
  - The OSM node "National Hydraulic Research Center" (n255066200) is 21–36 m from the C27 footprints w796876026, w796876033, w796876027, w796876034 and w796876020. aerial check shows small houses under trees, but the compound edge is not settled. Keep these unknown until the NHRC compound is delimited.
  - CIDS says the NE cluster includes UP staff housing in fenced compounds, so a blanket rule on w82998554 would sweep in staff housing and plant structures. **Do not attach a rule to w82998554.**
- **Mapped polygon:** none suitable. w82998554 is the forest.
- **Recommended treatment:** community per-id only for the Pael-edge and Central Ave strips (C7, C9, C11, C21; aerial checks show informal houses), citing CIDS and LUDIP Figure 22. Keep the STP, NHRC and PGH-site footprints unknown or treat them separately.
- **Spot check:** w526067623 (388 m², C7) has a white roof with a dome-like feature at the Pael edge. Imagery does not show a chapel or school sign, so it remains a non-residential lead, unconfirmed.

## 4. Pael edge and the "BAI / NDA" sheds (NW, around 289850, 1621270–1621450)

- **Footprints:** C3 (17) plus C1 (16).
- **C3:** w529392690, w529392691, w529392689, w524809367, w524809368, w524809370 (854, 810, 715, 577, 441, 242 m²). aerial check shows long-span rusty roofs in rows, shed- or barn-like, between Pael and the BAI Compound (w1303817258, community). The National Dairy Authority building w299412793 is nearby. They are not houses, but the operator is **not established**; the BAI/NDA name rests on proximity only. Keep them unknown, leads: BAI, NDA.
- **C1** (16 footprints in the original grouping, listed as "Pael Subdivision edge near BAI/NDA" in source/settlements.tsv): small houses on the Pael edge in an aerial check. Neighbouring w529392633–w529392640 are already community. Eleven of the 16 partly overlap the Pael polygon w1101844954, and five would still fail the 90% university-outline rule if it were extended.

## 5. Village A and Village B ("Pook Amado V. Hernandez"; central)

- **Footprints:** Village A looban 198 (C88), Village B 70 (C95), all in barangay U.P. Campus.
- **What it is:** both, in layers.
  - **Housing:** QUAD page 4 key items 124 "Employees Village A" and 125 "Employees Village B". BRGY: "U.P. Employees Village A/B". HOUSING: more than half of the 1,142 Housing Office units are "low-cost housing in Pook Amorsolo and Amado Hernandez". An address "Plaza Amado Hernandez Street, Village A" appears in a search snippet, which supports Amado Hernandez = Village A/B; this is inference.
  - **Informal:** CIDS (PDF pages 56–60) says the area "was initially developed as formal staff housing", single-floor row houses with informal additions, and a "looban" of self-built housing behind "the formal housing for UP employees". A May 2022 fire displaced 105 families. LUDIP Figure 22 lists Village A and Village B as ISF clusters.
- **UP establishment?** UP employee housing for the formal rows; the looban is informal.
- **Mapped polygon:** none for the unresolved ones. However, **w140796247**, a generic landuse=residential at about 291441, 1620474, already classes 181 neighbouring Village A footprints as community ("Mapped residential area"). That may be inconsistent with key item 124 and the parent should review it.
- **Recommended treatment:** do not apply a single rule.
  - The large regular blocks along Village B street (e.g. w794285662, w794285663, w794285668, w794285669, w794285671; aerial check) match the formal row-house blocks and are candidates for housing, citing QUAD page 4 item 125 and HOUSING.
  - Looban footprints (C88 interior) are community citing CIDS.
  - The split needs a per-footprint judgement or a parcel source. Until then keep unknown, or use housing with "includes informal additions" wording like the Area 2 rule.
- **Spot checks:**
  - **w794285667** (546 m²): the "IsKape" cafe point lies in w794285665, 2.6 m away, so it is not a lead for this footprint.
  - **w692895887** (374 m², C88, aerial check): a house compound, no civic signs.
  - The Village A Basketball Court (w798248823, pitch) is mapped near w692895885, w692895883, w531622403, w531616968, w531616969 and w531622402. Check whether any of these is the court roof.

## 6. Pook Amorsolo: formal rows and Amorsolo SBUs (south of C.P. Garcia, east and south of KNL)

- **Footprints:** east strip 148 (C151, C148); southern C.V. Francisco strip 120 (C125). All in U.P. Campus.
- **What it is:** UP employee housing with informal extensions.
  - QUAD page 5 key 197 "Pook Amorsolo" draws the row houses along H.R. Ocampo, A. Malantic and C.V. Francisco.
  - CIDS (PDF pages 67–68): "a subdivision for staff housing … constructed on the traditional farmland of KNL residents in 1970 … These properties are owned and rented out by the University, but partially constructed by residents."
  - HOUSING: Pook Amorsolo is the largest Housing Office low-cost estate. KNL: "in 1977, UP … construct[ed] the Pook Amorsolo housing project".
  - The project already classes one Amorsolo duplex, w798194064, as housing from QUAD page 5.
  - Separately, the "Amorsolo SBUs" (self-built units, settled since 2014) on the SW edge opposite Lambak are informal: CIDS PDF pages 75–76 and LUDIP Figure 22 "Pook Amorsolo (SBUs)".
  - Area 17 (CIDS PDF pages 69–70), the informal settlement east of the strip, is already community through r17875743 (residential=irregular_settlement). None of my members fall inside it.
- **UP establishment?** The formal rows are UP housing.
- **Mapped polygon:** none for the strips. The KNL and Amorsolo blocks to the west are covered by generic polygons w799346048–w799346091 (community). Check whether any of these covers Amorsolo formal rows; w799346053 and w799346054 lie closest to the H.R. Ocampo strip.
- **Recommended treatment:**
  - Housing for the formal row footprints of C151, C148 and C125, citing QUAD page 5 item 197, with CIDS and HOUSING as support, following the w798194064 precedent.
  - Community for the SBU scatter behind the rows. The SBU edge (SW end of C125) needs per-footprint review.
- **Spot checks:**
  - **w531617021:** "Pook Amorsolo Branch Library" (n13174876059, operator Quezon City Public Library) is within 3 m; w531617020, w692895840 and w798260274 are within 15 m. Classify as external if the library outline is confirmed (aerial check shows a small building at the road).
  - **w692895889** (126 m²): "UP Beach House" restaurant point lies inside it; the second pass classed it as shared use. It sits at the C.P. Garcia / C.V. Francisco corner. The QC directory gives the Barangay UP Campus hall address as "C.P. Garcia Avenue cor. C.V. Francisco Street, Pook Amorsolo" (https://quezoncity.gov.ph/brgy-directory/up-campus/). The adjacent w692895840, w798260274 and w798260275 (aerial check: a blue-roofed and a green-roofed building) are candidates for the barangay hall. Which outline is the hall is not established.
  - **w530228697** (409 m², aerial check): row-house roofs on the strip, no civic sign.

## 7. Southern sector: Libis, Malinis, Botocan, Marilag (including OSM nodes "Area 5", "Area 6", "Lambak 6-B")

- **Footprints:** 1,159 (C122, C124 and satellites), 23 at_edge. By centroid, 1,095 are in U.P. Campus, 56 in Krus na Ligas, 6 in Loyola Heights and 2 in Botocan; under the 90% overlap rule 1,091 are in U.P. Campus, 51 in Krus na Ligas, 1 in Loyola Heights and 16 are unassigned. Rough split: Botocan Road strip 395, nearer the Libis node 479, nearer the Malinis node 285.
- **What it is:** informal settler communities plus a UP–QC relocation site.
  - **Libis** (CIDS PDF pages 80–82): about 4 ha, with a 2007–2010 site-and-services strip for displaced campus residents and two covered courts.
  - **Malinis** (PDF pages 78–80): a linear settlement behind Mapagkumbaba Road. CIDS dates it from 2015, while a Lupang Hinirang snippet says 1989; the dates conflict.
  - **Botocan** (PDF pages 82–84): a strip along Botocan Road with a plaza, a "Barangay Hall and church" and a covered court.
  - **Marilag** (PDF pages 76–78): a 2020–2023 resettlement scheme. LUDIP page 57 and QCG make it a QC-managed temporary relocation site on UP land (36,175 m²).
  - LUDIP Figure 22 labels Pook Libis, Pook Malinis and Brgy. Botocan.
- **UP establishment?** No. Marilag is UP land under usufruct to QCG, not a UP facility. Camp Karingal (external) borders the sector.
- **Mapped polygon:** none for the settlements. The existing rules cover the Pook Libis court (w260579206), the Botocan Road court (w798245713) and Sikatuna BLISS I/II. 105 footprints sit in forest w1431889806.
- **Recommended treatment:** community per-id citing CIDS and LUDIP Figure 22, after handling these exclusions:
  - **w800189343:** about 69% inside Camp General Tomas Karingal (w126772311, external), below the 90% rule. Keep it unresolved unless a record ties it to the camp.
  - **w1111310953:** against the Camp Karingal fence near the Botocan tip (aerial check). Unclear whether it is camp or settlement.
  - **The Botocan Road at_edge footprints:** many overlap Xavierville houses outside the line. For example, w260707267 is 1.48% inside and aerial check shows it on a large detached house across Botocan Road. Leave them unresolved.
  - The Marilag footprints are not located in the snapshot. "Marilag Street" hits near E 2908xx are in UP Village, a different place.
- **Spot checks:**
  - **w530211403** (100 m², aerial check): beside the Pook Libis covered court. A non-residential lead, possibly a chapel or hall; unconfirmed.
  - **w529630195** (Malinis): an aerial check shows informal houses.
  - The Botocan "Barangay Hall and church" in CIDS is not located. The OSM "Bulwagang Pambarangay ng Botocan" node (n10168315479, 291361, 1619050) is off-campus at V. Luna Ext; the nearest unresolved footprint is 43 m away.
- **Not established:** "Area 5" (n7204984785), "Area 6" (n7950000387) and "Lambak 6-B" (n11378697446) are OSM place nodes only. Lambak 6-B presumably relates to Sitio Lambak (CIDS PDF pages 73–74, part of barangay KNL), but that is unconfirmed. LUDIP attributes 394 ISFs to Brgy. Botocan, while OSM puts almost all of the strip in U.P. Campus.

## 8. Krus na Ligas west edge (Kabalitang Street)

- **Footprints:** 58 (C73), 13 at_edge. 53 have their centroid in barangay Krus na Ligas; 38 meet the 90% overlap rule used by review.py.
- **What it is:** part of Barangay Krus na Ligas, a pre-university settlement.
  - KNL: RA 11454 authorizes sale of 22.467 ha to QC.
  - CIDS PDF pages 63–67.
  - QUAD page 5 item 196 "Barangay Krus Na Ligas".
  - The project already cites a QC source for Kabalitang St community context (w290918039).
- **Mapped polygon:** none; the KNL generic polygons w7993460xx stop short of this western strip.
- **Recommended treatment:** community per-id citing the KNL article, or the existing Kabalitang St QC source.
- **Spot checks:**
  - **w260586455** (396 m², aerial check): a large building beside Maginhawa and Malingap Streets, almost entirely outside the university line. Use unidentified.
  - Diliman Bible Church (w259008211) and the Watsons node (near w290918041) are adjacent; check w290917915, w290911810 and w290917866 against the church outline.
  - **w794285665:** contains the "IsKape" cafe point; see Village B.

## 9. San Vicente and BLISS Garden (SW, near University Ave)

- **San Vicente:** 83 footprints (C54); 73 have their centroid in barangay San Vicente and 72 meet the 90% overlap rule.
  - LUDIP Figure 22 labels "Brgy. San Vicente" and "San Vicente (SBUs)". CIDS PDF pages 47–51 describe San Vicente and Manatili (riverside, north of the creek).
  - Whether C54 is San Vicente proper or Manatili is not established.
  - Community facilities nearby are already external: San Vicente Elementary School buildings w532181560–62 and the health post w532181563.
  - The unresolved neighbours of the school relation r14867690 (w533361072, w260405243, w533361196, w804177240, w532181554, w533361065) need checking against the school ground. w533361065 is also at least 50% inside the CHED polygon w83145382.
  - aerial check shows dense informal roofs north of the school.
  - Recommendation: community per-id citing CIDS and LUDIP Figure 22, excluding the school and CHED edge.
- **BLISS Garden:** 44 footprints (C56).
  - CIDS PDF pages 51–52: settled since the 1980s "by gardeners and drivers of BLISS residents", "contained behind a fence between the avenue and a staff housing project (SV BLISS)".
  - aerial check shows informal houses north of the U.P. Bliss outline.
  - Recommendation: community per-id citing CIDS. Do not extend the U.P. Bliss (w229914416) rule, which describes a formal development.
  - w535482895, w537577788 and w535482896 adjoin the multifaith place of worship w532181747 (already community); check them.

## 10. Purok Aguinaldo SBUs and the Daang Tubo edge (SE)

- **Aguinaldo:** 36 footprints (C220 and satellites).
  - LUDIP Figure 22: "Purok Aguinaldo (SBUs)". CIDS PDF pages 89–90: a low-density settlement since about 2007 "within a forest on the edge of farmland", in an area "otherwise developed as staff housing" (QUAD page 5 item 199, Pook Aguinaldo bungalow housing).
  - aerial check: scattered small houses in trees.
  - Recommendation: community per-id citing LUDIP Figure 22 and CIDS. Keep the formal Aguinaldo bungalows (several already "form" community, e.g. w117163461) separate; they arguably belong under housing (QUAD item 199), which is a review point for the parent.
- **Daang Tubo edge:** 20 footprints, 14 at_edge (15 with their centroid in Loyola Heights; 6 meet the 90% overlap rule).
  - These are along the boundary next to w255884376 (Daan Tubo Community, already community). w531171173 (aerial check) sits in the dense Daang Tubo fabric.
  - They are edge cases and stay unresolved under the 90% rule.
  - CIDS PDF pages 90–93 mentions a day-care centre and basketball court forming the settlement's plaza; I did not locate them among unresolved footprints.

## 11. Not settlements (for completeness)

- **The 17 central-campus footprints near the UP Tennis Club** (w258064458, w258064459, w794233019–w794233032, w537376488) lie within the area outlined by the sidewalk way w629328542. They are not settlement; the second pass could not identify most of them as buildings, and they stay unresolved.
- **412 scattered footprints** have no cluster within 50 m. These belong to the per-building batches, not an area rule.

## What is not established (summary)

- **Settlement boundaries.** No surveyed boundary exists in any source I found. LUDIP Figure 22 is a class schematic, and the QUAD sheets show zoning.
- **Village A/B and Amorsolo.** I found no source that separates formal UP housing from informal additions per footprint.
- **Barangay attribution.** LUDIP and OSM attribute Pechayan and Botocan to different barangays.
- **The Arboretum and Marilag TRS.** Their locations and footprints are not identified.
- **Unidentified non-residential structures.** The C3 shed operator, and which outline is the Barangay UP Campus hall, the Botocan hall or chapel or the Libis second court. JIL Balara is now w306780831.
- **Inaccessible source.** The Lupang Hinirang communities page (https://lupanghinirang.upd.edu.ph/sections/communities/, already cited by the project) refused connections from every route I tried. I used it only through search snippets ("Ang Pook Malinis ay naitatag nong 1989 …"; "35.76 na ektarya … Pook Ricarte, Dagohoy at Palaris").

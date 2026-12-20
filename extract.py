"""Trim the Philippines PBF to a small, reusable local extract."""

import sys
from pathlib import Path

import osmium as osm

src = sys.argv[1]
source_date = osm.io.Reader(src).header().get("osmosis_replication_timestamp")
if source_date != Path("source/snapshot.txt").read_text().splitlines()[0]:
    raise ValueError("Check snapshot.txt and landmark IDs before changing extracts")
tracker = osm.IdTracker()
for node in osm.FileProcessor(src, osm.osm.NODE):
    if 121.031 < node.lon < 121.09 and 14.628 < node.lat < 14.673:
        tracker.add_node(node.id)
print("Local nodes", len(tracker.node_ids()), flush=True)
for way in osm.FileProcessor(src, osm.osm.WAY).with_filter(tracker.contains_filter()):
    tracker.add_way(way.id)
print("Ways", len(tracker.way_ids()), flush=True)
for rel in osm.FileProcessor(src, osm.osm.RELATION).with_filter(
    tracker.contains_filter()
):
    if rel.tags.get("type") == "multipolygon":
        tracker.add_relation(rel.id)
tracker.complete_backward_references(src, relation_depth=1)
with osm.SimpleWriter("source/diliman.osm.pbf", overwrite=True) as out:
    for obj in osm.FileProcessor(src).with_filter(tracker.id_filter()):
        out.add(obj)

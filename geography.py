"""Read unstyled, WGS84 OpenStreetMap features in local metric coordinates."""

from dataclasses import dataclass

import osmium as osm
from pyproj import Transformer
from shapely import Point, from_wkb, make_valid, transform

project = Transformer.from_crs(4326, 32651, always_xy=True)
inverse = Transformer.from_crs(32651, 4326, always_xy=True)


@dataclass
class Feature:
    id: str
    tags: dict
    geom: object

    @property
    def name(self):
        return self.tags.get("name", "")


def read():
    factory = osm.geom.WKBFactory()
    for obj in (
        osm.FileProcessor("source/diliman.osm.pbf")
        .with_locations()
        .with_areas()
        .with_filter(osm.filter.EmptyTagFilter())
    ):
        if obj.is_node():
            g = Point(obj.lon, obj.lat)
            key = "n" + str(obj.id)
        elif obj.is_area():
            g = from_wkb(factory.create_multipolygon(obj))
            key = ("w" if obj.from_way() else "r") + str(obj.orig_id())
        elif obj.is_way() and len(obj.nodes) > 1:
            try:
                g = from_wkb(factory.create_linestring(obj))
            except (osm.InvalidLocationError, RuntimeError) as err:
                print(obj.id, err)
                continue
            key = "w" + str(obj.id)
        else:
            continue
        g = transform(g, project.transform, interleaved=False)
        if not g.is_valid:
            g = make_valid(g)
        if not g.is_empty:
            yield Feature(key, dict(obj.tags), g)

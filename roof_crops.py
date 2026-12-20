"""Optional reproduction of the 700 px roof crops from OpenAerialMap GeoTIFFs."""

import csv
import json
import sys
from pathlib import Path

import rasterio
import shapely as sh
from PIL import Image
from rasterio.windows import from_bounds

from geography import project


def window(geom):
    x, y, x2, y2 = geom.bounds
    span = max(x2 - x, y2 - y) + 24
    return (x + x2 - span) / 2, (y + y2 + span) / 2, span


if __name__ == "__main__":
    feats = {
        f["id"]: f
        for f in json.loads(Path("buildings.geojson").read_text())["features"]
    }
    for row in csv.DictReader(
        Path("source/roofs.tsv").read_text().splitlines(), delimiter="\t"
    ):
        key = row["osm_id"]
        shape = sh.from_geojson(json.dumps(feats[key]["geometry"]))
        left, top, z = window(sh.transform(shape, project.transform, interleaved=False))
        with rasterio.open(Path(sys.argv[1]) / (row["layer"] + ".tif")) as t:
            assert t.crs.to_epsg() == 32651
            rgb = t.read(
                indexes=(1, 2, 3),
                window=from_bounds(left, top - z, left + z, top, transform=t.transform),
                out_shape=(3, 700, 700),
                boundless=True,
            )
            Image.fromarray(rgb.transpose(1, 2, 0)).save(
                f"source/roofs/{key}.jpg", quality=93
            )

#!/usr/bin/env python3
"""Optional: rebuild the small WGS84 map extract (not needed to render).

Input: basemap-data-hires==2.0.0 and the two Natural Earth blobs noted in
assets/CREDITS.md, saved as roads.shp and roads.shx in the directory argument.
The full-resolution global source data never goes in the repository.
"""
import json
import sys
from pathlib import Path
from importlib.metadata import distribution

import numpy as np
import shapefile
from shapely.geometry import Polygon, box, shape, mapping
from shapely.ops import clip_by_rect, unary_union

OUT = Path(__file__).resolve().parents[2] / 'videos/02-point-roberts/assets/map.geojson'
BBOX = (-123.58, 48.54, -122.32, 49.62)
# Local surveyed line (the treaty latitude and the surveyed line differ slightly).
LINE = 49.0021


def gshhs():
    src = distribution('basemap-data-hires').locate_file('mpl_toolkits/basemap_data')
    land, lake = [], []
    with (src/'gshhs_f.dat').open('rb') as stream, (src/'gshhsmeta_f.dat').open() as index:
        for row in index:
            level, _, _, south, north, offset, length, _ = row.split()
            if level not in ('1', '2') or float(south) > BBOX[3] or float(north) < BBOX[1]:
                continue
            stream.seek(int(offset))
            xy = np.frombuffer(stream.read(int(length)), '<f4').reshape(-1, 2)
            if xy[:, 0].min() > BBOX[2] or xy[:, 0].max() < BBOX[0]:
                continue
            coast = clip_by_rect(Polygon(xy), *BBOX).buffer(0).simplify(.00016)
            if coast.area > .000002:
                (land if level == '1' else lake).append(coast)
    return unary_union(land).difference(unary_union(lake))


def rounded(obj):
    if isinstance(obj, (list, tuple)):
        return [rounded(item) for item in obj]
    return round(obj, 5) if isinstance(obj, float) else obj


def main():
    land = gshhs()
    features = []

    def add(layer, geom):
        g = mapping(geom)
        features.append({'type': 'Feature', 'properties': {'layer': layer}, 'geometry':
                         {'type': g['type'], 'coordinates': rounded(g['coordinates'])}})

    add('land', land)
    # Spotlight the local Washington land, not the Canadian Gulf Islands west of the bay.
    add('washington', land.intersection(box(-123.15, BBOX[1], BBOX[2], LINE)))
    tip = land.intersection(box(-123.18, 48.94, -122.99, LINE))
    assert .0006 < tip.area < .003, f'Unexpected peninsula area: {tip.area}'
    add('point', tip)
    roads = Path(sys.argv[1])
    with shapefile.Reader(shp=str(roads/'roads.shp'), shx=str(roads/'roads.shx')) as reader:
        for line in reader.iterShapes(bbox=BBOX):
            geom = clip_by_rect(shape(line.__geo_interface__), *BBOX).simplify(.0004)
            if geom.length > .009:
                add('road', geom)
    OUT.write_text(json.dumps({'type': 'FeatureCollection', 'features': features}, separators=(',', ':')) + '\n')
    print(f'{OUT.name}: {len(features)} features; {OUT.stat().st_size:,} bytes; tip bounds {tip.bounds}')


if __name__ == '__main__':
    main()

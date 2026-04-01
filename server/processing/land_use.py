"""
Land use classification for detected blocks.

Priority rules (first match wins):
  1. park        — already tagged by block_detection (from drawn park polygons)
  2. commercial  — centroid within COMMERCIAL_DIST_M of any arterial centerline
                   AND block area < COMMERCIAL_MAX_AREA_M2
  3. mixed_use   — centroid within MIXED_DIST_M of collector centerline
  4. residential — default

Korean urban planning 용도지역 mapping:
  residential → 주거지역 (제1종~제2종 일반주거)
  commercial  → 상업지역 (근린상업, 일반상업)
  mixed_use   → 준주거지역 / 준공업지역
  park        → 공원 (도시공원)
"""
from shapely.geometry import shape, Point
from shapely.ops import transform as shapely_transform, unary_union
from pyproj import Transformer

COMMERCIAL_DIST_M    = 60.0     # m from arterial centerline
MIXED_DIST_M         = 40.0     # m from collector centerline
COMMERCIAL_MAX_AREA  = 10_000   # ㎡ — large blocks are unlikely commercial frontage

LAND_USE_KO = {
    'residential': '주거지역',
    'commercial':  '상업지역',
    'mixed_use':   '준주거지역',
    'park':        '공원',
}


def classify_blocks(
    blocks: list,
    road_centerlines: list,
    to_utm: Transformer,
) -> list:
    """
    Assign land_use to each block in-place (mutates the feature dicts).

    Returns the same list with land_use filled in.
    """
    # Build UTM line geometries by road class
    arterials  = _collect_lines(road_centerlines, ['arterial'], to_utm)
    collectors = _collect_lines(road_centerlines, ['collector'], to_utm)

    arterial_union  = unary_union(arterials)  if arterials  else None
    collector_union = unary_union(collectors) if collectors else None

    for block in blocks:
        props = block['properties']

        # Already classified (e.g. park from block_detection)
        if props.get('land_use') is not None:
            props['land_use_ko'] = LAND_USE_KO.get(props['land_use'], props['land_use'])
            continue

        # Centroid in UTM for distance queries
        centroid_wgs = props.get('centroid_wgs84')
        if centroid_wgs:
            pt = shapely_transform(to_utm.transform, Point(centroid_wgs[0], centroid_wgs[1]))
        else:
            geom_utm = shapely_transform(to_utm.transform, shape(block['geometry']))
            pt = geom_utm.centroid

        area = props.get('area_m2', 0)

        # Rule 2: commercial
        if (arterial_union is not None
                and pt.distance(arterial_union) <= COMMERCIAL_DIST_M
                and area <= COMMERCIAL_MAX_AREA):
            land_use = 'commercial'

        # Rule 3: mixed_use
        elif (collector_union is not None
              and pt.distance(collector_union) <= MIXED_DIST_M):
            land_use = 'mixed_use'

        # Rule 4: residential (default)
        else:
            land_use = 'residential'

        props['land_use'] = land_use
        props['land_use_ko'] = LAND_USE_KO[land_use]

    return blocks


def _collect_lines(road_centerlines: list, road_classes: list, to_utm: Transformer) -> list:
    lines = []
    for f in road_centerlines:
        if f['properties'].get('road_class') in road_classes:
            geom = shapely_transform(to_utm.transform, shape(f['geometry']))
            lines.append(geom)
    return lines

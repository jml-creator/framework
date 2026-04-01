"""
Block detection from road network.

Algorithm:
1. Take road surface polygons → extract exterior ring edges
2. Union all edges (planarize intersections)
3. polygonize() → enclosed face polygons = city blocks
4. Filter out degenerate/oversized polygons
5. Subtract park areas from blocks
"""
from shapely.geometry import shape, mapping, MultiLineString, MultiPolygon, Polygon
from shapely.ops import unary_union, polygonize, transform as shapely_transform
from pyproj import Transformer

MAX_BLOCK_AREA_M2 = 500_000   # 50ha — anything larger is the "outer" bounding face
MIN_BLOCK_AREA_M2 = 50        # ignore tiny slivers


def detect_blocks(
    road_surfaces: list,
    park_features: list,
    to_utm: Transformer,
    from_utm: Transformer,
) -> list:
    """
    Detect city blocks enclosed by road surfaces.

    Returns a list of GeoJSON Polygon features with feature_type='block'.
    Park overlapping portions are tagged land_use='park'.
    """
    if not road_surfaces:
        return []

    # ── 1. Collect road polygon exterior rings in UTM ──────────────────────
    road_edges = []
    for f in road_surfaces:
        geom = shape(f['geometry'])
        geom_utm = shapely_transform(to_utm.transform, geom)
        polys = geom_utm.geoms if isinstance(geom_utm, MultiPolygon) else [geom_utm]
        for poly in polys:
            road_edges.append(poly.exterior)
            for interior in poly.interiors:
                road_edges.append(interior)

    if not road_edges:
        return []

    # ── 2. Planarize: union → splits all intersections ─────────────────────
    all_lines = unary_union(MultiLineString([list(r.coords) for r in road_edges]))

    # ── 3. Polygonize ──────────────────────────────────────────────────────
    raw_blocks = list(polygonize(all_lines))

    if not raw_blocks:
        return []

    # ── 4. Filter by area ─────────────────────────────────────────────────
    road_union_utm = unary_union([
        shapely_transform(to_utm.transform, shape(f['geometry']))
        for f in road_surfaces
    ])

    # Park geometries in UTM for subtraction
    park_union_utm = None
    if park_features:
        park_geoms = []
        for f in park_features:
            g = shapely_transform(to_utm.transform, shape(f['geometry']))
            if not g.is_empty and g.is_valid:
                park_geoms.append(g)
        if park_geoms:
            park_union_utm = unary_union(park_geoms)

    blocks = []
    for idx, block_utm in enumerate(raw_blocks):
        if not block_utm.is_valid:
            block_utm = block_utm.buffer(0)  # repair
        area = block_utm.area
        if area < MIN_BLOCK_AREA_M2 or area > MAX_BLOCK_AREA_M2:
            continue

        # Discard polygons that are mostly road (overlap > 50%)
        try:
            overlap = block_utm.intersection(road_union_utm).area
            if overlap / area > 0.5:
                continue
        except Exception:
            continue

        # ── 5. Park subtraction ──────────────────────────────────────────
        if park_union_utm is not None:
            try:
                park_part = block_utm.intersection(park_union_utm)
                non_park_part = block_utm.difference(park_union_utm)

                if not park_part.is_empty and park_part.area > MIN_BLOCK_AREA_M2:
                    blocks.append(_make_block_feature(
                        park_part, from_utm, idx, land_use='park'))

                if not non_park_part.is_empty and non_park_part.area > MIN_BLOCK_AREA_M2:
                    blocks.append(_make_block_feature(
                        non_park_part, from_utm, idx, land_use=None))
            except Exception:
                blocks.append(_make_block_feature(block_utm, from_utm, idx, land_use=None))
        else:
            blocks.append(_make_block_feature(block_utm, from_utm, idx, land_use=None))

    return blocks


def _make_block_feature(geom_utm, from_utm: Transformer, idx: int, land_use: str | None) -> dict:
    geom_wgs = shapely_transform(from_utm.transform, geom_utm)
    centroid_utm = geom_utm.centroid
    centroid_wgs = shapely_transform(from_utm.transform, centroid_utm)
    return {
        'type': 'Feature',
        'geometry': mapping(geom_wgs),
        'properties': {
            'feature_type': 'block',
            'block_id': idx,
            'area_m2': round(geom_utm.area, 1),
            'land_use': land_use,  # None = to be assigned by land_use.py
            'centroid_wgs84': [centroid_wgs.x, centroid_wgs.y],
        },
    }

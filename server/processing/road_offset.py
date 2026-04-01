"""
Road centerline → road surface polygon.

Each road feature (LineString) is buffered by half its width in metric space
using flat end caps and mitre join style to produce clean road polygons.
"""
from shapely.geometry import shape, mapping, LineString
from shapely.ops import transform as shapely_transform
from pyproj import Transformer

ROAD_WIDTHS_M: dict[str, float] = {
    'arterial':  22.0,   # 간선도로 — dual carriageway + footpaths
    'collector': 14.0,   # 집산도로 — single carriageway + bike lane
    'local':     8.0,    # 국지도로 — residential street
    'lane':      5.0,    # 골목길   — shared surface
}


def road_to_polygon(feature: dict, to_utm: Transformer, from_utm: Transformer) -> dict | None:
    """
    Convert a road LineString feature to a Polygon surface feature.

    Returns a new GeoJSON Feature with geometry type Polygon and
    feature_type='road_surface', or None if the geometry is degenerate.
    """
    geom = shape(feature['geometry'])
    if not isinstance(geom, LineString) or geom.is_empty or geom.length == 0:
        return None

    road_class = feature['properties'].get('road_class', 'local')
    # Allow explicit width_m override from client
    half_width = feature['properties'].get('width_m', ROAD_WIDTHS_M.get(road_class, 8.0)) / 2.0

    # Project to metric CRS
    geom_utm = shapely_transform(to_utm.transform, geom)

    # Buffer: flat caps (cap_style=2), mitre joins (join_style=2) for clean corners
    road_poly_utm = geom_utm.buffer(half_width, cap_style=2, join_style=2)

    if road_poly_utm.is_empty:
        return None

    # Project back to WGS84
    road_poly_wgs = shapely_transform(from_utm.transform, road_poly_utm)

    return {
        'type': 'Feature',
        'geometry': mapping(road_poly_wgs),
        'properties': {
            **feature['properties'],
            'feature_type': 'road_surface',
            'width_m': half_width * 2,
            'road_class': road_class,
        },
    }


def process_roads(features: list, to_utm: Transformer, from_utm: Transformer) -> tuple[list, list]:
    """
    Process all road features.

    Returns:
        road_surfaces: list of road Polygon features (for Rhino / display)
        road_centerlines: original road LineString features (kept for distance queries)
    """
    road_surfaces = []
    road_centerlines = []

    for f in features:
        if f.get('properties', {}).get('feature_type') != 'road':
            continue
        road_centerlines.append(f)
        surface = road_to_polygon(f, to_utm, from_utm)
        if surface:
            road_surfaces.append(surface)

    return road_surfaces, road_centerlines

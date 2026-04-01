"""
GeoJSON reader for IronPython (Rhino).
No external dependencies — uses only stdlib json module.
"""
import json


def load_file(filepath):
    """Load a GeoJSON FeatureCollection from a file path."""
    with open(filepath, 'r') as f:
        data = json.load(f)
    return parse(data)


def parse(data):
    """
    Parse raw dict/str into a typed structure.

    Returns:
        {
            'road_surfaces': [...],   # Polygon features
            'blocks':        [...],   # Polygon features with land_use
            'parks':         [...],   # Polygon features
            'metadata':      {...},
        }
    """
    if isinstance(data, str):
        data = json.loads(data)

    # Support both direct server response and the exported {input, result} format
    if 'result' in data:
        fc = data['result']
    elif data.get('type') == 'FeatureCollection':
        fc = data
    else:
        raise ValueError('Unrecognised GeoJSON structure')

    result = {
        'road_surfaces': [],
        'blocks':        [],
        'parks':         [],
        'metadata':      fc.get('metadata', {}),
    }

    for feature in fc.get('features', []):
        props = feature.get('properties', {})
        ft = props.get('feature_type', '')
        geom = feature.get('geometry', {})

        if not geom or geom.get('type') not in ('Polygon', 'MultiPolygon', 'LineString', 'MultiLineString'):
            continue

        if ft == 'road_surface':
            result['road_surfaces'].append(feature)
        elif ft == 'block':
            result['blocks'].append(feature)
        elif ft == 'park':
            result['parks'].append(feature)

    return result


def get_polygon_rings(feature):
    """
    Return list of rings for a Polygon or MultiPolygon feature.
    Each ring is a list of [lon, lat] coordinate pairs.
    For MultiPolygon, returns all exterior rings.
    """
    geom = feature['geometry']
    geom_type = geom['type']
    rings = []

    if geom_type == 'Polygon':
        rings.append(geom['coordinates'][0])  # exterior ring only
    elif geom_type == 'MultiPolygon':
        for poly_coords in geom['coordinates']:
            rings.append(poly_coords[0])

    return rings


def get_centroid_wgs84(feature):
    """Return [lon, lat] centroid from feature properties, or compute approximate centroid."""
    props = feature.get('properties', {})
    c = props.get('centroid_wgs84')
    if c:
        return c

    rings = get_polygon_rings(feature)
    if not rings or not rings[0]:
        return None
    ring = rings[0]
    lon = sum(pt[0] for pt in ring) / len(ring)
    lat = sum(pt[1] for pt in ring) / len(ring)
    return [lon, lat]

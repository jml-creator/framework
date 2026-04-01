"""
Pure Python tests for geojson_reader.py — no Rhino dependency.
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'lib'))

import json
from geojson_reader import parse, get_polygon_rings, get_centroid_wgs84


SAMPLE_FC = {
    'type': 'FeatureCollection',
    'features': [
        {
            'type': 'Feature',
            'geometry': {
                'type': 'Polygon',
                'coordinates': [[[126.978,37.566],[126.981,37.566],[126.981,37.569],[126.978,37.569],[126.978,37.566]]]
            },
            'properties': {'feature_type': 'road_surface', 'road_class': 'arterial'},
        },
        {
            'type': 'Feature',
            'geometry': {
                'type': 'Polygon',
                'coordinates': [[[126.979,37.567],[126.980,37.567],[126.980,37.568],[126.979,37.568],[126.979,37.567]]]
            },
            'properties': {
                'feature_type': 'block',
                'land_use': 'residential',
                'area_m2': 12345.6,
                'centroid_wgs84': [126.9795, 37.5675],
            },
        },
        {
            'type': 'Feature',
            'geometry': {
                'type': 'Polygon',
                'coordinates': [[[126.9785,37.5665],[126.9795,37.5665],[126.9795,37.5675],[126.9785,37.5675],[126.9785,37.5665]]]
            },
            'properties': {'feature_type': 'park'},
        },
    ],
}


def test_parse_direct_fc():
    result = parse(SAMPLE_FC)
    assert len(result['road_surfaces']) == 1
    assert len(result['blocks']) == 1
    assert len(result['parks']) == 1


def test_parse_exported_format():
    exported = {'input': {}, 'result': SAMPLE_FC}
    result = parse(exported)
    assert len(result['road_surfaces']) == 1


def test_parse_string_input():
    result = parse(json.dumps(SAMPLE_FC))
    assert len(result['road_surfaces']) == 1


def test_get_polygon_rings():
    feature = SAMPLE_FC['features'][0]
    rings = get_polygon_rings(feature)
    assert len(rings) == 1
    assert len(rings[0]) == 5


def test_get_centroid_from_property():
    block = SAMPLE_FC['features'][1]
    c = get_centroid_wgs84(block)
    assert c == [126.9795, 37.5675]


def test_get_centroid_computed():
    park = SAMPLE_FC['features'][2]
    c = get_centroid_wgs84(park)
    assert c is not None
    assert abs(c[0] - 126.979) < 0.001
    assert abs(c[1] - 37.567) < 0.001

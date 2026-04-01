"""Tests for road_offset.py"""
import pytest
from shapely.geometry import shape

from processing.projection import get_utm_crs, make_transformers
from processing.road_offset import road_to_polygon, process_roads, ROAD_WIDTHS_M


def _make_road(road_class='arterial', coords=None):
    if coords is None:
        coords = [[126.978, 37.566], [126.981, 37.566]]
    return {
        'type': 'Feature',
        'geometry': {'type': 'LineString', 'coordinates': coords},
        'properties': {'feature_type': 'road', 'road_class': road_class},
    }


@pytest.fixture
def transformers():
    f = _make_road()
    utm = get_utm_crs([f])
    return make_transformers(utm)


def test_road_to_polygon_returns_polygon(transformers):
    to_utm, from_utm = transformers
    feature = _make_road('arterial')
    result = road_to_polygon(feature, to_utm, from_utm)
    assert result is not None
    geom = shape(result['geometry'])
    assert geom.geom_type in ('Polygon', 'MultiPolygon')


def test_road_width_approximately_correct(transformers):
    """The buffered road width in UTM should be close to the specified width."""
    from shapely.ops import transform as shapely_transform
    to_utm, from_utm = transformers
    feature = _make_road('arterial')
    result = road_to_polygon(feature, to_utm, from_utm)

    geom_wgs = shape(result['geometry'])
    geom_utm = shapely_transform(to_utm.transform, geom_wgs)

    # Minimum bounding rectangle width should approximate road width
    # For a straight road the minor axis of MBR ≈ buffer width
    mrr = geom_utm.minimum_rotated_rectangle
    coords = list(mrr.exterior.coords)
    widths = [
        ((coords[i][0]-coords[j][0])**2 + (coords[i][1]-coords[j][1])**2) ** 0.5
        for i, j in [(0,1),(1,2)]
    ]
    minor = min(widths)
    expected = ROAD_WIDTHS_M['arterial']
    assert abs(minor - expected) < 2.0, f"Width {minor:.1f}m, expected ~{expected}m"


def test_road_to_polygon_preserves_properties(transformers):
    to_utm, from_utm = transformers
    feature = _make_road('collector')
    result = road_to_polygon(feature, to_utm, from_utm)
    assert result['properties']['feature_type'] == 'road_surface'
    assert result['properties']['road_class'] == 'collector'


def test_degenerate_road_returns_none(transformers):
    to_utm, from_utm = transformers
    feature = _make_road(coords=[[126.978, 37.566], [126.978, 37.566]])
    result = road_to_polygon(feature, to_utm, from_utm)
    assert result is None


def test_process_roads_filters_non_roads(transformers):
    to_utm, from_utm = transformers
    features = [
        _make_road('arterial'),
        {'type': 'Feature', 'geometry': {'type': 'Polygon', 'coordinates': [[[0,0],[1,0],[1,1],[0,1],[0,0]]]},
         'properties': {'feature_type': 'park'}},
    ]
    surfaces, centerlines = process_roads(features, to_utm, from_utm)
    assert len(surfaces) == 1
    assert len(centerlines) == 1

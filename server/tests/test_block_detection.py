"""Tests for block_detection.py"""
import pytest
from processing.projection import get_utm_crs, make_transformers
from processing.road_offset import process_roads
from processing.block_detection import detect_blocks


def test_grid_produces_blocks(simple_grid_fc):
    features = simple_grid_fc['features']
    utm = get_utm_crs(features)
    to_utm, from_utm = make_transformers(utm)
    surfaces, _ = process_roads(features, to_utm, from_utm)
    blocks = detect_blocks(surfaces, [], to_utm, from_utm)
    assert len(blocks) >= 1, "Expected at least one block from grid"


def test_grid_block_land_use_initially_none(simple_grid_fc):
    features = simple_grid_fc['features']
    utm = get_utm_crs(features)
    to_utm, from_utm = make_transformers(utm)
    surfaces, _ = process_roads(features, to_utm, from_utm)
    blocks = detect_blocks(surfaces, [], to_utm, from_utm)
    for block in blocks:
        # land_use should be None before classification step
        assert block['properties']['land_use'] is None or \
               block['properties']['land_use'] == 'park'


def test_park_subtraction(grid_with_park_fc):
    features = grid_with_park_fc['features']
    parks = [f for f in features if f['properties']['feature_type'] == 'park']
    utm = get_utm_crs(features)
    to_utm, from_utm = make_transformers(utm)
    surfaces, _ = process_roads(features, to_utm, from_utm)
    blocks = detect_blocks(surfaces, parks, to_utm, from_utm)
    park_blocks = [b for b in blocks if b['properties']['land_use'] == 'park']
    assert len(park_blocks) >= 1, "Expected at least one park block after subtraction"


def test_blocks_have_area(simple_grid_fc):
    features = simple_grid_fc['features']
    utm = get_utm_crs(features)
    to_utm, from_utm = make_transformers(utm)
    surfaces, _ = process_roads(features, to_utm, from_utm)
    blocks = detect_blocks(surfaces, [], to_utm, from_utm)
    for block in blocks:
        assert block['properties']['area_m2'] > 0


def test_no_roads_returns_empty():
    features = [{
        'type': 'Feature',
        'geometry': {'type': 'Polygon', 'coordinates': [[[126.978,37.566],[126.979,37.566],[126.979,37.567],[126.978,37.567],[126.978,37.566]]]},
        'properties': {'feature_type': 'park'},
    }]
    utm = get_utm_crs(features)
    to_utm, from_utm = make_transformers(utm)
    blocks = detect_blocks([], features, to_utm, from_utm)
    assert blocks == []

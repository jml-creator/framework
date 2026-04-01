"""Tests for land_use.py"""
import pytest
from processing.projection import get_utm_crs, make_transformers
from processing.road_offset import process_roads
from processing.block_detection import detect_blocks
from processing.land_use import classify_blocks


def _run_full(fc):
    features = fc['features']
    utm = get_utm_crs(features)
    to_utm, from_utm = make_transformers(utm)
    surfaces, centerlines = process_roads(features, to_utm, from_utm)
    blocks = detect_blocks(surfaces, [], to_utm, from_utm)
    blocks = classify_blocks(blocks, centerlines, to_utm)
    return blocks


def test_all_blocks_have_land_use(simple_grid_fc):
    blocks = _run_full(simple_grid_fc)
    assert len(blocks) > 0
    for b in blocks:
        assert b['properties']['land_use'] is not None
        assert b['properties']['land_use'] in ('residential', 'commercial', 'mixed_use', 'park')


def test_land_use_ko_present(simple_grid_fc):
    blocks = _run_full(simple_grid_fc)
    for b in blocks:
        assert 'land_use_ko' in b['properties']
        assert b['properties']['land_use_ko'] != ''


def test_park_blocks_stay_park(grid_with_park_fc):
    features = grid_with_park_fc['features']
    parks = [f for f in features if f['properties']['feature_type'] == 'park']
    utm = get_utm_crs(features)
    to_utm, from_utm = make_transformers(utm)
    surfaces, centerlines = process_roads(features, to_utm, from_utm)
    blocks = detect_blocks(surfaces, parks, to_utm, from_utm)
    blocks = classify_blocks(blocks, centerlines, to_utm)
    park_blocks = [b for b in blocks if b['properties']['land_use'] == 'park']
    assert len(park_blocks) >= 1

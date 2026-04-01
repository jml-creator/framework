"""API endpoint tests."""
import json
import pytest


def test_health(client):
    r = client.get('/health')
    assert r.status_code == 200
    assert r.get_json()['status'] == 'ok'


def test_process_valid(client, simple_grid_fc):
    r = client.post('/api/process',
                    data=json.dumps(simple_grid_fc),
                    content_type='application/json')
    assert r.status_code == 200
    result = r.get_json()
    assert result['type'] == 'FeatureCollection'
    assert len(result['features']) > 0
    assert 'metadata' in result
    assert result['metadata']['input_roads'] == 6


def test_process_empty_features(client):
    r = client.post('/api/process',
                    data=json.dumps({'type': 'FeatureCollection', 'features': []}),
                    content_type='application/json')
    assert r.status_code == 400


def test_process_no_roads(client):
    fc = {
        'type': 'FeatureCollection',
        'features': [{
            'type': 'Feature',
            'geometry': {'type': 'Polygon', 'coordinates': [[[126.978,37.566],[126.979,37.566],[126.979,37.567],[126.978,37.567],[126.978,37.566]]]},
            'properties': {'feature_type': 'park'},
        }]
    }
    r = client.post('/api/process',
                    data=json.dumps(fc),
                    content_type='application/json')
    assert r.status_code == 400


def test_process_invalid_json(client):
    r = client.post('/api/process',
                    data='not json',
                    content_type='application/json')
    assert r.status_code == 400


def test_process_with_park(client, grid_with_park_fc):
    r = client.post('/api/process',
                    data=json.dumps(grid_with_park_fc),
                    content_type='application/json')
    assert r.status_code == 200
    result = r.get_json()
    features = result['features']
    park_blocks = [f for f in features
                   if f['properties'].get('feature_type') == 'block'
                   and f['properties'].get('land_use') == 'park']
    assert len(park_blocks) >= 1


def test_process_response_has_land_use(client, simple_grid_fc):
    r = client.post('/api/process',
                    data=json.dumps(simple_grid_fc),
                    content_type='application/json')
    result = r.get_json()
    blocks = [f for f in result['features'] if f['properties'].get('feature_type') == 'block']
    assert len(blocks) > 0
    for b in blocks:
        assert b['properties']['land_use'] in ('residential', 'commercial', 'mixed_use', 'park')

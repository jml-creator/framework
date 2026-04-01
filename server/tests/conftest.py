"""Shared pytest fixtures."""
import pytest
from app import create_app


@pytest.fixture
def app():
    app = create_app()
    app.config['TESTING'] = True
    return app


@pytest.fixture
def client(app):
    return app.test_client()


# ── Sample GeoJSON fixtures ──────────────────────────────────────────────────

@pytest.fixture
def simple_grid_fc():
    """
    A simple 3×3 grid road network in Seoul (approx. 300m×300m blocks).
    3 horizontal arterials + 3 vertical collectors → 4 blocks expected.
    """
    # Approximate lat/lon offsets: 0.001° ≈ 111m
    base_lon, base_lat = 126.978, 37.566
    d = 0.003  # ~330m

    features = []

    # Horizontal arterials (3 lines)
    for i in range(3):
        lat = base_lat + i * d
        features.append({
            'type': 'Feature',
            'geometry': {
                'type': 'LineString',
                'coordinates': [
                    [base_lon,       lat],
                    [base_lon + 2*d, lat],
                ],
            },
            'properties': {'feature_type': 'road', 'road_class': 'arterial'},
        })

    # Vertical collectors (3 lines)
    for j in range(3):
        lon = base_lon + j * d
        features.append({
            'type': 'Feature',
            'geometry': {
                'type': 'LineString',
                'coordinates': [
                    [lon, base_lat],
                    [lon, base_lat + 2*d],
                ],
            },
            'properties': {'feature_type': 'road', 'road_class': 'collector'},
        })

    return {'type': 'FeatureCollection', 'features': features}


@pytest.fixture
def grid_with_park_fc(simple_grid_fc):
    """Same grid but with a park polygon in one block."""
    base_lon, base_lat = 126.978, 37.566
    d = 0.003
    margin = 0.0005

    park = {
        'type': 'Feature',
        'geometry': {
            'type': 'Polygon',
            'coordinates': [[
                [base_lon + margin,     base_lat + margin],
                [base_lon + d - margin, base_lat + margin],
                [base_lon + d - margin, base_lat + d - margin],
                [base_lon + margin,     base_lat + d - margin],
                [base_lon + margin,     base_lat + margin],
            ]],
        },
        'properties': {'feature_type': 'park', 'name': '테스트공원'},
    }
    fc = dict(simple_grid_fc)
    fc['features'] = simple_grid_fc['features'] + [park]
    return fc

"""
Processing pipeline orchestrator.

Input:  GeoJSON FeatureCollection with road (LineString) and park (Polygon) features
Output: GeoJSON FeatureCollection with road_surface, block features
"""
from .projection     import get_utm_crs, make_transformers
from .road_offset    import process_roads
from .block_detection import detect_blocks
from .land_use       import classify_blocks


def run(feature_collection: dict) -> dict:
    """
    Full pipeline: centerlines + parks → road surfaces + classified blocks.

    Args:
        feature_collection: GeoJSON FeatureCollection from the iPad client

    Returns:
        GeoJSON FeatureCollection with processed features + metadata
    """
    features = feature_collection.get('features', [])
    if not features:
        return {'type': 'FeatureCollection', 'features': []}

    # ── 0. Determine projection ────────────────────────────────────────────
    utm_crs = get_utm_crs(features)
    to_utm, from_utm = make_transformers(utm_crs)
    utm_zone = utm_crs.to_dict().get('zone', '?')

    # ── 1. Separate input by type ──────────────────────────────────────────
    park_features = [f for f in features
                     if f.get('properties', {}).get('feature_type') == 'park']

    # ── 2. Road offset ─────────────────────────────────────────────────────
    road_surfaces, road_centerlines = process_roads(features, to_utm, from_utm)

    # ── 3. Block detection ─────────────────────────────────────────────────
    blocks = detect_blocks(road_surfaces, park_features, to_utm, from_utm)

    # ── 4. Land use classification ─────────────────────────────────────────
    blocks = classify_blocks(blocks, road_centerlines, to_utm)

    # ── 5. Assemble result ─────────────────────────────────────────────────
    result_features = road_surfaces + park_features + blocks

    return {
        'type': 'FeatureCollection',
        'features': result_features,
        'metadata': {
            'utm_zone': utm_zone,
            'utm_crs_wkt': utm_crs.to_wkt(),
            'input_roads': len(road_centerlines),
            'input_parks': len(park_features),
            'road_surfaces': len(road_surfaces),
            'blocks': len(blocks),
        },
    }

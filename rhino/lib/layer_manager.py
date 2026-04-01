"""
Rhino layer creation and management for urban design features.
Requires rhinoscriptsyntax (rs) — only runs inside Rhino.
"""
import rhinoscriptsyntax as rs

LAYER_TREE = {
    'UrbanDesign': {
        'color': (200, 200, 200),
        'children': {
            'Roads': {
                'color': (240, 120, 40),
                'children': {
                    'Arterial':  {'color': (220, 60,  20)},
                    'Collector': {'color': (240, 140, 40)},
                    'Local':     {'color': (240, 200, 80)},
                    'Lane':      {'color': (200, 200, 120)},
                },
            },
            'Blocks': {
                'color': (100, 150, 200),
                'children': {
                    'Residential': {'color': (52,  152, 219)},
                    'Commercial':  {'color': (231, 76,  60)},
                    'MixedUse':    {'color': (155, 89,  182)},
                    'Park':        {'color': (39,  174, 96)},
                },
            },
            'Parks': {'color': (39, 174, 96)},
            'Labels': {'color': (220, 220, 220)},
        },
    }
}

ROAD_CLASS_TO_LAYER = {
    'arterial':  'UrbanDesign::Roads::Arterial',
    'collector': 'UrbanDesign::Roads::Collector',
    'local':     'UrbanDesign::Roads::Local',
    'lane':      'UrbanDesign::Roads::Lane',
}

LAND_USE_TO_LAYER = {
    'residential': 'UrbanDesign::Blocks::Residential',
    'commercial':  'UrbanDesign::Blocks::Commercial',
    'mixed_use':   'UrbanDesign::Blocks::MixedUse',
    'park':        'UrbanDesign::Blocks::Park',
}


def create_layer_tree():
    """Create the full UrbanDesign layer hierarchy in the current Rhino document."""
    def _create(parent_path, name, cfg):
        full_path = '{}::{}'.format(parent_path, name) if parent_path else name
        if not rs.IsLayer(full_path):
            rs.AddLayer(full_path, cfg.get('color', (200, 200, 200)))
        for child_name, child_cfg in cfg.get('children', {}).items():
            _create(full_path, child_name, child_cfg)

    for root_name, root_cfg in LAYER_TREE.items():
        _create('', root_name, root_cfg)


def get_road_layer(road_class):
    return ROAD_CLASS_TO_LAYER.get(road_class, 'UrbanDesign::Roads::Local')


def get_block_layer(land_use):
    return LAND_USE_TO_LAYER.get(land_use, 'UrbanDesign::Blocks::Residential')

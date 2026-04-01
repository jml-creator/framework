"""
Annotation helpers — place land-use TextDot labels in the Rhino viewport.
Requires rhinoscriptsyntax.
"""
import rhinoscriptsyntax as rs
import Rhino.Geometry as rg
from utm_simple import wgs84_to_utm

LAND_USE_KO = {
    'residential': '주거지역',
    'commercial':  '상업지역',
    'mixed_use':   '준주거지역',
    'park':        '공원',
}


def add_block_label(block_feature, zone, is_north, origin_xy):
    """
    Place a TextDot at the block centroid with land-use label + area.
    Returns the TextDot object GUID or None.
    """
    props = block_feature.get('properties', {})
    land_use = props.get('land_use', 'residential')
    land_use_ko = props.get('land_use_ko', LAND_USE_KO.get(land_use, land_use))
    area_m2 = props.get('area_m2', 0)

    centroid_wgs = props.get('centroid_wgs84')
    if not centroid_wgs:
        return None

    lon, lat = centroid_wgs
    x0, y0 = origin_xy
    cx, cy = wgs84_to_utm(lon, lat, zone, is_north)
    pt = rg.Point3d(cx - x0, cy - y0, 0.0)

    label = u'{}\n{}㎡'.format(land_use_ko, int(round(area_m2)))
    dot = rs.AddTextDot(label, pt)
    if dot:
        rs.ObjectLayer(dot, 'UrbanDesign::Labels')
    return dot

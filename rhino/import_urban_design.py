"""
Urban Design Layout Tool — Rhino Import Script
================================================
이 스크립트를 Rhino에서 실행하면 서버에서 처리된 GeoJSON을 가져와
도로면, 블록, 공원을 레이어별로 생성하고 토지이용 라벨을 붙입니다.

실행 방법:
  1. Rhino 명령창에서: _RunPythonScript
  2. 이 파일 (import_urban_design.py) 선택
  또는
  3. Grasshopper GhPython 컴포넌트에서 import 후 main() 호출

JSON 파일 형식:
  - iPad 클라이언트의 "내보내기" 버튼으로 저장한 .json 파일
    (최상위에 'result' 키를 포함하는 구조)
  - 또는 Flask 서버 /api/process 응답 그 자체 (FeatureCollection)
"""
import sys
import os
import rhinoscriptsyntax as rs

# Add lib/ directory to path
_script_dir = os.path.dirname(os.path.abspath(__file__))
_lib_dir = os.path.join(_script_dir, 'lib')
if _lib_dir not in sys.path:
    sys.path.insert(0, _lib_dir)

from geojson_reader  import load_file, get_polygon_rings, get_centroid_wgs84
from rhino_geometry  import coords_to_rhino_points, make_planar_surface, compute_origin
from layer_manager   import create_layer_tree, get_road_layer, get_block_layer
from annotation      import add_block_label
from utm_simple      import utm_zone_from_lon


def main(filepath=None):
    """
    Main entry point.
    If filepath is None, opens a file dialog.
    """
    if filepath is None:
        filepath = rs.OpenFileName(
            title='도시설계 GeoJSON 파일 선택',
            filter='JSON Files (*.json)|*.json|All Files (*.*)|*.*||',
        )
    if not filepath:
        print('파일이 선택되지 않았습니다.')
        return

    print(u'파일 로드 중: {}'.format(filepath))
    try:
        parsed = load_file(filepath)
    except Exception as e:
        rs.MessageBox(u'파일 읽기 오류:\n{}'.format(str(e)), title='오류')
        return

    meta = parsed.get('metadata', {})
    print(u'메타데이터: {}'.format(meta))

    # ── Determine UTM zone from any available feature ──────────────────────
    all_features = (parsed['road_surfaces'] + parsed['blocks'] + parsed['parks'])
    if not all_features:
        rs.MessageBox(u'처리된 피처가 없습니다. 서버 처리를 먼저 실행하세요.', title='오류')
        return

    # Use first feature centroid to detect zone
    sample_rings = get_polygon_rings(all_features[0])
    sample_lon = sample_rings[0][0][0] if sample_rings and sample_rings[0] else 126.978
    sample_lat = sample_rings[0][0][1] if sample_rings and sample_rings[0] else 37.566
    zone, is_north = utm_zone_from_lon(sample_lon, sample_lat)
    print(u'UTM Zone: {} {}'.format(zone, 'N' if is_north else 'S'))

    # ── Compute model-space origin ─────────────────────────────────────────
    origin_xy = compute_origin(parsed, zone, is_north)
    print(u'원점 UTM: ({:.1f}, {:.1f})'.format(*origin_xy))

    # ── Create layer hierarchy ─────────────────────────────────────────────
    create_layer_tree()

    # ── Begin import ───────────────────────────────────────────────────────
    rs.EnableRedraw(False)
    stats = {'roads': 0, 'blocks': 0, 'parks': 0, 'labels': 0}

    try:
        # 1. Road surfaces
        for feature in parsed['road_surfaces']:
            road_class = feature['properties'].get('road_class', 'local')
            layer = get_road_layer(road_class)
            rings = get_polygon_rings(feature)
            for ring in rings:
                pts = coords_to_rhino_points(ring, zone, is_north, origin_xy)
                if len(pts) < 3:
                    continue
                brep = make_planar_surface(pts)
                if brep:
                    guid = rs.coerceguid(rs.AddBrep(brep) if hasattr(rs, 'AddBrep') else None)
                    if guid is None:
                        # Fallback: add closed polyline
                        guid = rs.AddPolyline(pts + [pts[0]])
                    if guid:
                        rs.ObjectLayer(guid, layer)
                        stats['roads'] += 1

        # 2. Blocks
        for feature in parsed['blocks']:
            land_use = feature['properties'].get('land_use', 'residential')
            layer = get_block_layer(land_use)
            rings = get_polygon_rings(feature)
            for ring in rings:
                pts = coords_to_rhino_points(ring, zone, is_north, origin_xy)
                if len(pts) < 3:
                    continue
                brep = make_planar_surface(pts)
                if brep:
                    guid = rs.coerceguid(rs.AddBrep(brep) if hasattr(rs, 'AddBrep') else None)
                    if guid is None:
                        guid = rs.AddPolyline(pts + [pts[0]])
                    if guid:
                        rs.ObjectLayer(guid, layer)
                        rs.SetUserText(guid, 'land_use', land_use)
                        rs.SetUserText(guid, 'land_use_ko',
                                       feature['properties'].get('land_use_ko', ''))
                        rs.SetUserText(guid, 'area_m2',
                                       str(feature['properties'].get('area_m2', '')))
                        stats['blocks'] += 1

            # Label
            dot = add_block_label(feature, zone, is_north, origin_xy)
            if dot:
                stats['labels'] += 1

        # 3. Park polygons (input parks drawn on iPad)
        for feature in parsed['parks']:
            rings = get_polygon_rings(feature)
            for ring in rings:
                pts = coords_to_rhino_points(ring, zone, is_north, origin_xy)
                if len(pts) < 3:
                    continue
                brep = make_planar_surface(pts)
                if brep:
                    guid = rs.coerceguid(rs.AddBrep(brep) if hasattr(rs, 'AddBrep') else None)
                    if guid is None:
                        guid = rs.AddPolyline(pts + [pts[0]])
                    if guid:
                        rs.ObjectLayer(guid, 'UrbanDesign::Parks')
                        stats['parks'] += 1

    finally:
        rs.EnableRedraw(True)

    # ── Zoom to extents ────────────────────────────────────────────────────
    rs.ZoomExtents()

    msg = (u'가져오기 완료!\n\n'
           u'도로면: {}개\n블록: {}개\n공원: {}개\n라벨: {}개').format(
               stats['roads'], stats['blocks'], stats['parks'], stats['labels'])
    rs.MessageBox(msg, title=u'도시설계 가져오기')
    print(msg)


if __name__ == '__main__':
    main()

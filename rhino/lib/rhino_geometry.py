"""
GeoJSON coordinate → RhinoCommon geometry conversions.
Handles UTM ↔ Rhino model space coordinate transform.

Rhino model space: origin = project reference point (UTM), unit = meters.
All geometries are placed at Z=0.
"""
import Rhino.Geometry as rg
import rhinoscriptsyntax as rs
from utm_simple import wgs84_to_utm, utm_zone_from_lon


def coords_to_rhino_points(coords, zone, is_north, origin_xy):
    """
    Convert a list of [lon, lat] to Rhino Point3d list in model space.

    Args:
        coords:     [[lon, lat], ...]
        zone:       UTM zone number
        is_north:   bool
        origin_xy:  (x0, y0) UTM origin — subtracted so model origin ≈ site center
    """
    pts = []
    x0, y0 = origin_xy
    for lon, lat in coords:
        x, y = wgs84_to_utm(lon, lat, zone, is_north)
        pts.append(rg.Point3d(x - x0, y - y0, 0.0))
    return pts


def make_polyline_curve(pts):
    """Create a closed or open PolylineCurve from Point3d list."""
    pl = rg.Polyline(pts)
    return pl.ToPolylineCurve()


def make_planar_surface(pts):
    """
    Create a planar surface from a closed ring of Point3d.
    Returns a Brep or None.
    """
    curve = make_polyline_curve(pts)
    if not curve.IsClosed:
        curve.MakeClosed(1e-3)
    surfaces = rg.Brep.CreatePlanarBreps([curve], 1e-3)
    if surfaces:
        return surfaces[0]
    return None


def compute_origin(features_parsed, zone, is_north):
    """
    Compute a UTM origin (centroid of all feature centroids) so that
    Rhino model coordinates are small numbers relative to the site.
    """
    all_lons, all_lats = [], []
    for category in ('road_surfaces', 'blocks', 'parks'):
        for f in features_parsed.get(category, []):
            geom = f.get('geometry', {})
            coords = _flatten_coords(geom)
            for lon, lat in coords:
                all_lons.append(lon)
                all_lats.append(lat)

    if not all_lons:
        return (0.0, 0.0)

    mean_lon = sum(all_lons) / len(all_lons)
    mean_lat = sum(all_lats) / len(all_lats)
    return wgs84_to_utm(mean_lon, mean_lat, zone, is_north)


def _flatten_coords(geom):
    """Return a flat list of [lon, lat] from any GeoJSON geometry."""
    t = geom.get('type', '')
    c = geom.get('coordinates', [])
    if t == 'Point':
        return [c]
    elif t == 'LineString':
        return c
    elif t == 'Polygon':
        return c[0] if c else []
    elif t == 'MultiPolygon':
        out = []
        for poly in c:
            out.extend(poly[0])
        return out
    return []
